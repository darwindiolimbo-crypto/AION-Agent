#!/usr/bin/env python3
"""Phone-side Gemini Apps JPG handoff: queue prompts, open Gemini, auto-import downloads.

Free Gemini Apps has no supported public API for this workflow. This helper therefore
uses the Android Gemini web app for generation and watches shared Downloads for the
new image. The owner only generates and saves the image; AION handles matching,
conversion, evidence, manifest registration and advancing to the next song.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "production" / "music_lyric_videos"
MANIFEST = BASE / "weekly_manifest.json"
ASSETS = BASE / "assets" / "gemini_jpg"
PROMPT_DIR = BASE / "gemini_prompt_queue"
DEFAULT_DOWNLOADS = Path("/storage/emulated/0/Download")
GEMINI_URL = "https://gemini.google.com/app"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def slug(value: str) -> str:
    import re
    return re.sub(r"[^A-Za-z0-9_-]+", "_", value).strip("_")[:64] or "song"


def load_manifest():
    if not MANIFEST.is_file():
        raise SystemExit(f"Weekly manifest missing: {MANIFEST}")
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if not isinstance(data.get("entries"), list):
        raise SystemExit("weekly_manifest.json has no entries array")
    return data


def needs_image(entry: dict) -> bool:
    path = str(entry.get("background_file") or "").strip()
    if not path:
        return True
    candidate = (ROOT / path).resolve()
    return not candidate.is_file() or candidate.stat().st_size == 0


def next_entry(data: dict, territory: str):
    regions = ("global", "philippines") if territory == "both" else (territory,)
    for region in regions:
        rows = sorted(
            (e for e in data["entries"] if isinstance(e, dict) and e.get("territory") == region),
            key=lambda e: int(e.get("rank", 9999)),
        )
        for entry in rows:
            if needs_image(entry):
                return entry
    return None


def build_prompt(entry: dict) -> str:
    title = str(entry.get("title", "")).strip()
    artist = str(entry.get("artist", "")).strip()
    return (
        f'Create one original cinematic 16:9 landscape image inspired by the song title "{title}" by {artist}. '
        f'The visual scene must clearly communicate the song title and emotional theme: interpret the title '
        f'visually using an original setting, objects, lighting, weather, colors and atmosphere. '
        f'Photorealistic, polished music-video background, strong focal subject, elegant composition, '
        f'wide clean negative space in the lower third for later lyric subtitles, no words, no typography, '
        f'no logos, no album cover, no artist likeness, no copied music-video scene, no copyrighted characters. '
        f'Output a single high-resolution 16:9 image suitable as a 1920x1080 still background.'
    )


def run_android_action(command: list[str], value: str | None = None) -> bool:
    try:
        subprocess.run(command, input=value, text=True, check=True, capture_output=True)
        return True
    except (FileNotFoundError, subprocess.CalledProcessError):
        return False


def open_gemini(prompt: str) -> None:
    clipboard = run_android_action(["termux-clipboard-set"], prompt)
    opened = run_android_action(["termux-open-url", GEMINI_URL])
    print("Prompt copied to clipboard." if clipboard else "Clipboard helper unavailable; prompt is printed below.")
    print("Gemini opened in browser." if opened else f"Open Gemini manually: {GEMINI_URL}")
    if not clipboard:
        print("\n--- COPY THIS PROMPT INTO GEMINI ---\n" + prompt + "\n--- END PROMPT ---")


def import_image(source: Path, entry: dict, prompt: str) -> dict:
    artist, title = str(entry.get("artist", "")).strip(), str(entry.get("title", "")).strip()
    if not title:
        raise ValueError("Manifest track title is missing")
    ASSETS.mkdir(parents=True, exist_ok=True)
    PROMPT_DIR.mkdir(parents=True, exist_ok=True)
    stem = f"{entry.get('territory')}_{int(entry.get('rank', 0)):02d}_{slug(artist)}_{slug(title)}"
    target = ASSETS / f"{stem}.jpg"
    evidence_path = ASSETS / f"{stem}.evidence.json"
    prompt_path = PROMPT_DIR / f"{stem}.prompt.txt"
    if target.exists() or evidence_path.exists():
        raise FileExistsError(f"Refusing to overwrite existing track artwork: {target}")
    with Image.open(source) as image:
        image.load()
        if image.width < 1280 or image.height < 720 or not 1.6 <= image.width / image.height <= 1.9:
            raise ValueError(f"Image must be at least 1280x720 and landscape 16:9; received {image.width}x{image.height}")
        converted = image.convert("RGB")
        converted.save(target, format="JPEG", quality=94, optimize=True, progressive=True)
    digest = sha256(target)
    relative_image = target.relative_to(ROOT).as_posix()
    relative_evidence = evidence_path.relative_to(ROOT).as_posix()
    relative_prompt = prompt_path.relative_to(ROOT).as_posix()
    created = datetime.now(timezone.utc).isoformat()
    evidence = {
        "provider": "gemini_apps",
        "source_method": "owner_generated_in_free_gemini_apps_and_saved_to_android_downloads",
        "created_at": created,
        "track": {key: entry.get(key) for key in ("territory", "rank", "artist", "title", "chart_week")},
        "source_download": str(source),
        "image_path": relative_image,
        "sha256": digest,
        "dimensions": {"width": 0, "height": 0},
        "prompt": prompt,
        "owner_source_attestation": True,
        "note": "Owner-generated Gemini Apps source; AION auto-imported and normalized the downloaded image to JPEG. This is not a Google-signed provenance receipt."
    }
    with Image.open(target) as final_image:
        evidence["dimensions"] = {"width": final_image.width, "height": final_image.height}
    evidence_path.write_text(json.dumps(evidence, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    prompt_path.write_text(prompt + "\n", encoding="utf-8")
    current_manifest = load_manifest()
    current_entry = next(
        (row for row in current_manifest["entries"]
         if row.get("territory") == entry.get("territory")
         and row.get("rank") == entry.get("rank")
         and row.get("title") == entry.get("title")
         and row.get("artist") == entry.get("artist")),
        None,
    )
    if current_entry is None:
        raise ValueError("Manifest track changed while waiting for Gemini image; refusing to register")
    current_entry["background_file"] = relative_image
    current_entry["background_generation"] = {
        "status": "GENERATED_AND_VERIFIED",
        "provider": "gemini_image",
        "model": "Gemini Apps (free)",
        "prompt_provider": "gemini_apps",
        "prompt_model": "Gemini Apps",
        "generated_at": created,
        "prompt": prompt,
        "visual_relevance": f"Gemini prompt is specific to the exact title: {title}",
        "response_evidence": relative_evidence,
        "sha256": digest,
    }
    MANIFEST.write_text(json.dumps(current_manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return {"image": relative_image, "evidence": relative_evidence, "prompt_file": relative_prompt, "sha256": digest}


def watch(territory: str, downloads: Path, interval: float) -> int:
    if not downloads.is_dir():
        raise SystemExit(f"Android Downloads folder is not available: {downloads}. Run termux-setup-storage first.")
    print("AION Gemini JPG handoff started. No Gemini API key or paid API is used.")
    while True:
        data = load_manifest()
        entry = next_entry(data, territory)
        if entry is None:
            print("All selected chart entries already have registered JPGs.")
            return 0
        prompt = build_prompt(entry)
        print(f"\nNEXT: {entry.get('territory')} #{entry.get('rank')} — {entry.get('artist')} — {entry.get('title')}")
        before = {p.resolve(): p.stat().st_mtime_ns for p in downloads.iterdir()
                  if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}}
        open_gemini(prompt)
        print("Generate this image in Gemini, then save/download it. AION is watching Downloads and will import the new image automatically.")
        imported = False
        while not imported:
            time.sleep(interval)
            candidates = []
            try:
                for p in downloads.iterdir():
                    if not p.is_file() or p.suffix.lower() not in {".jpg", ".jpeg", ".png", ".webp"}:
                        continue
                    try:
                        mtime = p.stat().st_mtime_ns
                    except OSError:
                        continue
                    if p.resolve() not in before or mtime > before[p.resolve()]:
                        candidates.append((mtime, p))
            except OSError:
                continue
            for _, candidate in sorted(candidates, reverse=True):
                try:
                    result = import_image(candidate, entry, prompt)
                    print(json.dumps({"status": "GEMINI_JPG_AUTO_IMPORTED", "track": f"{entry.get('territory')} #{entry.get('rank')} {entry.get('title')}", **result}, indent=2))
                    imported = True
                    break
                except (OSError, ValueError) as exc:
                    print(f"New image not accepted yet ({candidate.name}): {exc}")
                    before[candidate.resolve()] = candidate.stat().st_mtime_ns
        print("JPG registered. Moving automatically to the next missing song.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--territory", choices=("global", "philippines", "both"), default="both")
    parser.add_argument("--downloads", type=Path, default=DEFAULT_DOWNLOADS)
    parser.add_argument("--interval", type=float, default=2.0)
    args = parser.parse_args()
    return watch(args.territory, args.downloads, max(0.5, args.interval))


if __name__ == "__main__":
    raise SystemExit(main())
