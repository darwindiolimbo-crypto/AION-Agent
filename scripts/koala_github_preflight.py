from __future__ import annotations

"""Repository-side KoalaTV asset audit.

This script never generates media, renders video, or uploads to YouTube. It checks
what is actually present in the checkout and writes a cloud-side rendering queue.
Final FFprobe/decode, listening review, and MP4 rendering remain GitHub-hosted Ubuntu tasks.
"""

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "production" / "music_lyric_videos"
MANIFEST = BASE / "weekly_manifest.json"
OUT_DIR = BASE / "preflight"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def resolve_repo_file(value: Any) -> Path | None:
    if not isinstance(value, str) or not value.strip():
        return None
    candidate = (ROOT / value.strip()).resolve()
    try:
        candidate.relative_to(ROOT)
    except ValueError:
        return None
    return candidate


def inspect_file(value: Any, expected_sha256: str | None = None) -> dict[str, Any]:
    if not isinstance(value, str) or not value.strip():
        return {"status": "MISSING_PATH", "path": value or ""}
    raw_path = Path(value.strip()).expanduser()
    device_path = raw_path.is_absolute() and str(raw_path).startswith("/storage/emulated/0/Music/")
    path = raw_path if device_path else resolve_repo_file(value)
    if path is None:
        return {"status": "INVALID_PATH", "path": value}
    if not path.is_file():
        return {"status": "DEVICE_ONLY_PATH" if device_path else "MISSING_FILE", "path": value}
    result = {
        "status": "PRESENT",
        "path": value,
        "bytes": path.stat().st_size,
        "sha256": sha256_file(path),
    }
    if result["bytes"] <= 0:
        result["status"] = "EMPTY_FILE"
    elif expected_sha256 and result["sha256"].lower() != str(expected_sha256).lower():
        result["status"] = "HASH_MISMATCH"
        result["expected_sha256"] = expected_sha256
    return result


def inspect_image(value: Any) -> dict[str, Any]:
    result = inspect_file(value)
    if result["status"] != "PRESENT":
        return result
    path = resolve_repo_file(value)
    try:
        with Image.open(path) as image:
            image.verify()
        with Image.open(path) as image:
            result["format"] = image.format
            result["width"], result["height"] = image.size
        if result["format"] not in {"JPEG", "PNG", "WEBP"}:
            result["status"] = "INVALID_IMAGE_FORMAT"
        elif result["width"] < 1280 or result["height"] < 720:
            result["status"] = "IMAGE_TOO_SMALL"
        elif not 1.6 <= result["width"] / result["height"] <= 1.9:
            result["status"] = "IMAGE_NOT_LANDSCAPE_16_9"
    except Exception as exc:
        result["status"] = "INVALID_IMAGE"
        result["error"] = str(exc)[:300]
    return result


