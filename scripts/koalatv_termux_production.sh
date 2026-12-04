#!/data/data/com.termux/files/usr/bin/bash
# KoalaTV Android production runner: Gemini transcription + Gemini Apps artwork + local FFmpeg.
# Run from ~/AI-Agent on the Android phone. GitHub Actions cannot access Android storage/UI.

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

echo "=== VERIFY GEMINI CREDENTIAL WITHOUT PRINTING IT ==="
python3 - <<'PY'
import os
from modules.brain.router import load_local_env
load_local_env()
if not (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")):
    raise SystemExit("GEMINI_KEY_MISSING: configure GEMINI_API_KEY in AION's local provider.env")
print("GEMINI_LOCAL_CREDENTIAL: PRESENT")
PY

echo "=== VERIFY THE TEN COMMITTED GLOBAL MP3S ON THIS PHONE ==="
bash scripts/koalatv_termux_ffprobe_preflight.sh

echo "=== GENERATE MISSING AUDIO-ALIGNED LYRICS WITH GEMINI ==="
# --next selects the next ranked track without a verified Gemini audio package.
# If quota is reached, the run stops safely; rerunning resumes at the next missing track.
while true; do
  RESULT="$(python3 scripts/aion_gemini_audio_lyrics.py --territory "$TERRITORY" --next 2>&1)" || {
    printf '%s\\n' "$RESULT"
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
