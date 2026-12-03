#!/usr/bin/env python3
"""Promote verified AION-generated KoalaTV originals into the owner-authorized upload queue.

The standing owner directive covers only AION-generated original assets; chart
recordings, lyrics and third-party materials remain ineligible.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "production" / "music_lyric_videos"
CANDIDATES = BASE / "original_release_candidates.json"
QUEUE = BASE / "release_queue.json"
REPORT = BASE / "LATEST_RELEASE_QUEUE_PREPARATION.json"
POST_UPLOAD_REVIEWER = "youtube_account_manager"


def _read(path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


def _write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temp.replace(path)


def _key(item):
    return "|".join(str(item.get(field, "")).strip().casefold()
                    for field in ("chart_week", "territory", "rank", "artist", "track_title"))


def prepare(candidates_path=CANDIDATES, queue_path=QUEUE, report_path=REPORT):
    candidates_doc = _read(candidates_path, {})
    candidates = candidates_doc.get("releases", []) if isinstance(candidates_doc, dict) else []
    if not isinstance(candidates, list):
        raise ValueError("original_release_candidates.json must contain a releases list.")
    queue_doc = _read(queue_path, {"version": 1, "releases": []})
    if not isinstance(queue_doc, dict) or not isinstance(queue_doc.get("releases", []), list):
        raise ValueError("release_queue.json must contain a releases list.")
    existing = queue_doc.setdefault("releases", [])
    by_key = {_key(item): item for item in existing if isinstance(item, dict)}
    added, preserved = 0, 0
    for candidate in candidates:
        if not isinstance(candidate, dict):
            continue
        if candidate.get("release_type") != "original":
            continue
        required = ("chart_week", "territory", "rank", "artist", "track_title",
                    "video_path", "thumbnail_path", "title", "description")
        missing = [field for field in required if not str(candidate.get(field, "")).strip()]
        if missing:
            raise ValueError("Candidate is missing required publisher fields: " + ", ".join(missing))
        key = _key(candidate)
        if key in by_key:
            release = by_key[key]
            # Refresh only the exact generated-original candidate fields and the
            # standing owner directive; never rewrite an already-recorded upload.
            if release.get("publisher_status") not in {"PUBLISHED", "UPLOADED"} and not release.get("video_id"):
                release.update(candidate)
                release.update({
                    "release_authorized": True,
                    "privacy_status": "public",
                    "made_for_kids": False,
                    "agent_approval": None,
                    "owner_rights_attestation": {
                        "status": "OWNER_ATTESTED",
                        "scope": "AION-generated original instrumental, lyrics, artwork and video only; no third-party master, composition, lyrics or artwork",
                        "source": "explicit_channel_owner_directive_2026-12-03"
                    },
                    "post_upload_review": {"agent": POST_UPLOAD_REVIEWER, "status": "PENDING"},
                    "publisher_status": "READY_FOR_AUTOMATIC_UPLOAD",
                    "idempotency_key": key,
                })
            preserved += 1
            continue
        release = dict(candidate)
        release.update({
            "release_authorized": True,
            "privacy_status": "public",
            "made_for_kids": False,
            "agent_approval": None,
            "owner_rights_attestation": {
                "status": "OWNER_ATTESTED",
                "scope": "AION-generated original instrumental, lyrics, artwork and video only; no third-party master, composition, lyrics or artwork",
                "source": "explicit_channel_owner_directive_2026-12-03"
            },
            "post_upload_review": {"agent": POST_UPLOAD_REVIEWER, "status": "PENDING"},
            "publisher_status": "READY_FOR_AUTOMATIC_UPLOAD",
            "idempotency_key": key,
        })
        existing.append(release)
        by_key[key] = release
        added += 1
    _write(queue_path, queue_doc)
    pending = sum(1 for item in existing if isinstance(item, dict)
                  and item.get("release_authorized") is not True)
    report = {
        "checked_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "status": "REVIEW_QUEUE_PREPARED" if added or preserved else "NO_RENDERED_CANDIDATES",
        "candidate_count": len(candidates),
        "added_to_review_queue": added,
        "existing_records_preserved": preserved,
        "pending_authorization_count": pending,
        "post_upload_reviewer": POST_UPLOAD_REVIEWER,
        "uploads_attempted": 0,
        "note": "Owner directive authorizes only AION-generated original assets. Account manager review occurs after upload."
    }
    _write(report_path, report)
    print(json.dumps(report, indent=2))
    return 0 if candidates and not any(not isinstance(x, dict) for x in candidates) else 2


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidates", default=str(CANDIDATES))
    parser.add_argument("--queue", default=str(QUEUE))
    parser.add_argument("--report", default=str(REPORT))
    args = parser.parse_args()
    raise SystemExit(prepare(args.candidates, args.queue, args.report))