def inspect_entry(entry: dict[str, Any]) -> dict[str, Any]:
    audio = inspect_file(entry.get("audio_file"), entry.get("audio_sha256"))
    lyrics = inspect_file(entry.get("lyrics_text_file"))
    lrc = inspect_file(entry.get("lyrics_file"))
    srt = inspect_file(entry.get("srt_file"))
    artwork = inspect_image(entry.get("background_file"))

    rights = entry.get("rights") if isinstance(entry.get("rights"), dict) else {}
    rights_blockers = []
    for right_name in ("master", "composition", "lyrics"):
        item = rights.get(right_name) if isinstance(rights.get(right_name), dict) else {}
        evidence_path = resolve_repo_file(item.get("evidence_file"))
        if item.get("status") != "CLEARED" or not evidence_path or not evidence_path.is_file():
            rights_blockers.append(right_name + "_rights_not_cleared_or_evidence_missing")
            continue
        try:
            rights_doc = json.loads(evidence_path.read_text(encoding="utf-8"))
            track = rights_doc.get("track", {})
            if rights_doc.get("status") not in {"CLEARED", "VERIFIED"} or any(track.get(key) != entry.get(key) for key in ("territory", "rank", "artist", "title", "chart_week")):
                rights_blockers.append(right_name + "_rights_evidence_invalid_or_wrong_track")
        except (OSError, ValueError, json.JSONDecodeError):
            rights_blockers.append(right_name + "_rights_evidence_unreadable")
    alignment = entry.get("lyric_alignment") or {}
    alignment_status = alignment.get("status", "MISSING")
    evidence = inspect_file(alignment.get("evidence_file"))
    alignment_errors = []
    evidence_data = {}
    if evidence.get("status") == "PRESENT":
        try:
            evidence_path = resolve_repo_file(alignment.get("evidence_file"))
            evidence_data = json.loads(evidence_path.read_text(encoding="utf-8"))
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            alignment_errors.append(f"evidence_unreadable:{type(exc).__name__}")
    else:
        alignment_errors.append("alignment_evidence_missing")
    if alignment_status != "VERIFIED":
        alignment_errors.append("manifest_alignment_not_verified")
    if not audio.get("sha256") or alignment.get("audio_sha256") != audio.get("sha256"):
        alignment_errors.append("alignment_audio_hash_missing_or_mismatched")
    if not lrc.get("sha256") or alignment.get("lyrics_sha256") != lrc.get("sha256"):
        alignment_errors.append("alignment_lrc_hash_missing_or_mismatched")
    if evidence_data.get("status") != "VERIFIED":
        alignment_errors.append("evidence_status_not_verified")
    if evidence_data.get("audio_sha256") != audio.get("sha256"):
        alignment_errors.append("evidence_audio_hash_mismatched")
    if evidence_data.get("lyrics_sha256") != lrc.get("sha256"):
        alignment_errors.append("evidence_lrc_hash_mismatched")
    if alignment.get("method") == "gemini_audio_alignment":
        receipt = evidence_data.get("request_receipt")
        if not isinstance(receipt, dict) or receipt.get("provider") != "gemini" or receipt.get("http_status") != 200:
            alignment_errors.append("real_gemini_request_receipt_missing")
        text_sha = lyrics.get("sha256")
        if not text_sha or evidence_data.get("lyrics_text_sha256") != text_sha:
            alignment_errors.append("source_lyrics_text_hash_missing_or_mismatched")
    alignment_hash_ok = not any("hash_" in item or "hash" in item for item in alignment_errors)
    alignment_valid = not alignment_errors

    required = {
        "audio": audio,
        "lyrics_text": lyrics,
        "lrc": lrc,
        "srt": srt,
        "artwork": artwork,
        "rights": {"status": "PRESENT" if not rights_blockers else "BLOCKED", "blockers": rights_blockers},
    }
    missing_or_invalid = [
        name for name, item in required.items() if item.get("status") != "PRESENT"
    ]
    if not alignment_valid:
        missing_or_invalid.append("verified_audio_bound_lyric_alignment")

    ready = not missing_or_invalid
    return {
        "track": {
            key: entry.get(key)
            for key in ("territory", "chart", "chart_week", "rank", "artist", "title")
        },
        "assets": required,
        "lyric_alignment": {
            "manifest_status": alignment_status,
            "audio_hash_matches": alignment.get("audio_sha256") == audio.get("sha256") and bool(audio.get("sha256")),
            "lrc_hash_matches": alignment.get("lyrics_sha256") == lrc.get("sha256") and bool(lrc.get("sha256")),
            "evidence_file": evidence,
            "ready": alignment_valid,
            "blockers": alignment_errors,
        },
        "cloud_requirements": [
            "FFprobe the exact source MP3 on the cloud runner",
            "verify full duration and decode of the final 1920x1080 MP4",
            "check source-audio integrity and audio/video synchronization",
            "human listening review at opening, middle, and ending",
            "verify every LRC/SRT cue against the sung words",
        ],
        "status": "READY_FOR_CLOUD_RENDER" if ready else "BLOCKED_ASSETS_OR_RIGHTS",
        "blockers": missing_or_invalid,
    }


def main() -> int:
    if not MANIFEST.is_file():
        raise SystemExit(f"Weekly manifest not found: {MANIFEST}")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    entries = manifest.get("entries")
    if not isinstance(entries, list) or not entries:
        raise SystemExit("Weekly manifest has no entries")

    inspected = [inspect_entry(row) for row in entries if isinstance(row, dict)]
    ready = sum(row["status"] == "READY_FOR_CLOUD_RENDER" for row in inspected)
    blocked = len(inspected) - ready
    generated_at = datetime.now(timezone.utc).isoformat()
    report = {
        "generated_at": generated_at,
        "week_key": manifest.get("week_key"),
        "manifest_path": str(MANIFEST.relative_to(ROOT)),
        "scope": "repository_asset_presence_and_hash_audit_only",
        "media_generated": False,
        "video_rendered": False,
        "youtube_upload_attempted": False,
        "cloud_runner_required": "ubuntu-latest",
        "entry_count": len(inspected),
        "ready_for_cloud": ready,
        "blocked": blocked,
        "status": "READY_FOR_CLOUD_RENDER" if blocked == 0 else "BLOCKED_ASSETS_INCOMPLETE",
        "entries": inspected,
    }
    queue = {
        "generated_at": generated_at,
        "week_key": manifest.get("week_key"),
        "execution_environment": "GitHub-hosted ubuntu-latest",
        "cloud_worker_may_render": True,
        "cloud_worker_may_upload": False,
        "items": [
            {
                "track": row["track"],
                "status": row["status"],
                "blockers": row["blockers"],
                "required_next_step": (
                    "Run full-track FFprobe/QA and render the full-length MP4 on GitHub-hosted Ubuntu."
                    if row["status"] == "READY_FOR_CLOUD_RENDER"
                    else "Complete missing source-bound assets and evidence before rendering."
                ),
            }
            for row in inspected
        ],
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "latest_preflight.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (OUT_DIR / "cloud_render_queue.json").write_text(
        json.dumps(queue, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"KoalaTV repository audit: {len(inspected)} tracks; "
        f"{ready} ready for GitHub-hosted Ubuntu QA/render; {blocked} blocked. "
        "No media generated, rendered, or uploaded."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
