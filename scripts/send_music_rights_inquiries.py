"""Send owner-authorized, one-to-one music rights inquiries from verified public contacts."""
import ipaddress
import json
import os
import re
import smtplib
import socket
import ssl
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from email.utils import make_msgid
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler

ROOT = Path(__file__).resolve().parents[1]
QUEUE = ROOT / "production" / "music_lyric_videos" / "rights_outreach_queue.json"
MAX_PER_RUN = 3
MAX_PER_24H = 3
RECIPIENT_COOLDOWN_DAYS = 30


def utc_now():
    return datetime.now(timezone.utc)


def iso_now():
    return utc_now().isoformat()


def parse_time(value):
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return None


def load_queue():
    try:
        queue = json.loads(QUEUE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        queue = {"version": 1, "requests": []}
    if not isinstance(queue, dict) or not isinstance(queue.get("requests"), list):
        raise ValueError("Music rights outreach queue is malformed.")
    return queue


def save_queue(queue):
    QUEUE.parent.mkdir(parents=True, exist_ok=True)
    temp = QUEUE.with_suffix(".json.tmp")
    temp.write_text(json.dumps(queue, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temp.replace(QUEUE)


def is_public_https_url(url):
    try:
        parsed = urllib.parse.urlsplit(str(url))
        if parsed.scheme != "https" or not parsed.hostname:
            return False
        host = parsed.hostname.lower().rstrip(".")
        if host == "localhost" or host.endswith((".localhost", ".local")):
            return False
        try:
            addresses = {ipaddress.ip_address(host)}
        except ValueError:
            addresses = {
                ipaddress.ip_address(item[4][0])
                for item in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
            }
        return bool(addresses) and all(address.is_global for address in addresses)
    except (ValueError, OSError):
        return False


class SafePublicRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not is_public_https_url(newurl):
            raise ValueError("Contact page redirected to a non-public or non-HTTPS address.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def verify_contact(item):
    official = str(item.get("official_source_url", "")).strip()
    contact = str(item.get("contact_source_url", "")).strip()
    email = str(item.get("to", "")).strip().lower()
    if not is_public_https_url(official) or not is_public_https_url(contact):
        return False, "official/contact source must resolve to a public HTTPS host"
    official_host = urllib.parse.urlsplit(official).hostname.lower().rstrip(".")
    contact_host = urllib.parse.urlsplit(contact).hostname.lower().rstrip(".")
    if not (
        official_host == contact_host
        or official_host.endswith("." + contact_host)
        or contact_host.endswith("." + official_host)
    ):
        return False, "contact page host does not match the official rights-holder site"
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return False, "recipient is not a valid email address"
    opener = urllib.request.build_opener(SafePublicRedirect())
    request = urllib.request.Request(
        contact,
        headers={"User-Agent": "AION-Music-Rights-Outreach/1.0", "Accept": "text/html"},
    )
    try:
        with opener.open(request, timeout=15) as response:
            if not is_public_https_url(response.geturl()):
                return False, "contact page resolved to a non-public or non-HTTPS address"
            page = response.read(1024 * 1024).decode("utf-8", errors="ignore").casefold()
    except (HTTPError, URLError, TimeoutError, OSError, ValueError) as exc:
        return False, f"contact page verification failed: {type(exc).__name__}: {str(exc)[:180]}"
    if email not in page:
        return False, "recipient email is not published on the supplied official contact page"
    return True, "public business email re-verified on official HTTPS contact page"


def validate_request(item):
    required = (
        "track_title", "artist", "recipient_name", "to", "official_source_url",
        "contact_source_url", "subject", "body", "evidence_excerpt",
    )
    if any(not str(item.get(key, "")).strip() for key in required):
        return "required request field is missing"
    if item.get("rights_scope") not in {"master", "composition", "both", "lyrics"}:
        return "rights_scope must be master, composition, both or lyrics"
    if item.get("contact_method") != "public_business_email":
        return "only a verified public business email may be sent automatically"
    if item.get("owner_authorized") is not True or item.get("status") != "ready_to_send":
        return "request is not in owner-authorized ready_to_send state"
    body = str(item["body"]).casefold()
    for term in (
        str(item["track_title"]).casefold(), str(item["artist"]).casefold(),
        "shared revenue", "non-binding", "negotiable", "written permission", "content id",
    ):
        if term not in body:
            return "body is missing required track, shared-revenue, non-binding or rights terms"
    if len(body) > 12000:
        return "request body exceeds the 12,000-character safety limit"
    return None


def main():
    if os.getenv("AION_SEND_MUSIC_RIGHTS_INQUIRIES", "").strip().lower() != "true":
        print("SEND BLOCKED: dedicated music-rights send flag is not true.")
        return 0

    host = os.getenv("AION_SMTP_HOST", "").strip()
    username = os.getenv("AION_SMTP_USERNAME", "").strip()
    password = os.getenv("AION_SMTP_PASSWORD", "")
    sender = os.getenv("AION_SMTP_FROM", "").strip() or username
    try:
        port = int(os.getenv("AION_SMTP_PORT", "").strip() or "465")
    except ValueError:
        print("SEND BLOCKED: AION_SMTP_PORT must be an integer.")
        return 0
    if not all((host, username, password, sender)):
        print("SEND BLOCKED: configure AION_SMTP_HOST, AION_SMTP_USERNAME, AION_SMTP_PASSWORD and AION_SMTP_FROM GitHub secrets.")
        return 0

    queue = load_queue()
    now = utc_now()
    sent_recently = [
        item for item in queue["requests"]
        if item.get("status") == "sent" and parse_time(item.get("sent_at"))
        and now - parse_time(item.get("sent_at")) < timedelta(hours=24)
    ]
    if len(sent_recently) >= MAX_PER_24H:
        print("SEND BLOCKED: daily cap of 3 one-to-one rights inquiries has been reached.")
        return 0
    recent_recipients = {
        str(item.get("to", "")).strip().lower()
        for item in queue["requests"]
        if item.get("status") == "sent" and parse_time(item.get("sent_at"))
        and now - parse_time(item.get("sent_at")) < timedelta(days=RECIPIENT_COOLDOWN_DAYS)
    }
    limit = min(MAX_PER_RUN, MAX_PER_24H - len(sent_recently))
    candidates = [item for item in queue["requests"] if isinstance(item, dict) and item.get("status") == "ready_to_send"]
    eligible = []
    for item in candidates:
        reason = validate_request(item)
        if reason:
            item["status"] = "blocked_validation"
            item["send_blocker"] = reason
            continue
        recipient = str(item["to"]).strip().lower()
        if recipient in recent_recipients:
            item["status"] = "blocked_recipient_cooldown"
            item["send_blocker"] = "This recipient was contacted within the last 30 days."
            continue
        ok, source_reason = verify_contact(item)
        if not ok:
            item["status"] = "blocked_source_verification"
            item["send_blocker"] = source_reason
            continue
        item["send_source_verification"] = source_reason
        eligible.append(item)
        if len(eligible) >= limit:
            break

    if not eligible:
        queue["last_send_attempt_at"] = iso_now()
        save_queue(queue)
        print("No source-verified, owner-authorized rights inquiries ready to send.")
        return 0

    context = ssl.create_default_context()
    try:
        if port == 465:
            smtp = smtplib.SMTP_SSL(host, port, timeout=30, context=context)
        else:
            smtp = smtplib.SMTP(host, port, timeout=30)
        with smtp:
            smtp.ehlo()
            if port != 465:
                smtp.starttls(context=context)
                smtp.ehlo()
            smtp.login(username, password)
            for item in eligible:
                message = EmailMessage()
                message["From"] = sender
                message["To"] = item["to"]
                message["Subject"] = item["subject"]
                message["Message-ID"] = make_msgid()
                message.set_content(item["body"])
                try:
                    refused = smtp.send_message(message)
                    if refused:
                        raise smtplib.SMTPRecipientsRefused(refused)
                    item["status"] = "sent"
                    item["sent_at"] = iso_now()
                    item["message_id"] = message["Message-ID"]
                    item["reply_status"] = "awaiting_reply"
                    item["send_error"] = None
                    recent_recipients.add(str(item["to"]).strip().lower())
                    queue["last_send_attempt_at"] = iso_now()
                    queue["last_send_count"] = int(queue.get("last_send_count", 0)) + 1
                    save_queue(queue)
                    print(f"SENT {item.get('request_id')} to verified public rights contact; Message-ID recorded.")
                except (smtplib.SMTPException, OSError) as exc:
                    item["status"] = "send_failed"
                    item["send_error"] = f"{type(exc).__name__}: {str(exc)[:300]}"
                    queue["last_send_attempt_at"] = iso_now()
                    save_queue(queue)
                    print(f"SEND FAILED {item.get('request_id')}: {item['send_error']}")
    except (smtplib.SMTPException, OSError) as exc:
        print(f"SMTP BLOCKED: {type(exc).__name__}: {str(exc)[:300]}")
        return 0

    print("Rights inquiry send cycle complete. A sent email is not a licence; written permission remains required.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
