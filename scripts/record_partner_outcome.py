"""Record partner outreach outcomes; never send messages or create public placements."""
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
QUEUE = ROOT / "promotion" / "outreach_queue.json"
ALLOWED_EVENTS = {
    "email_reply_positive",
    "email_reply_negative",
    "collaboration_invited",
    "collaboration_accepted",
    "collaboration_declined",
    "placement_live",
    "placement_removed",
}


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def load_queue():
    try:
        data = json.loads(QUEUE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f"OUTCOME UPDATE BLOCKED: cannot read outreach queue: {exc}")
    if not isinstance(data, dict):
        raise SystemExit("OUTCOME UPDATE BLOCKED: outreach queue is malformed.")
    data.setdefault("prospects", [])
    data.setdefault("drafts", [])
    data.setdefault("collaboration_invites", [])
    data.setdefault("events", [])
    return data


def save_queue(data):
    QUEUE.parent.mkdir(parents=True, exist_ok=True)
    temp = QUEUE.with_suffix(".json.tmp")
    temp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temp.replace(QUEUE)


def valid_https_url(value):
    parsed = urlsplit(str(value or "").strip())
    return parsed.scheme == "https" and bool(parsed.hostname)


def main():
    record_id = os.getenv("AION_OUTCOME_RECORD_ID", "").strip()
    record_type = os.getenv("AION_OUTCOME_RECORD_TYPE", "").strip().lower()
    event = os.getenv("AION_PARTNER_EVENT", "").strip()
    actor = os.getenv("AION_EVENT_BY", "").strip()
    evidence_url = os.getenv("AION_EVIDENCE_URL", "").strip()
    note = os.getenv("AION_EVIDENCE_NOTE", "").strip()

    if not record_id or record_type not in {"email", "collaboration"}:
        raise SystemExit("OUTCOME UPDATE BLOCKED: record ID and record type (email/collaboration) are required.")
    if event not in ALLOWED_EVENTS:
        raise SystemExit("OUTCOME UPDATE BLOCKED: unsupported partner event.")
    if not actor:
        raise SystemExit("OUTCOME UPDATE BLOCKED: dispatch actor is required.")
    if event == "placement_live" and not valid_https_url(evidence_url):
        raise SystemExit("OUTCOME UPDATE BLOCKED: a public HTTPS placement URL is required.")
    if event in {"collaboration_invited", "collaboration_accepted", "collaboration_declined"} and record_type != "collaboration":
        raise SystemExit("OUTCOME UPDATE BLOCKED: collaboration events require a collaboration invite ID.")
    if event in {"email_reply_positive", "email_reply_negative"} and record_type != "email":
        raise SystemExit("OUTCOME UPDATE BLOCKED: email reply events require an email draft ID.")

    data = load_queue()
    collection = "drafts" if record_type == "email" else "collaboration_invites"
    record = next((item for item in data[collection] if item.get("draft_id" if record_type == "email" else "invite_id") == record_id), None)
    if not record:
        raise SystemExit("OUTCOME UPDATE BLOCKED: record ID does not exist in the queue.")

    now = utc_now()
    event_record = {
        "event_id": f"{record_type}:{record_id}:{event}:{len(data['events']) + 1}",
        "record_type": record_type,
        "record_id": record_id,
        "event": event,
        "recorded_at": now,
        "recorded_by": actor,
        "evidence_url": evidence_url or None,
        "evidence_note": note or None,
        "verification": "owner_reported",
    }

    related_prospect = next(
        (
            prospect for prospect in data["prospects"]
            if prospect.get("prospect_id") == record.get("prospect_id")
        ),
        None,
    )
    if event == "email_reply_positive":
        record["reply_status"] = "positive"
        record["replied_at"] = now
        if related_prospect:
            related_prospect["response_status"] = "positive"
            related_prospect["last_replied_at"] = now
    elif event == "email_reply_negative":
        record["reply_status"] = "negative"
        record["replied_at"] = now
        if related_prospect:
            related_prospect["response_status"] = "negative"
            related_prospect["last_replied_at"] = now
    elif event == "collaboration_invited":
        if record.get("status") not in {"pending_studio_approval", "approved_for_studio", "invited"}:
            raise SystemExit("OUTCOME UPDATE BLOCKED: collaboration is not in a sendable/approved stage.")
        record["status"] = "invited"
        record["invited_at"] = now
        record["invitation_recorded_by"] = actor
    elif event == "collaboration_accepted":
        if record.get("status") not in {"invited", "accepted"}:
            raise SystemExit("OUTCOME UPDATE BLOCKED: record the invitation as sent before acceptance.")
        if not note:
            raise SystemExit("OUTCOME UPDATE BLOCKED: describe the acceptance evidence.")
        record["status"] = "accepted"
        record["accepted_at"] = now
        record["acceptance_recorded_by"] = actor
        record["acceptance_evidence_url"] = evidence_url or None
        record["acceptance_evidence_note"] = note
    elif event == "collaboration_declined":
        record["status"] = "declined"
        record["declined_at"] = now
        record["decline_note"] = note or None
    elif event == "placement_live":
        record["placement_status"] = "live"
        record["placement_url"] = evidence_url
        record["placement_date"] = now
        record["placement_recorded_by"] = actor
        record["placement_verification"] = "public_url_owner_submitted"
        if related_prospect:
            related_prospect["placement_status"] = "live"
            related_prospect["placement_url"] = evidence_url
            related_prospect["placement_date"] = now
            related_prospect["referral_views_7d"] = "PENDING_SEVEN_DAY_ANALYTICS"
    elif event == "placement_removed":
        record["placement_status"] = "removed"
        record["placement_removed_at"] = now
        record["placement_removed_note"] = note or None

    data["events"].append(event_record)
    data["updated_at"] = now
    data["latest_outcome_event"] = event_record
    data["outcome_scorecard"] = {
        "email_drafts": len(data["drafts"]),
        "emails_sent": sum(item.get("status") == "sent" for item in data["drafts"]),
        "positive_email_replies": sum(item.get("reply_status") == "positive" for item in data["drafts"]),
        "negative_email_replies": sum(item.get("reply_status") == "negative" for item in data["drafts"]),
        "studio_handoffs": len(data["collaboration_invites"]),
        "studio_invitations_sent": sum(item.get("status") in {"invited", "accepted"} for item in data["collaboration_invites"]),
        "collaborations_accepted": sum(item.get("status") == "accepted" for item in data["collaboration_invites"]),
        "live_placements": sum(item.get("placement_status") == "live" for item in data["prospects"] + data["drafts"] + data["collaboration_invites"]),
    }
    save_queue(data)
    print(json.dumps({
        "status": "recorded",
        "event": event,
        "record_id": record_id,
        "verification": "owner_reported",
        "scorecard": data["outcome_scorecard"],
        "note": "This records an owner-reported event. It does not send an email, send a Studio invitation, or independently verify a third-party response.",
    }, indent=2))


if __name__ == "__main__":
    main()
