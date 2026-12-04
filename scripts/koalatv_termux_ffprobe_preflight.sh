#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if ! command -v pkg >/dev/null 2>&1; then
  echo "ERROR: This script must run inside Termux on Android."
  exit 2
fi

if ! command -v ffprobe >/dev/null 2>&1 || ! command -v ffmpeg >/dev/null 2>&1; then
  echo "Installing Termux FFmpeg (includes ffprobe)..."
  pkg install -y ffmpeg
fi

command -v ffprobe >/dev/null
command -v ffmpeg >/dev/null
python3 --version
ffprobe -version | head -n 1
ffmpeg -version | head -n 1

echo "Inspecting committed repository MP3s on this Android device..."
python3 scripts/koalatv_mp3_source_adapters.py --intake-dir production/music_lyric_videos/audio

python3 - <<'PY'
import json
from pathlib import Path
root = Path.cwd()
manifest = json.loads((root / "production/music_lyric_videos/weekly_manifest.json").read_text())
report = json.loads((root / "production/music_lyric_videos/LATEST_MP3_SOURCE_DISCOVERY.json").read_text())
rows = [r for r in report.get("verified", []) if r.get("territory") == "global"]
if len(rows) != 10:
    raise SystemExit(f"DEVICE_FFPROBE_INCOMPLETE: expected 10 verified Global MP3s, found {len(rows)}")
by_rank = {int(r["rank"]): r for r in rows}
if set(by_rank) != set(range(1, 11)):
    raise SystemExit("DEVICE_FFPROBE_INCOMPLETE: Global ranks 1-10 are not all verified")
entries = [e for e in manifest.get("entries", []) if e.get("territory") == "global"]
for entry in entries:
    rank = int(entry["rank"])
    row = by_rank.get(rank)
    if not row or row.get("sha256") != entry.get("audio_sha256"):
        raise SystemExit(f"DEVICE_FFPROBE_HASH_MISMATCH: Global rank {rank}")
    if row.get("duration_seconds", 0) < 150 or not row.get("selected_file"):
        raise SystemExit(f"DEVICE_FFPROBE_INVALID_METADATA: Global rank {rank}")
print("DEVICE_FFPROBE_VERIFIED: 10/10 Global Top 10 MP3s")
print("Evidence: production/music_lyric_videos/LATEST_MP3_SOURCE_DISCOVERY.json")
PY
