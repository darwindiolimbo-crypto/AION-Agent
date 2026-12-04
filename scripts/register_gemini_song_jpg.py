#!/usr/bin/env python3
"""Register one owner-downloaded Gemini Apps JPG against a chart track in the manifest.

This helper does not call Gemini, download music, generate audio, or render video.
The owner creates/downloads the JPG in Gemini Apps, then supplies it here.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "production" / "music_lyric_videos"
ASSETS = BASE / "assets"
MANIFEST = BASE / "weekly_manifest.json"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--territory", required=True, choices=("global", "philippines"))
    parser.add_argument("--rank", required=True, type=int)
    parser.add_argument("--image", required=True, help="Path to the JPG saved from Gemini Apps")
    parser.add_argument("--prompt-file", required=True, help="Text file containing the exact Gemini image prompt")
    parser.add_argument("--visual-relevance", required=True, help="Explain how the scene reflects this song title/theme")
    args = parser.parse_args()

    if not MANIFEST.is_file():
        raise SystemExit(f"Manifest missing: {MANIFEST}")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    entries = manifest.get("entries")
    if not isinstance(entries, list):
        raise SystemExit("weekly_manifest.json must contain an entries array")
    entry = next((item for item in entries if isinstance(item, dict)
                  and item.get("territory") == args.territory
                  and item.get("rank") == args.rank), None)
    if entry is None:
        raise SystemExit(f"No manifest track found for {args.territory} rank {args.rank}")

    source = Path(args.image).expanduser().resolve()
    prompt_path = Path(args.prompt_file).expanduser().resolve()
    if not source.is_file() or source.stat().st_size == 0:
        raise SystemExit(f"Gemini JPG not found or empty: {source}")
    if source.suffix.lower() not in {".jpg", ".jpeg"}:
        raise SystemExit("Only a .jpg/.jpeg downloaded from Gemini Apps is accepted")
    if not prompt_path.is_file():
        raise SystemExit(f"Prompt file not found: {prompt_path}")
    prompt = prompt_path.read_text(encoding="utf-8").strip()
    if not prompt:
        raise SystemExit("Gemini image prompt is empty")
    artist, title = str(entry.get("artist", "")).strip(), str(entry.get("title", "")).strip()
    if not title or title.casefold() not in prompt.casefold():
        raise SystemExit("Prompt must explicitly include the exact song title so the artwork is title/theme-specific")
    with Image.open(source) as image:
        image.verify()
    with Image.open(source) as image:
        if image.format not in {"JPEG", "JPG"}:
            raise SystemExit("Input bytes are not JPEG")
        width, height = image.size
        if width < 1280 or height < 720 or not 1.6 <= width / height <= 1.9:
            raise SystemExit(f"JPG must be at least 1280x720 landscape 16:9; received {width}x{height}")

    safe_artist = re.sub(r"[^A-Za-z0-9_-]+", "_", artist).strip("_")[:48] or "artist"
    safe_title = re.sub(r"[^A-Za-z0-9_-]+", "_", title).strip("_")[:64] or "song"
    stem = f"{args.territory}_{args.rank:02d}_{safe_artist}_{safe_title}"
    image_dir = ASSETS / "gemini_jpg"
    image_dir.mkdir(parents=True, exist_ok=True)
    destination = image_dir / f"{stem}.jpg"
    evidence_path = image_dir / f"{stem}.evidence.json"
    if destination.exists() or evidence_path.exists():
        raise SystemExit(f"Refusing to overwrite existing assets: {destination} or {evidence_path}")
    shutil.copy2(source, destination)
    digest = sha256(destination)
    relative_image = destination.relative_to(ROOT).as_posix()
    relative_evidence = evidence_path.relative_to(ROOT).as_posix()
    evidence = {
        "provider": "gemini_apps",
        "source_method": "owner_downloaded_from_gemini_apps",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "track": {
            "territory": entry.get("territory"),
            "rank": entry.get("rank"),
            "artist": artist,
            "title": title,
            "chart_week": entry.get("chart_week"),
        },
        "image_path": relative_image,
        "sha256": digest,
        "dimensions": {"width": width, "height": height},
        "prompt": prompt,
        "visual_relevance": args.visual_relevance,
        "owner_source_attestation": True,
    }
    evidence_path.write_text(json.dumps(evidence, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    entry["background_file"] = relative_image
    entry["background_generation"] = {
        "status": "GENERATED_AND_VERIFIED",
        "provider": "gemini_image",
        "model": "Gemini Apps Nano Banana",
        "prompt_provider": "gemini_apps",
        "prompt_model": "Gemini Apps",
        "generated_at": evidence["created_at"],
        "prompt": prompt,
        "visual_relevance": args.visual_relevance,
        "response_evidence": relative_evidence,
        "sha256": digest,
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": "GEMINI_JPG_REGISTERED",
        "track": evidence["track"],
        "image": relative_image,
        "image_sha256": digest,
        "evidence": relative_evidence,
        "dimensions": evidence["dimensions"],
        "note": "Source is owner-attested as downloaded from Gemini Apps; no image API or alternate generator was called."
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
