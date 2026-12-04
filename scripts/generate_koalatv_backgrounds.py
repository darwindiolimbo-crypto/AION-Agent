#!/usr/bin/env python3
"""Fail-closed guard when Gemini has not supplied real image output.

This module creates no media. Gemini must return actual image bytes; FFmpeg in
Android Termux can then assemble those bytes into a song-specific animated GIF.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "production" / "music_lyric_videos"
REPORT = BASE / "LATEST_BACKGROUND_GENERATION_RUN.json"


def main() -> int:
    BASE.mkdir(parents=True, exist_ok=True)
    report = {
        "status": "BLOCKED_GEMINI_IMAGE_OUTPUT_NOT_CONFIGURED",
        "checked_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "provider_required": "Gemini image output",
        "gif_assembly_provider": "FFmpeg in Android Termux",
        "generated_count": 0,
        "target_count": 20,
        "files_created": [],
        "manifest_modified": False,
        "paid_api_used": False,
        "reason": (
            "No Gemini image-output response was supplied. A text prompt is not "
            "an image asset. Do not call a paid image model without explicit owner "
            "authorization or verified free access; do not substitute another backend."
        ),
    }
    REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
