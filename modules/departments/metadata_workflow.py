"""Agent-approved YouTube release gate.

An unattended upload is allowed only when specialist approvals are bound to
the exact video bytes and exact metadata. This is an application policy gate,
not a substitute for protecting repository credentials and workflow access.
"""
import hashlib
import json
from pathlib import Path

REQUIRED_APPROVERS = {
    "seo_specialist",
    "story_editor",
    "audience_growth_agent",
    "child_safety_reviewer",
}


def metadata_digest(title, description, category_id, tags):
    payload = {
        "title": title.strip(),
        "description": description,
        "category_id": str(category_id),
        "tags": list(tags or []),
    }
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False,
                           separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def file_digest(file_path, chunk_size=1024 * 1024):
    digest = hashlib.sha256()
    with Path(file_path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_agent_approval(record, file_path, title, description,
                            category_id, tags):
    """Raise ValueError unless all required agents approved exact file+metadata."""
    if not isinstance(record, dict) or record.get("status") != "approved":
        raise ValueError("Agent approval record is missing or not approved.")
    approvals = record.get("approvals")
    if not isinstance(approvals, dict):
        raise ValueError("Agent approval record has no specialist approvals.")
    missing = sorted(role for role in REQUIRED_APPROVERS
                     if approvals.get(role) != "approved")
    if missing:
        raise ValueError("Missing agent approvals: " + ", ".join(missing))
    if record.get("metadata_sha256") != metadata_digest(
        title, description, category_id, tags
    ):
        raise ValueError("Agent approval does not match the upload metadata.")
    if record.get("file_sha256") != file_digest(file_path):
        raise ValueError("Agent approval does not match the video file.")
    if not record.get("thumbnail_brief"):
        raise ValueError("Approved metadata must include a thumbnail brief.")
    return True
