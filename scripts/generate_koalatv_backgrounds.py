#!/usr/bin/env python3
"""Deprecated guard: local Pillow/procedural GIF generation is not release-eligible.

Weekly KoalaTV backgrounds must come from a real ComfyUI workflow with a
song-specific Gemini-authored prompt and verifiable animated GIF output.
This module intentionally creates no media and does not mutate the manifest.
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
        "status": "BLOCKED_COMFYUI_GIF_PROVIDER_NOT_CONFIGURED",
        "checked_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "provider_required": "ComfyUI with an approved open-source animation workflow",
        "prompt_provider_required": "Gemini",
        "generated_count": 0,
        "target_count": 20,
        "files_created": [],
        "manifest_modified": False,
        "paid_api_used": False,
        "comfyui_used": False,
        "reason": (
            "Pillow/procedural GIF generation is disabled for weekly KoalaTV releases. "
            "A reachable ComfyUI endpoint, valid API-format workflow, song-specific "
            "Gemini-authored prompt and real multi-frame GIF output are required."
        ),
    }
    REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
