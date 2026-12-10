#!/data/data/com.termux/files/usr/bin/bash
# KoalaTV Android production runner: Gemini-aligned lyrics, Gemini Apps artwork, local FFmpeg.
# Gemini lyrics can be generated with the GitHub Actions secret; full-track rendering stays on Termux.

set -Eeuo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

TERRITORY="${1:-global}"
DOWNLOADS="/storage/emulated/0/Download"

case "$TERRITORY" in
  global|philippines) ;;
  *) echo "Usage: bash scripts/koalatv_termux_production.sh [global|philippines]"; exit 2 ;;
esac

if ! command -v pkg >/dev/null 2>&1; then
  echo "ERROR: Run this script inside Android Termux, not GitHub Actions or a desktop shell."
  exit 2
fi

if command -v termux-wake-lock >/dev/null 2>&1; then
  termux-wake-lock || true
  trap 'termux-wake-unlock >/dev/null 2>&1 || true' EXIT
fi

echo "=== AION / KOALATV ANDROID PRODUCTION ==="
echo "Repository: $ROOT"
echo "Territory: $TERRITORY"
echo "Renderer: local Termux FFmpeg (not GitHub Actions)"

echo "=== INSTALL LOCAL RUNTIME ==="
pkg update -y
pkg install -y python ffmpeg python-pillow git termux-tools termux-api
python3 --version
ffmpeg -version | head -n 1
ffprobe -version | head -n 1
python3 -c 'import PIL; print("Pillow:", PIL.__version__)'

if [ ! -d "$DOWNLOADS" ]; then
  echo "Requesting Android shared-storage permission..."
  termux-setup-storage
fi
if [ ! -d "$DOWNLOADS" ]; then
  echo "ERROR: Android Downloads is not mounted. Grant Termux storage permission, then rerun."
  exit 2
fi

echo "=== VERIFY TEN SOURCE MP3S ON THIS PHONE ==="
bash scripts/koalatv_termux_ffprobe_preflight.sh "$TERRITORY"

echo "=== CHECK GEMINI LYRICS ==="
GEMINI_AVAILABLE="$(python3 - <<'PY'
import os
from modules.brain.router import load_local_env
load_local_env()
print("yes" if (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")) else "no")
PY
)"

if [ "$GEMINI_AVAILABLE" = "yes" ]; then
  echo "Gemini credential available locally; generating any missing lyric packages."
  while true; do
    RESULT="$(python3 scripts/aion_gemini_audio_transcribe.py --territory "$TERRITORY" --next 2>&1)" || {
      printf '%s\n' "$RESULT"
      case "$RESULT" in
        *HTTP*429*|*RESOURCE_EXHAUSTED*|*quota*|*rate*limit*)
          echo "GEMINI_LYRICS_PAUSED: Gemini quota/rate limit was reached; retry after it resets."
          ;;
        *)
          echo "GEMINI_LYRICS_FAILED: see the exact error above; this was not classified as a quota failure."
          ;;
      esac
      exit 3
    }
    printf '%s\n' "$RESULT"
    case "$RESULT" in
      *ALL_TRACKS_HAVE_GEMINI_LYRIC_PACKAGES*) break ;;
    esac
  done
  echo "=== OWNER FULL-TRACK LYRIC REVIEW ==="
  python3 scripts/koalatv_owner_lyric_review.py --territory "$TERRITORY" --interactive
else
  echo "No local Gemini key. GitHub-generated packages require owner listening review."
  python3 scripts/koalatv_owner_lyric_review.py --territory "$TERRITORY" --interactive
  python3 - "$TERRITORY" <<'PY'
import json
import sys
from pathlib import Path

territory = sys.argv[1]
root = Path.cwd().resolve()
base = root / "production/music_lyric_videos"
manifest = json.loads((base / "weekly_manifest.json").read_text(encoding="utf-8"))
entries = [
    e for e in manifest.get("entries", [])
    if e.get("territory") == territory and int(e.get("rank", 0)) in range(1, 11)
]
by_rank = {int(e["rank"]): e for e in entries}
if len(entries) != 10 or set(by_rank) != set(range(1, 11)):
    raise SystemExit(f"GEMINI_LYRICS_NOT_READY: manifest does not contain {territory} ranks 1-10")

def checked_file(value):
    if not isinstance(value, str) or not value.strip():
        return None
    path = (root / value).resolve()
    if root not in path.parents or not path.is_file() or path.stat().st_size == 0:
        return None
    return path

missing = []
for rank in range(1, 11):
    entry = by_rank[rank]
    alignment = entry.get("lyric_alignment") or {}
    required = [
        entry.get("lyrics_file"),
        entry.get("aligned_lyrics_text_file"),
        entry.get("srt_file"),
        alignment.get("evidence_file"),
    ]
    files = [checked_file(value) for value in required]
    if alignment.get("status") != "VERIFIED" or alignment.get("method") != "gemini_audio_transcription_alignment" or any(path is None for path in files):
        missing.append(rank)
        continue
    try:
        evidence = json.loads(files[3].read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        missing.append(rank)
        continue
    if (evidence.get("status") != "VERIFIED"
        or evidence.get("audio_sha256") != entry.get("audio_sha256")
        or evidence.get("lyrics_sha256") != __import__("hashlib").sha256(files[0].read_bytes()).hexdigest()
        or evidence.get("srt_sha256") != __import__("hashlib").sha256(files[2].read_bytes()).hexdigest()):
        missing.append(rank)

if missing:
    raise SystemExit(
        "GEMINI_LYRICS_NOT_READY: missing or unverified lyric packages for ranks "
        + ",".join(map(str, missing))
        + f" ({territory}). Run the manual GitHub workflow 'KoalaTV Gemini Audio Transcription (Unverified)' for this territory; no phone credential is required."
    )
print(f"GEMINI_LYRICS_READY: 10/10 {territory} packages verified; no local key needed.")
PY
fi

echo "=== GEMINI APPS ARTWORK HANDOFF ==="
echo "AION opens Gemini and copies one track-specific prompt."
echo "For EACH track: tap Generate in Gemini, then Save/Download the image."
echo "AION automatically imports and verifies each new JPG before moving to the next track."
python3 scripts/aion_gemini_jpg_handoff.py --territory "$TERRITORY" --downloads "$DOWNLOADS"

echo "=== RENDER FULL-LENGTH VIDEOS LOCALLY WITH FFMPEG ==="
python3 scripts/koalatv_offline_top10.py --territory "$TERRITORY"

echo "=== PRODUCTION OUTPUT ==="
echo "MP4 folder: production/music_lyric_videos/rendered_offline_top10/"
echo "Latest render report: production/music_lyric_videos/LATEST_OFFLINE_TOP10_RUN.json"
echo "Rendering does not upload or authorize publication; review and owner release gates remain."
