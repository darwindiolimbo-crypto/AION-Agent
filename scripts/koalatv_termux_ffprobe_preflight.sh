#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail

TERRITORY="${1:-global}"
case "$TERRITORY" in global|philippines) ;; *) echo "Usage: $0 [global|philippines]"; exit 2 ;; esac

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
python3 scripts/koalatv_mp3_source_adapters.py --intake-dir production/music_lyric_videos/audio --territory "$TERRITORY"

python3 - "$TERRITORY" <<'PY'
import hashlib
import json
import subprocess
import sys
from pathlib import Path

territory = sys.argv[1]
if territory not in {"global", "philippines"}:
    raise SystemExit("DEVICE_FFPROBE_INVALID_TERRITORY")

root = Path.cwd().resolve()
base = (root / "production/music_lyric_videos").resolve()
manifest = json.loads((base / "weekly_manifest.json").read_text(encoding="utf-8"))
entries = [
    e for e in manifest.get("entries", [])
    if e.get("territory") == territory and int(e.get("rank", 0)) in range(1, 11)
]
by_rank = {int(e["rank"]): e for e in entries}
if len(entries) != 10 or set(by_rank) != set(range(1, 11)):
    raise SystemExit(f"DEVICE_FFPROBE_INCOMPLETE: manifest must contain exactly {territory} ranks 1-10")

for rank in range(1, 11):
    entry = by_rank[rank]
    value = entry.get("audio_file")
    if not isinstance(value, str) or not value.strip():
        raise SystemExit(f"DEVICE_FFPROBE_MISSING_FILE: {territory} rank {rank}")
    path = (root / value).resolve()
    audio_root = (base / "audio").resolve()
    if audio_root not in path.parents or not path.is_file() or path.stat().st_size == 0:
        raise SystemExit(f"DEVICE_FFPROBE_MISSING_FILE: {territory} rank {rank}: {value}")
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "format=duration:stream=codec_type,codec_name", "-of", "json", str(path)],
        capture_output=True, text=True, check=True, timeout=30,
    )
    data = json.loads(probe.stdout)
    streams = [s for s in data.get("streams", []) if s.get("codec_type") == "audio"]
    duration = float(data.get("format", {}).get("duration") or 0)
    if len(streams) != 1 or streams[0].get("codec_name") != "mp3":
        raise SystemExit(f"DEVICE_FFPROBE_INVALID_CODEC: {territory} rank {rank}")
    if not 120 <= duration <= 600:
        raise SystemExit(f"DEVICE_FFPROBE_INVALID_DURATION: {territory} rank {rank}: {duration:.3f}s")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != entry.get("audio_sha256"):
        raise SystemExit(f"DEVICE_FFPROBE_HASH_MISMATCH: {territory} rank {rank}")

print(f"DEVICE_FFPROBE_VERIFIED: 10/10 {territory} Top 10 MP3s")
print("Evidence: manifest paths, device FFprobe metadata and SHA-256 verified directly")
PY
