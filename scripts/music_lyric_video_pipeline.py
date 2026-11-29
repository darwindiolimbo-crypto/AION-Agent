"""Rights-gated weekly lyric-video renderer.

Only renders tracks with written master + composition/synchronization permission
and user-supplied licensed audio, timed lyrics and artwork. Never downloads songs
or lyrics, fabricates permissions, or uploads to YouTube.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "production" / "music_lyric_videos"
MANIFEST = BASE / "weekly_manifest.json"
ASSETS = BASE / "assets"
OUTPUT = BASE / "rendered"
EXPECTED = {"philippines": 10, "global": 10}
AUDIO_EXTS = {".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg"}
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}


def safe_asset(value: str, extensions: set[str]) -> Path:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Missing asset path.")
    path = (ROOT / value).resolve()
    if ASSETS.resolve() not in path.parents:
        raise ValueError("Asset paths must remain inside production/music_lyric_videos/assets.")
    if path.suffix.lower() not in extensions or not path.is_file() or path.stat().st_size == 0:
        raise ValueError(f"Missing, empty or unsupported asset: {value}")
    return path


def _permission_ok(permission, label, today):
    if not isinstance(permission, dict):
        return False, f"{label}: written permission record missing"
    evidence = permission.get("evidence_file")
    try:
        evidence_path = safe_asset(evidence, {".pdf", ".txt", ".md", ".eml"})
    except ValueError as exc:
        return False, f"{label}: {exc}"
    territory = str(permission.get("territory", "")).strip()
    term_end = str(permission.get("term_end", "")).strip()
    if not territory:
        return False, f"{label}: territory missing"
    try:
        if date.fromisoformat(term_end) < today:
            return False, f"{label}: permission term expired"
    except ValueError:
        return False, f"{label}: term_end must be YYYY-MM-DD"
    if permission.get("youtube_sync") is not True:
        return False, f"{label}: YouTube synchronization permission not confirmed"
    if permission.get("monetization") is not True:
        return False, f"{label}: monetization permission not confirmed"
    if not evidence_path.read_bytes().strip():
        return False, f"{label}: permission evidence file is empty"
    return True, ""


def validate_entry(entry, today=None):
    today = today or date.today()
    errors = []
    if not isinstance(entry, dict):
        return ["entry must be an object"]
    for field in ("artist", "title", "chart_week", "source_url"):
        if not str(entry.get(field, "")).strip():
            errors.append(f"{field} missing")
    if entry.get("territory") not in EXPECTED:
        errors.append("territory must be philippines or global")
    if not isinstance(entry.get("rank"), int) or not 1 <= entry["rank"] <= 10:
        errors.append("rank must be an integer from 1 to 10")
    try:
        if date.fromisoformat(str(entry.get("chart_week", ""))) > today:
            errors.append("chart_week cannot be in the future")
    except ValueError:
        errors.append("chart_week must be YYYY-MM-DD")
    url = urlparse(str(entry.get("source_url", "")))
    if url.scheme != "https" or not url.netloc:
        errors.append("source_url must be a verifiable HTTPS URL")

    rights = entry.get("rights", {})
    for key, label in (("master", "master recording"), ("composition", "composition/lyrics")):
        ok, reason = _permission_ok(rights.get(key) if isinstance(rights, dict) else None,
                                    label, today)
        if not ok:
            errors.append(reason)
    try:
        safe_asset(entry.get("audio_file"), AUDIO_EXTS)
    except ValueError as exc:
        errors.append(f"audio: {exc}")
    try:
        safe_asset(entry.get("lyrics_file"), {".lrc"})
    except ValueError as exc:
        errors.append(f"timed lyrics: {exc}")
    try:
        safe_asset(entry.get("background_file"), IMAGE_EXTS)
    except ValueError as exc:
        errors.append(f"background: {exc}")
    return errors


def validate_manifest(data, today=None):
    if not isinstance(data, dict):
        raise ValueError("Weekly manifest must be a JSON object.")
    entries = data.get("entries")
    if not isinstance(entries, list):
        raise ValueError("Manifest entries must be a list.")
    counts = {territory: 0 for territory in EXPECTED}
    ranks = {territory: set() for territory in EXPECTED}
    recordings = set()
    results = []
    for index, entry in enumerate(entries, 1):
        errors = validate_entry(entry, today=today)
        territory = entry.get("territory") if isinstance(entry, dict) else None
        if territory in EXPECTED:
            counts[territory] += 1
            rank = entry.get("rank")
            if rank in ranks[territory]:
                errors.append(f"duplicate {territory} chart rank {rank}")
            ranks[territory].add(rank)
        identity = (str(entry.get("artist", "")).strip().casefold(),
                    str(entry.get("title", "")).strip().casefold()) if isinstance(entry, dict) else None
        if identity and all(identity):
            if identity in recordings:
                errors.append("duplicate recording across weekly lists")
            recordings.add(identity)
        results.append({"index": index, "entry": entry, "errors": errors})
    for territory, count in EXPECTED.items():
        if counts[territory] != count:
            results.append({"index": 0, "entry": {"territory": territory},
                            "errors": [f"expected exactly 10 {territory} tracks; found {counts[territory]}"]})
        if ranks[territory] != set(range(1, 11)):
            results.append({"index": 0, "entry": {"territory": territory},
                            "errors": [f"{territory} ranks must cover 1 through 10"]})
    return results


def parse_lrc(path):
    rows = []
    pattern = re.compile(r"\\[(\\d{1,2}):(\\d{2})(?:\\.(\\d{1,2}))?\\](.*)")
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        match = pattern.match(line.strip())
        if not match:
            continue
        minutes, seconds, fraction, lyric = match.groups()
        hundredths = int((fraction or "0").ljust(2, "0")[:2])
        timestamp = int(minutes) * 60 + int(seconds) + hundredths / 100
        lyric = lyric.strip()
        if lyric:
            rows.append((timestamp, lyric))
    rows.sort(key=lambda item: item[0])
    if not rows:
        raise ValueError(f"No timestamped lyric lines found in {path.name}.")
    return rows


def _ass_time(seconds):
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    whole = int(seconds % 60)
    centis = int(round((seconds - int(seconds)) * 100))
    if centis == 100:
        whole += 1
        centis = 0
    return f"{hours}:{minutes:02d}:{whole:02d}.{centis:02d}"


def _ass_escape(text):
    return str(text).replace("\\", r"\\").replace("{", r"\\{").replace("}", r"\\}")


def make_ass(rows, duration, destination):
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Lyrics,DejaVu Sans,62,&H00FFFFFF,&H0000FFFF,&H00101010,&H80000000,1,0,0,0,100,100,0,0,1,4,2,2,90,90,300,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    for index, (start, lyric) in enumerate(rows):
        end = rows[index + 1][0] if index + 1 < len(rows) else duration
        end = min(max(end, start + 1.2), duration)
        if end <= start:
            continue
        events.append(f"Dialogue: 0,{_ass_time(start)},{_ass_time(end)},Lyrics,,0,0,0,,{_ass_escape(lyric)}")
    destination.write_text(header + "\n".join(events) + "\n", encoding="utf-8")
    return len(events)


def _duration(audio):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(audio)],
        check=True, capture_output=True, text=True,
    )
    duration = float(result.stdout.strip())
    if duration <= 0:
        raise ValueError("Audio duration is invalid.")
    return duration


def _font(size):
    for candidate in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                      "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf"):
        if Path(candidate).is_file():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()


def make_thumbnail(background, title, artist, destination):
    image = Image.open(background).convert("RGB").resize((1280, 720))
    overlay = Image.new("RGBA", image.size, (0, 0, 0, 110))
    image = Image.alpha_composite(image.convert("RGBA"), overlay)
    draw = ImageDraw.Draw(image)
    draw.text((64, 500), title[:70], font=_font(54), fill="white",
              stroke_width=3, stroke_fill="#171717")
    draw.text((66, 585), artist[:70], font=_font(32), fill="white",
              stroke_width=2, stroke_fill="#171717")
    draw.text((66, 665), "LYRIC VIDEO • © KoalaTV 2026", font=_font(22), fill="white")
    image.convert("RGB").save(destination, quality=92)


def render_entry(entry, out_dir):
    audio = safe_asset(entry["audio_file"], AUDIO_EXTS)
    lyrics = safe_asset(entry["lyrics_file"], {".lrc"})
    background = safe_asset(entry["background_file"], IMAGE_EXTS)
    duration = _duration(audio)
    rows = parse_lrc(lyrics)
    if rows[0][0] > 5:
        raise ValueError("First lyric timestamp starts more than five seconds into the audio.")
    if rows[-1][0] >= duration:
        raise ValueError("Lyric timestamp exceeds the audio duration.")
    slug = re.sub(r"[^a-z0-9]+", "-", f"{entry['artist']}-{entry['title']}".lower()).strip("-")[:70]
    out_dir.mkdir(parents=True, exist_ok=True)
    ass = out_dir / f"{slug}.ass"
    video = out_dir / f"{slug}.mp4"
    thumb = out_dir / f"{slug}.jpg"
    metadata = out_dir / f"{slug}.json"
    make_ass(rows, duration, ass)
    filter_value = f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,subtitles={ass.as_posix()}"
    subprocess.run([
        "ffmpeg", "-y", "-loop", "1", "-framerate", "30", "-i", str(background),
        "-i", str(audio), "-vf", filter_value, "-c:v", "libx264", "-preset", "veryfast",
        "-tune", "stillimage", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
        "-shortest", "-movflags", "+faststart", str(video),
    ], check=True, capture_output=True, text=True)
    probe = subprocess.run([
        "ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height",
        "-of", "json", str(video),
    ], check=True, capture_output=True, text=True)
    streams = json.loads(probe.stdout).get("streams", [])
    if not any(x.get("codec_type") == "video" and x.get("width") == 1080 and x.get("height") == 1920 for x in streams):
        raise ValueError("Rendered file failed portrait video validation.")
    if not any(x.get("codec_type") == "audio" for x in streams):
        raise ValueError("Rendered file has no audio stream.")
    make_thumbnail(background, entry["title"], entry["artist"], thumb)
    record = {
        "title": f"{entry['title']} (Official Lyric Video)",
        "artist": entry["artist"],
        "territory": entry["territory"],
        "chart_week": entry["chart_week"],
        "source_url": entry["source_url"],
        "video_file": str(video.relative_to(ROOT)),
        "thumbnail_file": str(thumb.relative_to(ROOT)),
        "duration_seconds": round(duration, 2),
        "lyric_lines": len(rows),
        "rights_review": "written master + composition synchronization evidence checked",
        "publisher_status": "handoff_ready_pending_independent_publisher_review",
        "copyright": "© KoalaTV 2026",
    }
    metadata.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return record


def run(render=False):
    BASE.mkdir(parents=True, exist_ok=True)
    if not MANIFEST.exists():
        template = {"week_key": date.today().strftime("%G-W%V"), "entries": []}
        MANIFEST.write_text(json.dumps(template, indent=2) + "\n", encoding="utf-8")
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    results = validate_manifest(data)
    blocked = [item for item in results if item["errors"]]
    summary = [
        "# Weekly lyric-video production run",
        "",
        f"**Week:** {data.get('week_key', 'missing')}",
        f"**Target:** 20 videos (10 Philippines + 10 global)",
        f"**Manifest entries:** {len(data.get('entries', []))}",
        f"**Blocked validation records:** {len(blocked)}",
        "",
    ]
    for item in blocked:
        name = f"Entry {item['index']}" if item["index"] else str(item["entry"].get("territory", "Manifest"))
        summary.append(f"## {name}")
        summary.extend(f"- BLOCKED: {reason}" for reason in item["errors"])
    rendered = []
    if not blocked and render:
        for item in results:
            rendered.append(render_entry(item["entry"], OUTPUT / data["week_key"]))
    elif not blocked:
        summary.append("Manifest validation passed. Rendering was not requested.")
    if rendered:
        summary += ["", f"**Rendered videos:** {len(rendered)}", ""]
        handoff = {"week_key": data["week_key"], "target": 20, "videos": rendered}
        (OUTPUT / data["week_key"] / "publisher_handoff.json").write_text(
            json.dumps(handoff, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
    else:
        summary += ["", "**Rendered videos:** 0", "**Publishing:** Not performed."]
    status_path = BASE / "LATEST_RUN.md"
    status_path.write_text("\n".join(summary) + "\n", encoding="utf-8")
    print("\n".join(summary))
    return 1 if blocked else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--render", action="store_true", help="Render only after every manifest entry passes rights and asset validation.")
    args = parser.parse_args()
    raise SystemExit(run(render=args.render))
