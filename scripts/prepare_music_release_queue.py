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
REQUIRED_REVIEWERS = (
    "seo_specialist", "story_editor", "audience_growth_agent", "child_safety_reviewer",
)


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
                prior_approval = release.get("agent_approval")
                prior_authorized = release.get("release_authorized") is True
                candidate_approval = candidate.get("agent_approval")
                release.update(candidate)
                release["agent_approval"] = (
                    candidate_approval if isinstance(candidate_approval, dict)
                    else prior_approval if isinstance(prior_approval, dict)
                    else None
                )
                # Queue preparation never grants release authorization. A prior
                # approval may be preserved for exact-hash revalidation only.
                preserved_approval = release.get("agent_approval")
                complete_approval_structure = (
                    isinstance(preserved_approval, dict)
                    and preserved_approval.get("schema_version") == 2
                    and preserved_approval.get("status") == "approved"
                    and isinstance(preserved_approval.get("approvals"), dict)
                    and all(
                        isinstance(preserved_approval["approvals"].get(role), dict)
                        and preserved_approval["approvals"][role].get("status") == "approved"
                        for role in REQUIRED_REVIEWERS
                    )
                )
                release["release_authorized"] = bool(
                    prior_authorized and complete_approval_structure
                )
                release.update({
                    "privacy_status": "public",
                    "made_for_kids": False,
                    "owner_rights_attestation": {
                        "status": "OWNER_ATTESTED",
                        "scope": "AION-generated original music, vocals, lyrics, artwork and video only; excludes third-party masters, compositions, lyrics and artwork",
                        "source": "explicit_channel_owner_directive_2026-12-03"
                    },
                    "post_upload_review": {"agent": POST_UPLOAD_REVIEWER, "status": "PENDING"},
                    "publisher_status": "PENDING_HASH_BOUND_INDEPENDENT_APPROVALS",
                    "idempotency_key": key,
                })
            preserved += 1
            continue
        release = dict(candidate)
        release.update({
            "release_authorized": False,
            "privacy_status": "public",
            "made_for_kids": False,
            "agent_approval": candidate.get("agent_approval") if isinstance(candidate.get("agent_approval"), dict) else None,
            "review_requests": {role: "PENDING" for role in REQUIRED_REVIEWERS},
            "owner_rights_attestation": {
                "status": "OWNER_ATTESTED",
                "scope": "AION-generated original music, vocals, lyrics, artwork and video only; excludes third-party masters, compositions, lyrics and artwork",
                "source": "explicit_channel_owner_directive_2026-12-03"
            },
            "post_upload_review": {"agent": POST_UPLOAD_REVIEWER, "status": "PENDING"},
            "publisher_status": "PENDING_HASH_BOUND_INDEPENDENT_APPROVALS",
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
        "note": "Queue preparation never authorizes uploads. The publisher requires explicit release authorization plus four distinct, timestamped approvals bound to the exact video, audio, LRC, SRT, GIF, artwork, thumbnail and metadata hashes. Account-manager post-upload review remains separate."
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
