#!/usr/bin/env python3
"""Publish verified chart lyric videos only after exact-file approvals and owner authorization."""
from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path
import sys

# Support direct execution via `python scripts/publish_music_videos.py`.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from modules.departments.metadata_workflow import validate_music_release_approval
from modules.departments.youtube_ops import (
    upload_thumbnail_file,
    upload_video_file,
    verify_public_video,
    verify_upload_channel,
    youtube_post_upload_status,
    _request,
)
from scripts.music_lyric_video_pipeline import MANIFEST, ROOT, validate_entry

BASE = ROOT / "production" / "music_lyric_videos"
DEFAULT_QUEUE = BASE / "release_queue.json"
LEDGER = BASE / "upload_ledger.json"
REPORT = BASE / "LATEST_PUBLISHER_RUN.json"


def utc_now():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def is_definitive_upload_rejection(error):
    """A 4xx upload-initiation response means YouTube rejected the request before a video ID."""
    match = re.search(r"YouTube upload initiation\\s+(\\d{3})", str(error))
    return bool(match and 400 <= int(match.group(1)) < 500)


def read_json(path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temp.replace(path)


def safe_repo_file(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} path is missing.")
    path = (ROOT / value).resolve()
    if ROOT.resolve() not in path.parents or not path.is_file() or path.stat().st_size <= 0:
        raise ValueError(f"{label} must be a non-empty file inside the repository: {value}")
    return path


def release_key(release):
    return "|".join((
        str(release.get("chart_week", "")).strip(),
        str(release.get("territory", "")).strip(),
        str(release.get("rank", "")).strip(),
        str(release.get("artist", "")).strip().casefold(),
        str(release.get("track_title", "")).strip().casefold(),
    ))


def find_manifest_entry(manifest, release):
    release_type = release.get("release_type", "chart")
    for entry in manifest.get("entries", []):
        base_match = all((
            entry.get("chart_week") == release.get("chart_week"),
            entry.get("territory") == release.get("territory"),
            entry.get("rank") == release.get("rank"),
        ))
        if not base_match:
            continue
        if release_type == "original":
            creative = entry.get("creative_work", {})
            artist = creative.get("artist", "") if isinstance(creative, dict) else ""
            title = creative.get("title", "") if isinstance(creative, dict) else ""
        else:
            artist = entry.get("artist", "")
            title = entry.get("title", "")
        if (str(artist).strip().casefold() == str(release.get("artist", "")).strip().casefold()
                and str(title).strip().casefold() == str(release.get("track_title", "")).strip().casefold()):
            return entry
    raise ValueError("Release does not match an exact chart or KoalaTV original entry in weekly_manifest.json.")


def verify_uploaded_visibility(video_id, privacy_status, made_for_kids):
    if privacy_status == "public":
        return verify_public_video(video_id, require_made_for_kids=made_for_kids)
    result = _request("GET", "videos", {"part": "status", "id": video_id})
    items = result.get("items", [])
    return bool(items and items[0].get("id") == video_id
                and items[0].get("status", {}).get("privacyStatus") == privacy_status)


def run(queue_path=DEFAULT_QUEUE, report_path=None):
    queue_path = Path(queue_path)
    report_path = Path(report_path or REPORT)
    queue = read_json(queue_path, {"releases": []})
    releases = queue.get("releases", []) if isinstance(queue, dict) else []
    if not isinstance(releases, list):
        raise ValueError("release_queue.json must contain a releases list.")
    if not releases:
        report = {
            "checked_at": utc_now(),
            "status": "NO_APPROVED_RELEASES",
            "uploads_attempted": 0,
            "message": "No approved release records; no YouTube upload was attempted.",
        }
        write_json(report_path, report)
        print(json.dumps(report, indent=2))
        # An empty queue means no upload happened. Surface that as a failed
        # publishing run so CI cannot report success without a release.
        return 2

    manifest = read_json(MANIFEST, {})
    ledger = read_json(LEDGER, {"version": 1, "events": []})
    if not isinstance(ledger, dict):
        ledger = {"version": 1, "events": []}
    events = ledger.setdefault("events", [])
    if not isinstance(events, list):
        raise ValueError("Upload ledger events must be a list.")

    outcomes = []
    for release in releases:
        key = release_key(release)
        prior = next((event for event in events if event.get("idempotency_key") == key), None)
        if prior and prior.get("status") != "blocked":
            prior_status = prior.get("status")
            outcomes.append({
                "idempotency_key": key,
                "status": (
                    "SKIPPED_ALREADY_RECORDED"
                    if prior_status in {"published", "uploaded_private", "uploaded_unlisted"}
                    else "SKIPPED_REQUIRES_MANUAL_RECONCILIATION"
                ),
                "video_id": prior.get("video_id"),
                "ledger_status": prior_status,
            })
            continue

        event = prior if prior else {
            "idempotency_key": key,
            "chart_week": release.get("chart_week"),
            "territory": release.get("territory"),
            "rank": release.get("rank"),
            "artist": release.get("artist"),
            "track_title": release.get("track_title"),
            "status": "preflight",
            "checked_at": utc_now(),
        }
        if prior is None:
            events.append(event)
        else:
            event.update({"status": "preflight", "error": None, "checked_at": utc_now()})
        try:
            if release.get("release_authorized") is not True:
                raise ValueError("release_authorized must be true after all required gates pass.")
            release_type = release.get("release_type", "chart")
            if release_type not in {"chart", "original"}:
                raise ValueError("This release queue is chart-only except for explicitly marked KoalaTV original chart-referenced releases; non-chart and test releases are not accepted.")
            video = safe_repo_file(release.get("video_path"), "video")
            thumbnail = safe_repo_file(release.get("thumbnail_path"), "thumbnail")
            entry = find_manifest_entry(manifest, release)
            validation_errors = validate_entry(entry)
            if validation_errors:
                raise ValueError("Manifest asset or technical QA is not cleared: " + "; ".join(validation_errors))
            if release_type == "original":
                attestation = entry.get("original_work_rights", {})
                if not isinstance(attestation, dict) or attestation.get("status") != "OWNER_ATTESTED":
                    raise ValueError("Owner directive does not attest this generated original package.")
            asset_paths = {
                "video": video,
                "audio": safe_repo_file(entry.get("audio_file"), "audio"),
                "lyrics_lrc": safe_repo_file(entry.get("lyrics_file"), "LRC lyrics"),
                "lyrics_srt": safe_repo_file(entry.get("srt_file"), "SRT subtitles"),
                "background_jpg": safe_repo_file(entry.get("background_file"), "song-specific Gemini JPG background"),
                "thumbnail": thumbnail,
            }
            privacy_status = release.get("privacy_status")
            if privacy_status not in {"private", "unlisted", "public"}:
                raise ValueError("privacy_status must be explicitly private, unlisted or public.")
            made_for_kids = release.get("made_for_kids")
            if not isinstance(made_for_kids, bool):
                raise ValueError("made_for_kids must be explicitly true or false.")
            title = release.get("title")
            description = release.get("description", "")
            category_id = str(release.get("category_id", "10"))
            tags = release.get("tags", [])
            if not isinstance(tags, list) or any(not isinstance(tag, str) for tag in tags):
                raise ValueError("tags must be a list of strings.")
            if not isinstance(title, str) or not title.strip():
                raise ValueError("A non-empty upload title is required.")
            approval_summary = validate_music_release_approval(
                release.get("agent_approval"),
                asset_paths,
                title,
                description,
                category_id,
                tags,
            )
            if release.get("release_authorized") is not True:
                raise ValueError("Owner directive authorization is missing.")
            if release_type == "original" and (
                not isinstance(release.get("owner_rights_attestation"), dict)
                or release["owner_rights_attestation"].get("status") != "OWNER_ATTESTED"
            ):
                raise ValueError("Original release queue lacks the owner directive attestation.")
            channel = verify_upload_channel()
            event.update({
                "status": "uploading",
                "target_channel": channel,
                "video_sha256": __import__("hashlib").sha256(video.read_bytes()).hexdigest(),
                "thumbnail_sha256": __import__("hashlib").sha256(thumbnail.read_bytes()).hexdigest(),
                "approved_asset_sha256": approval_summary["asset_sha256"],
                "approved_metadata_sha256": approval_summary["metadata_sha256"],
                "independent_reviewer_count": approval_summary["reviewer_count"],
                "privacy_status_requested": privacy_status,
                "started_at": utc_now(),
            })
            write_json(LEDGER, ledger)

            receipt = upload_video_file(
                video, title, description, category_id, tags,
                privacy_status=privacy_status,
                department="youtube_publisher",
                approved=True,
                thumbnail_path=None,
                made_for_kids=made_for_kids,
            )
            video_id = receipt.get("id")
            if not video_id:
                raise RuntimeError("YouTube upload response did not contain a video ID.")
            event.update({
                "status": "video_uploaded_thumbnail_pending",
                "video_id": video_id,
                "upload_receipt": receipt,
                "uploaded_at": utc_now(),
            })
            write_json(LEDGER, ledger)

            thumbnail_receipt = upload_thumbnail_file(
                video_id, thumbnail, release.get("agent_approval"),
                video, title, description, category_id, tags,
                music_asset_paths=asset_paths,
            )
            if not isinstance(thumbnail_receipt, dict) or not thumbnail_receipt.get("items"):
                raise RuntimeError("YouTube thumbnail API returned no thumbnail receipt.")
            visible = verify_uploaded_visibility(video_id, privacy_status, made_for_kids)
            if not visible:
                raise RuntimeError(
                    "YouTube returned an upload ID but the requested channel visibility "
                    "could not be verified."
                )
            try:
                youtube_state = youtube_post_upload_status(
                    video_id, department="youtube_account_manager"
                )
            except Exception as status_exc:
                youtube_state = {
                    "video_id": video_id,
                    "readback_status": "UNAVAILABLE",
                    "readback_error": f"{type(status_exc).__name__}: {str(status_exc)[:500]}",
                    "content_id_claim_status": "NOT_EXPOSED_BY_STANDARD_YOUTUBE_DATA_API",
                    "claim_check_required_in_studio": True,
                }
            event.update({
                "status": "published" if privacy_status == "public" else "uploaded_" + privacy_status,
                "thumbnail_status": "uploaded",
                "thumbnail_receipt": thumbnail_receipt,
                "visibility_verified": True,
                "youtube_processing_readback": youtube_state,
                "content_id_claim_status": "AWAITING_ACCOUNT_MANAGER_YOUTUBE_STUDIO_INSPECTION",
                "content_id_claim_checked_at": None,
                "public_url": f"https://www.youtube.com/watch?v={video_id}" if privacy_status == "public" else None,
                "verified_at": utc_now(),
            })
            write_json(LEDGER, ledger)
            outcomes.append({
                "idempotency_key": key,
                "status": event["status"],
                "video_id": video_id,
                "channel": channel,
                "public_url": event.get("public_url"),
            })
        except Exception as exc:
            event["status"] = (
                "video_uploaded_thumbnail_pending" if event.get("video_id")
                else "upload_rejected" if event.get("status") == "uploading" and is_definitive_upload_rejection(exc)
                else "upload_uncertain" if event.get("status") == "uploading"
                else "blocked"
            )
            event["error"] = f"{type(exc).__name__}: {str(exc)[:1200]}"
            event["updated_at"] = utc_now()
            write_json(LEDGER, ledger)
            outcomes.append({
                "idempotency_key": key,
                "status": event["status"],
                "error": event["error"],
            })

    report = {
        "checked_at": utc_now(),
        "status": "PUBLISHED" if outcomes and all(item["status"] in {"published", "uploaded_private", "uploaded_unlisted", "SKIPPED_ALREADY_RECORDED"} for item in outcomes) else "COMPLETED_WITH_BLOCKERS",
        "uploads_attempted": sum(1 for item in outcomes if item["status"] in {"published", "uploaded_private", "uploaded_unlisted"}),
        "outcomes": outcomes,
    }
    write_json(REPORT, report)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["status"] == "PUBLISHED" else 2


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--queue", default=str(DEFAULT_QUEUE))
    parser.add_argument("--report", default=None)
    args = parser.parse_args()
    raise SystemExit(run(args.queue, args.report))
