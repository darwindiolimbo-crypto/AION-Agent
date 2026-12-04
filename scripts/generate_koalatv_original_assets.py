#!/usr/bin/env python3
"""Fail-closed preflight for original KoalaTV audio assets.

This module intentionally does not synthesize audio, invent lyrics, create artwork,
or mutate the weekly manifest. Rendering must remain blocked until a genuine
full-length original vocal recording provider is configured and can supply
verifiable source provenance and audio-derived lyric timing.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "production" / "music_lyric_videos"
REPORT = BASE / "LATEST_ORIGINAL_ASSET_GENERATION_RUN.json"


def main() -> int:
    BASE.mkdir(parents=True, exist_ok=True)
    report = {
        "status": "BLOCKED_NO_GENUINE_VOCAL_PROVIDER",
        "checked_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "target_count": 20,
        "generated_count": 0,
        "provider": None,
        "provider_configured": False,
        "files_created": [],
        "manifest_modified": False,
        "paid_api_used": False,
        "release_status": "NOT_AUTHORIZED",
        "blockers": [
            "No genuine full-length original vocal recording provider is configured.",
            "Procedural/instrumental placeholder audio is prohibited.",
            "Template or evenly spaced lyrics are prohibited; LRC/SRT timing must be derived from the actual vocal recording.",
            "Song-specific animated GIFs and artwork require verifiable original generation evidence.",
        ],
        "required_before_render": [
            "A genuine full-length original vocal recording for every entry.",
            "Audio-derived timed LRC and SRT aligned to the actual vocals.",
            "A unique song-related animated GIF and matching artwork for every entry.",
            "SHA-256 hashes and provider/source provenance for every asset.",
        ],
    }
    REPORT.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\\n",
        encoding="utf-8",
    )
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
