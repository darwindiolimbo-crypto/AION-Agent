from __future__ import annotations

"""Repository-side KoalaTV asset audit.

This script never generates media, renders video, or uploads to YouTube. It checks
what is actually present in the checkout and writes a phone-side rendering queue.
Final FFprobe/decode, listening review, and MP4 rendering remain Termux tasks.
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
    path = resolve_repo_file(value)
    if path is None:
        return {"status": "INVALID_PATH", "path": value}
    if not path.is_file():
        return {"status": "MISSING_FILE", "path": value}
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

    alignment = entry.get("lyric_alignment") or {}
    alignment_audio_sha = alignment.get("audio_sha256")
    alignment_hash_ok = (
        not alignment_audio_sha
        or (audio.get("sha256") and alignment_audio_sha == audio.get("sha256"))
    )
    alignment_status = alignment.get("status", "MISSING")
    alignment_valid = alignment_status == "VERIFIED" and alignment_hash_ok

    required = {
        "audio": audio,
        "lyrics_text": lyrics,
        "lrc": lrc,
        "srt": srt,
        "artwork": artwork,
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
            "audio_hash_matches": alignment_hash_ok,
            "ready": alignment_valid,
            "evidence_file": alignment.get("evidence_file"),
        },
        "termux_requirements": [
            "FFprobe the exact source MP3 on the Android device",
            "verify full duration and decode of the final 1920x1080 MP4",
            "check source-audio integrity and audio/video synchronization",
            "human listening review at opening, middle, and ending",
            "verify every LRC/SRT cue against the sung words",
        ],
        "status": "READY_FOR_TERMUX_QA_AND_RENDER" if ready else "BLOCKED_MISSING_ASSETS",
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
    ready = sum(row["status"] == "READY_FOR_TERMUX_QA_AND_RENDER" for row in inspected)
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
        "termux_device_verified": False,
        "entry_count": len(inspected),
        "ready_for_termux": ready,
        "blocked": blocked,
        "status": "READY_FOR_TERMUX_HANDOFF" if blocked == 0 else "BLOCKED_ASSETS_INCOMPLETE",
        "entries": inspected,
    }
    queue = {
        "generated_at": generated_at,
        "week_key": manifest.get("week_key"),
        "execution_environment": "Android Termux on owner's device",
        "cloud_worker_may_render": False,
        "cloud_worker_may_upload": False,
        "items": [
            {
                "track": row["track"],
                "status": row["status"],
                "blockers": row["blockers"],
                "required_next_step": (
                    "Run device FFprobe/QA, then render full-length MP4 in Termux."
                    if row["status"] == "READY_FOR_TERMUX_QA_AND_RENDER"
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
    (OUT_DIR / "termux_render_queue.json").write_text(
        json.dumps(queue, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"KoalaTV repository audit: {len(inspected)} tracks; "
        f"{ready} ready for Termux QA/render; {blocked} blocked. "
        "No media generated, rendered, or uploaded."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
