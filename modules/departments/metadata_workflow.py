"""Hash-bound, fail-closed approval gate for unattended YouTube releases."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

REQUIRED_APPROVERS = {
    "seo_specialist", "story_editor", "audience_growth_agent", "child_safety_reviewer",
}


def metadata_digest(title, description, category_id, tags,
                    thumbnail_sha256=None, thumbnail_brief=None):
    payload = {
        "title": title.strip(), "description": description,
        "category_id": str(category_id), "tags": list(tags or []),
    }
    if thumbnail_sha256 is not None or thumbnail_brief is not None:
        payload["thumbnail_sha256"] = thumbnail_sha256
        payload["thumbnail_brief"] = thumbnail_brief or ""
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
                            category_id, tags, thumbnail_path=None):
    if not isinstance(record, dict) or record.get("status") != "approved":
        raise ValueError("Agent approval record is missing or not approved.")
    approvals = record.get("approvals")
    if not isinstance(approvals, dict):
        raise ValueError("Agent approval record has no specialist approvals.")
    # Existing release flows retain the four-role default. A task may declare
    # a narrower reviewer set only when every role is in this explicit allow-list.
    # This lets the Roblox episode use its assigned reviewers without inventing
    # an unassigned audience-growth approval or weakening the music pipeline.
    allowed_approvers = REQUIRED_APPROVERS | {
        "youtube_account_manager", "thumbnail_designer", "child_safety_reviewer",
    }
    requested_approvers = record.get("required_approvers", sorted(REQUIRED_APPROVERS))
    if (
        not isinstance(requested_approvers, list)
        or not requested_approvers
        or any(not isinstance(role, str) for role in requested_approvers)
        or len(set(requested_approvers)) != len(requested_approvers)
    ):
        raise ValueError("Approval record must declare a unique, non-empty required_approvers list.")
    if not set(requested_approvers).issubset(allowed_approvers):
        raise ValueError("Approval record contains an unsupported reviewer role.")
    missing = sorted(
        role for role in requested_approvers
        if approvals.get(role) != "approved"
    )
    if missing:
        raise ValueError("Missing agent approvals: " + ", ".join(missing))
    thumbnail_hash = record.get("thumbnail_sha256")
    thumbnail_brief = record.get("thumbnail_brief")
    if thumbnail_hash is not None:
        if thumbnail_path is None or not Path(thumbnail_path).is_file():
            raise ValueError("Hash-bound thumbnail image is missing.")
        if file_digest(thumbnail_path) != thumbnail_hash:
            raise ValueError("Agent approval does not match the thumbnail image.")
    expected_metadata = metadata_digest(
        title, description, category_id, tags,
        thumbnail_sha256=thumbnail_hash,
        thumbnail_brief=thumbnail_brief if thumbnail_hash is not None else None,
    )
    if record.get("metadata_sha256") != expected_metadata:
        raise ValueError("Agent approval does not match the upload metadata.")
    if record.get("file_sha256") != file_digest(file_path):
        raise ValueError("Agent approval does not match the video file.")
    if not thumbnail_brief:
        raise ValueError("Approved metadata must include a thumbnail brief.")
    return True

def validate_music_release_approval(record, asset_paths, title, description,
                                    category_id, tags):
    """Validate four independent, timestamped approvals bound to every exact media hash."""
    if not isinstance(record, dict) or record.get("schema_version") != 2:
        raise ValueError("Music release approval must use schema_version 2.")
    if record.get("status") != "approved":
        raise ValueError("Music release approval is missing or not approved.")
    required_assets = {
        "video", "audio", "lyrics_lrc", "lyrics_srt",
        "background_jpg", "thumbnail",
    }
    if not isinstance(asset_paths, dict) or set(asset_paths) != required_assets:
        raise ValueError("Publisher must provide the exact video/audio/LRC/SRT/Gemini-JPG/thumbnail asset set.")
    expected_assets = {}
    for name in sorted(required_assets):
        path = Path(asset_paths[name])
        if not path.is_file() or path.stat().st_size <= 0:
            raise ValueError(f"Required release asset is missing or empty: {name}.")
        expected_assets[name] = file_digest(path)
    if record.get("asset_sha256") != expected_assets:
        raise ValueError("Approval asset_sha256 does not match the current release package.")
    thumbnail_brief = str(record.get("thumbnail_brief", "")).strip()
    if not thumbnail_brief:
        raise ValueError("Approved metadata must include a thumbnail brief.")
    expected_metadata = metadata_digest(
        title, description, category_id, tags,
        thumbnail_sha256=expected_assets["thumbnail"],
        thumbnail_brief=thumbnail_brief,
    )
    if record.get("metadata_sha256") != expected_metadata:
        raise ValueError("Approval metadata_sha256 does not match the current upload metadata.")
    approvals = record.get("approvals")
    if not isinstance(approvals, dict):
        raise ValueError("Music release approval has no independent reviewer records.")
    missing = sorted(role for role in REQUIRED_APPROVERS if role not in approvals)
    if missing:
        raise ValueError("Missing independent approvals: " + ", ".join(missing))
    reviewer_ids = set()
    for role in sorted(REQUIRED_APPROVERS):
        approval = approvals.get(role)
        if not isinstance(approval, dict) or approval.get("status") != "approved":
            raise ValueError(f"{role} has not approved this release.")
        if approval.get("approver_role") != role:
            raise ValueError(f"{role} approval role identity does not match its record.")
        reviewer_id = str(approval.get("reviewer_id", "")).strip()
        if not reviewer_id:
            raise ValueError(f"{role} approval is missing reviewer_id.")
        if reviewer_id in reviewer_ids:
            raise ValueError("Independent approvals must come from four distinct reviewer identities.")
        reviewer_ids.add(reviewer_id)
        reviewed_at = str(approval.get("reviewed_at", "")).strip()
        try:
            timestamp = datetime.fromisoformat(reviewed_at.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError(f"{role} approval needs an offset-aware reviewed_at timestamp.") from exc
        if timestamp.tzinfo is None or timestamp > datetime.now(timezone.utc):
            raise ValueError(f"{role} approval timestamp must be offset-aware and not in the future.")
        if approval.get("independent") is not True:
            raise ValueError(f"{role} approval must explicitly attest independent review.")
        if not str(approval.get("notes", "")).strip():
            raise ValueError(f"{role} approval must include review notes.")
        if approval.get("asset_sha256") != expected_assets:
            raise ValueError(f"{role} approval is not bound to every current media asset hash.")
        if approval.get("metadata_sha256") != expected_metadata:
            raise ValueError(f"{role} approval is not bound to the current upload metadata.")
    return {
        "status": "approved",
        "schema_version": 2,
        "asset_sha256": expected_assets,
        "metadata_sha256": expected_metadata,
        "reviewer_count": len(reviewer_ids),
    }

