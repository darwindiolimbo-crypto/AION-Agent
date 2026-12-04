#!/usr/bin/env python3
"""Generate one Gemini image and animate it into a review GIF with local FFmpeg.

Phone-only: run this script from the AION checkout in Android Termux.
The script never creates or modifies audio and never calls a non-Gemini image backend.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "production" / "music_lyric_videos" / "sample_gif"
MODEL = os.getenv("AION_GEMINI_IMAGE_MODEL", "gemini-3.1-flash-image")
API_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("AION_GEMINI_API_KEY")
PROMPT = """Create one original, cinematic 16:9 illustrated music-video background inspired only by the broad seasonal mood of Wham!'s 'Last Christmas': a quiet alpine winter lodge at blue hour, warm amber windows, gentle snow falling outside, a distant pine forest, subtle nostalgic atmosphere, elegant composition with clear negative space in the center for lyric text. Rich but natural colors, polished editorial music-video artwork, high detail. No text, no lettering, no lyrics, no logos, no album art, no celebrity or band likeness, no watermark. This is a background plate, not a poster."""
WIDTH, HEIGHT, FPS, SECONDS = 640, 360, 12, 6


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def run(command: list[str]) -> str:
    p = subprocess.run(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode:
        raise RuntimeError(f"Command failed ({p.returncode}): {' '.join(command)}\n{p.stderr[-3000:]}")
    return p.stdout.strip()


def main() -> int:
    if not API_KEY:
        raise RuntimeError("GEMINI_API_KEY is not set in this Termux session.")
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            raise RuntimeError(f"{tool} is missing. In Termux run: pkg install ffmpeg")
    OUT.mkdir(parents=True, exist_ok=True)
    image_path = OUT / "last_christmas_sample_gemini.png"
    gif_path = OUT / "last_christmas_sample.gif"
    prompt_path = OUT / "last_christmas_sample_prompt.txt"
    receipt_path = OUT / "last_christmas_sample_receipt.json"
    prompt_path.write_text(PROMPT + "\n", encoding="utf-8")

    endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
    payload = {
        "contents": [{"role": "user", "parts": [{"text": PROMPT}]}],
        "generationConfig": {
            "responseModalities": ["TEXT", "IMAGE"],
            "imageConfig": {"aspectRatio": "16:9", "imageSize": "1K"},
            "candidateCount": 1,
        },
    }
    request = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": API_KEY},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            body = json.loads(response.read().decode("utf-8"))
            http_status = response.status
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")[:2000]
        raise RuntimeError(f"Gemini image API HTTP {e.code}: {detail}") from e

    image_bytes = None
    text_parts = []
    for candidate in body.get("candidates", []):
        for part in candidate.get("content", {}).get("parts", []):
            if part.get("text"):
                text_parts.append(part["text"])
            inline = part.get("inlineData") or part.get("inline_data")
            if inline and inline.get("data"):
                mime = inline.get("mimeType") or inline.get("mime_type") or ""
                if not mime.startswith("image/"):
                    continue
                image_bytes = base64.b64decode(inline["data"], validate=True)
                break
        if image_bytes:
            break
    if not image_bytes:
        raise RuntimeError("Gemini returned no actual image bytes; no GIF was fabricated. Check model access, quota and response.")

    image_path.write_bytes(image_bytes)
    # A single Gemini still is animated by a restrained, continuous FFmpeg push-in.
    # Palette generation is done by FFmpeg; no Python/Pillow drawing or fake frames.
    vf = (
        f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase,"
        f"crop={WIDTH}:{HEIGHT},"
        f"zoompan=z='min(zoom+0.0018,1.08)':d={FPS * SECONDS}:"
        f"s={WIDTH}x{HEIGHT}:fps={FPS},"
        "split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer"
    )
    run([
        "ffmpeg", "-hide_banner", "-y", "-loglevel", "error",
        "-loop", "1", "-framerate", str(FPS), "-i", str(image_path),
        "-filter_complex", vf, "-t", str(SECONDS), "-an",
        "-loop", "0", str(gif_path),
    ])
    probe = json.loads(run([
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=codec_name,width,height,nb_frames",
        "-show_entries", "format=duration,size", "-of", "json", str(gif_path),
    ]))
    stream = probe.get("streams", [{}])[0]
    duration = float(probe.get("format", {}).get("duration", 0))
    frames = int(stream.get("nb_frames") or 0)
    if stream.get("codec_name") != "gif" or (stream.get("width"), stream.get("height")) != (WIDTH, HEIGHT):
        raise RuntimeError(f"GIF technical validation failed: {probe}")
    if duration < 5.5 or frames < 30:
        raise RuntimeError(f"GIF is not full-duration animated output: {probe}")

    receipt = {
        "status": "SAMPLE_GIF_READY_FOR_OWNER_INSPECTION",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "provider": "Google Gemini image generation",
        "model": MODEL,
        "http_status": http_status,
        "chart_reference": {"artist": "Wham!", "title": "Last Christmas", "purpose": "visual mood reference only"},
        "image_prompt_sha256": hashlib.sha256(PROMPT.encode("utf-8")).hexdigest(),
        "gemini_text_response": "\n".join(text_parts)[:1500],
        "image_path": str(image_path.relative_to(ROOT)),
        "image_sha256": sha256(image_path),
        "gif_path": str(gif_path.relative_to(ROOT)),
        "gif_sha256": sha256(gif_path),
        "ffmpeg": run(["ffmpeg", "-version"]).splitlines()[0],
        "ffprobe": probe,
        "animation_method": "FFmpeg zoompan + palettegen + paletteuse",
        "audio_created": False,
        "batch_authorized": False,
        "owner_review_required": True,
    }
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2))
    print(f"\nSAMPLE GIF: {gif_path}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"BLOCKED_GEMINI_SAMPLE_GIF: {exc}", file=sys.stderr)
        raise SystemExit(2)
