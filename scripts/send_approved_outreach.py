"""Send only individually approved KoalaTV outreach drafts; never bulk-send."""
import hashlib
import json
import os
import re
import smtplib
import ssl
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from email.utils import make_msgid
from pathlib import Path

from cloud_worker import verify_partner_contact_source

ROOT = Path(__file__).resolve().parents[1]
QUEUE = ROOT / "promotion" / "outreach_queue.json"
VIDEO_CATALOG = ROOT / "promotion" / "verified_public_videos.json"
HARD_MAX_PER_RUN = 3
HARD_MAX_PER_24H = 3
RECIPIENT_COOLDOWN_DAYS = 30


def utc_now():
    return datetime.now(timezone.utc)


def parse_time(value):
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return None


def approval_digest(item):
    payload = json.dumps(
        {
            "to": str(item.get("to", "")).strip().lower(),
            "subject": str(item.get("subject", "")).strip(),
            "body": str(item.get("body", "")).strip(),
            "contact_source_url": str(item.get("contact_source_url", "")).strip(),
            "video_url": str(item.get("video_url", "")).strip(),
        },
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def load_json(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def save_queue(queue):
    QUEUE.parent.mkdir(parents=True, exist_ok=True)
    temp = QUEUE.with_suffix(".json.tmp")
    temp.write_text(json.dumps(queue, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temp.replace(QUEUE)


def validate_approved_item(item, public_video_urls):
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", str(item.get("to", "")).strip()):
        return "invalid recipient email"
    if not str(item.get("subject", "")).strip() or not str(item.get("body", "")).strip():
        return "subject/body missing"
    for key in ("official_source_url", "contact_source_url"):
        if not str(item.get(key, "")).startswith("https://"):
            return f"{key} is missing or not HTTPS"
    if item.get("video_url") not in public_video_urls:
        return "video URL is not in the latest verified public-video catalog"
    if not item.get("approved_by") or not parse_time(item.get("approved_at")):
        return "exact draft has no approver and approval timestamp"
    if not item.get("approval_hash") or item["approval_hash"] != approval_digest(item):
        return "approval hash mismatch; recipient or message changed after approval"
    if item.get("status") != "approved":
        return "draft is not in approved state"
    return None


def main():
    scope = load_json(ROOT / "data" / "active_task_scope.json", None)
    if not isinstance(scope, dict) or "pause_all_other_departments" not in scope:
        raise SystemExit("SEND BLOCKED: canonical active task scope is unavailable.")
    if scope.get("pause_all_other_departments") is True:
        raise SystemExit("SEND BLOCKED: general creator/outreach activity is paused by the active weekly Top 10 owner scope.")
    if os.getenv("AION_SEND_APPROVED_OUTREACH", "").strip().lower() != "true":
        raise SystemExit("SEND BLOCKED: AION_SEND_APPROVED_OUTREACH is not true.")

    host = os.getenv("AION_SMTP_HOST", "").strip()
    port = int(os.getenv("AION_SMTP_PORT", "465"))
    username = os.getenv("AION_SMTP_USERNAME", "").strip()
    password = os.getenv("AION_SMTP_PASSWORD", "")
    sender = os.getenv("AION_SMTP_FROM", "").strip() or username
    if not all((host, username, password, sender)):
        raise SystemExit(
            "SEND BLOCKED: configure AION_SMTP_HOST, AION_SMTP_USERNAME, "
            "AION_SMTP_PASSWORD and AION_SMTP_FROM GitHub secrets."
        )

    queue = load_json(QUEUE, {"drafts": []})
    if not isinstance(queue, dict) or not isinstance(queue.get("drafts"), list):
        raise SystemExit("SEND BLOCKED: outreach queue is missing or malformed.")
    catalog = load_json(VIDEO_CATALOG, {"videos": []})
    public_video_urls = {
        video.get("url")
        for video in catalog.get("videos", [])
        if video.get("privacy_status") == "public" and video.get("url")
    }
    now = utc_now()
    approval_ids = {
        item.strip()
        for item in os.getenv("AION_APPROVED_DRAFT_IDS", "").split(",")
        if item.strip()
    }
    if not approval_ids:
        raise SystemExit("SEND BLOCKED: provide exact approved draft IDs in the manual workflow dispatch.")
    if len(approval_ids) > HARD_MAX_PER_RUN:
        raise SystemExit("SEND BLOCKED: maximum 3 exact draft IDs may be approved per dispatch.")
    drafts_by_id = {
        item.get("draft_id"): item
        for item in queue["drafts"]
        if isinstance(item, dict) and item.get("draft_id")
    }
    missing_ids = approval_ids - set(drafts_by_id)
    if missing_ids:
        raise SystemExit("SEND BLOCKED: unknown or changed draft IDs: " + ", ".join(sorted(missing_ids)))
    approved_by = os.getenv("AION_APPROVED_BY", "").strip()
    if not approved_by:
        raise SystemExit("SEND BLOCKED: workflow actor approval identity is missing.")
    for draft_id in approval_ids:
        item = drafts_by_id[draft_id]
        if item.get("status") == "pending_approval":
            item["status"] = "approved"
            item["approved_by"] = approved_by
            item["approved_at"] = now.isoformat()
            item["approval_hash"] = approval_digest(item)

    sent_last_24h = [
        item for item in queue["drafts"]
        if item.get("status") == "sent"
        and parse_time(item.get("sent_at"))
        and now - parse_time(item.get("sent_at")) < timedelta(hours=24)
    ]
    if len(sent_last_24h) >= HARD_MAX_PER_24H:
        raise SystemExit("SEND BLOCKED: daily cap of 3 approved one-to-one emails is already reached.")
    recent_recipients = {
        str(item.get("to", "")).strip().lower()
        for item in queue["drafts"]
        if item.get("status") == "sent"
        and parse_time(item.get("sent_at"))
        and now - parse_time(item.get("sent_at")) < timedelta(days=RECIPIENT_COOLDOWN_DAYS)
    }
    remaining_daily = HARD_MAX_PER_24H - len(sent_last_24h)
    send_limit = min(HARD_MAX_PER_RUN, remaining_daily)
    approved_items = [
        item for item in queue["drafts"]
        if item.get("status") == "approved" and item.get("draft_id") in approval_ids
    ]

    eligible = []
    for item in approved_items:
        reason = validate_approved_item(item, public_video_urls)
        if reason:
            print(f"NOT SENT {item.get('draft_id', 'unknown')}: {reason}")
            continue
        source_ok, source_reason = verify_partner_contact_source({
            "official_source_url": item.get("official_source_url"),
            "contact_source_url": item.get("contact_source_url"),
            "contact_method": "public_business_email",
            "public_business_email": item.get("to"),
        })
        if not source_ok:
            print(f"NOT SENT {item.get('draft_id', 'unknown')}: public contact re-check failed: {source_reason}")
            continue
        if str(item.get("to", "")).strip().lower() in recent_recipients:
            print(f"NOT SENT {item.get('draft_id', 'unknown')}: recipient contacted within 30 days")
            continue
        eligible.append(item)
        if len(eligible) >= send_limit:
            break

    if not eligible:
        print("No eligible individually approved drafts. No email was sent.")
        return

    context = ssl.create_default_context()
    if port == 465:
        smtp = smtplib.SMTP_SSL(host, port, timeout=30, context=context)
    else:
        smtp = smtplib.SMTP(host, port, timeout=30)
    sent = 0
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
                smtp.send_message(message)
                item["status"] = "sent"
                item["sent_at"] = now.isoformat()
                item["message_id"] = message["Message-ID"]
                item["send_error"] = None
                item["reply_status"] = "awaiting_reply"
                item["prospect_stage"] = "contacted"
                for prospect in queue.get("prospects", []):
                    if prospect.get("prospect_id") == item.get("prospect_id"):
                        prospect["stage"] = "contacted"
                        prospect["response_status"] = "awaiting_reply"
                        prospect["last_contacted_at"] = now.isoformat()
                        prospect["last_draft_id"] = item.get("draft_id")
                sent += 1
                print(f"SENT {item.get('draft_id')} to approved recipient; message id recorded.")
                recent_recipients.add(str(item["to"]).strip().lower())
            except (smtplib.SMTPException, OSError) as exc:
                item["status"] = "send_failed"
                item["send_error"] = f"{type(exc).__name__}: {str(exc)[:300]}"
                print(f"SEND FAILED {item.get('draft_id')}: {item['send_error']}")
    queue["last_send_attempt_at"] = now.isoformat()
    queue["last_send_count"] = sent
    save_queue(queue)
    print(f"Finished. Emails sent: {sent}. Maximum per run/day: {HARD_MAX_PER_RUN}.")


if __name__ == "__main__":
    main()
