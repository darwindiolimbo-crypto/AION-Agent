"""Hash-bound, fail-closed approval gate for unattended YouTube releases."""
import hashlib
import json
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
    missing = sorted(role for role in REQUIRED_APPROVERS if approvals.get(role) != "approved")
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
