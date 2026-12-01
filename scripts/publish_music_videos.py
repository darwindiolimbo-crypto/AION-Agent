#!/usr/bin/env python3
"""Publish only rights-cleared, four-review, hash-bound music releases to the verified channel."""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from modules.departments.metadata_workflow import validate_agent_approval
from modules.departments.youtube_ops import (
    upload_thumbnail_file,
    upload_video_file,
    verify_public_video,
    verify_upload_channel,
    _request,
)
from scripts.music_lyric_video_pipeline import MANIFEST, ROOT, monetization_rights_status, validate_entry

BASE = ROOT / "production" / "music_lyric_videos"
DEFAULT_QUEUE = BASE / "release_queue.json"
LEDGER = BASE / "upload_ledger.json"
REPORT = BASE / "LATEST_PUBLISHER_RUN.json"


def utc_now():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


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
    for entry in manifest.get("entries", []):
        if all((
            entry.get("chart_week") == release.get("chart_week"),
            entry.get("territory") == release.get("territory"),
            entry.get("rank") == release.get("rank"),
            str(entry.get("artist", "")).strip().casefold()
                == str(release.get("artist", "")).strip().casefold(),
            str(entry.get("title", "")).strip().casefold()
                == str(release.get("track_title", "")).strip().casefold(),
        )):
            return entry
    raise ValueError("Release does not match an exact chart entry in weekly_manifest.json.")


def verify_uploaded_visibility(video_id, privacy_status, made_for_kids):
    if privacy_status == "public":
        return verify_public_video(video_id, require_made_for_kids=made_for_kids)
    result = _request("GET", "videos", {"part": "status", "id": video_id})
    items = result.get("items", [])
    return bool(items and items[0].get("id") == video_id
                and items[0].get("status", {}).get("privacyStatus") == privacy_status)


def run(queue_path=DEFAULT_QUEUE):
    queue_path = Path(queue_path)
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
        write_json(REPORT, report)
        print(json.dumps(report, indent=2))
        return 0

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
            entry = find_manifest_entry(manifest, release)
            rights_errors = validate_entry(entry)
            if rights_errors:
                raise ValueError("Rights/assets are not cleared: " + "; ".join(rights_errors))
            monetization_status = monetization_rights_status(entry)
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
            video = safe_repo_file(release.get("video_path"), "video")
            thumbnail = safe_repo_file(release.get("thumbnail_path"), "thumbnail")
            approval = release.get("agent_approval")
            validate_agent_approval(
                approval, video, title, description, category_id, tags,
                thumbnail_path=thumbnail,
            )
            channel = verify_upload_channel()
            event.update({
                "status": "uploading",
                "target_channel": channel,
                "video_sha256": approval.get("file_sha256"),
                "thumbnail_sha256": approval.get("thumbnail_sha256"),
                "metadata_sha256": approval.get("metadata_sha256"),
                "privacy_status_requested": privacy_status,
                "monetization_rights": monetization_status,
                "copyright_claim_status": str(release.get("copyright_claim_status", "not_checked")),
                "revenue_sharing": (
                    "manual_youtube_studio_choice_required"
                    if str(release.get("copyright_claim_status", "")).casefold() in {"active", "claimed", "persistent"}
                    else "not_checked_by_youtube_data_api"
                ),
                "monetization_note": (
                    "Do not independently enable channel monetization unless the master and composition grants permit it. "
                    "If a persistent Content ID claim exists and YouTube Studio offers revenue sharing, select that option "
                    "in Studio; the Data API cannot set it."
                ),
                "started_at": utc_now(),
            })
            write_json(LEDGER, ledger)

            receipt = upload_video_file(
                video, title, description, category_id, tags,
                privacy_status=privacy_status,
                department="youtube_publisher",
                agent_approval=approval,
                thumbnail_path=thumbnail,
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

            upload_thumbnail_file(
                video_id, thumbnail, approval, video, title,
                description, category_id, tags,
            )
            visible = verify_uploaded_visibility(video_id, privacy_status, made_for_kids)
            if not visible:
                raise RuntimeError(
                    "YouTube returned an upload ID but the requested channel visibility "
                    "could not be verified."
                )
            event.update({
                "status": "published" if privacy_status == "public" else "uploaded_" + privacy_status,
                "thumbnail_status": "uploaded",
                "visibility_verified": True,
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
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--queue", default=str(DEFAULT_QUEUE))
    args = parser.parse_args()
    raise SystemExit(run(args.queue))
