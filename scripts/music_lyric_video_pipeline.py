"""Rights-gated KoalaTV lyric-video renderer using free FFmpeg tooling."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from modules.av_sync import inspect_av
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


def _permission_ok(permission, label, today, target_territory=None):
    if not isinstance(permission, dict):
        return False, f"{label}: written permission record missing"
    evidence = permission.get("evidence_file")
    try:
        evidence_path = safe_asset(evidence, {".pdf", ".txt", ".md", ".eml"})
    except ValueError as exc:
        return False, f"{label}: {exc}"
    territory = str(permission.get("territory", "")).strip().casefold()
    term_start = str(permission.get("term_start", "")).strip()
    term_end = str(permission.get("term_end", "")).strip()
    if not territory:
        return False, f"{label}: territory missing"
    worldwide = territory in {"worldwide", "global", "all territories"}
    if target_territory == "global" and not worldwide:
        return False, f"{label}: global chart requires worldwide rights"
    if target_territory == "philippines" and not (worldwide or territory in {"philippines", "ph"}):
        return False, f"{label}: Philippines chart requires Philippines or worldwide rights"
    if label and permission.get("source_url") and not str(permission["source_url"]).startswith("https://"):
        return False, f"{label}: source_url must be HTTPS"
    if not str(permission.get("license_url", "")).startswith("https://"):
        return False, f"{label}: license_url must be HTTPS"
    try:
        if date.fromisoformat(term_start) > today:
            return False, f"{label}: permission term has not started"
        if date.fromisoformat(term_end) < today:
            return False, f"{label}: permission term expired"
    except ValueError:
        return False, f"{label}: term_start and term_end must be YYYY-MM-DD"
    if permission.get("youtube_sync") is not True:
        return False, f"{label}: YouTube synchronization permission not confirmed"
    if permission.get("derivative_edits") is not True:
        return False, f"{label}: derivative/editing permission not confirmed"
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
    for key, label in (("master", "master recording"), ("composition", "composition/lyrics"),
                       ("artwork", "background artwork")):
        ok, reason = _permission_ok(rights.get(key) if isinstance(rights, dict) else None,
                                    label, today, entry.get("territory"))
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

    expected_hashes = entry.get("asset_sha256")
    if not isinstance(expected_hashes, dict):
        errors.append("asset_sha256 must contain audio, lyrics and background SHA-256 values")
    else:
        for key, field, extensions in (
            ("audio", "audio_file", AUDIO_EXTS),
            ("lyrics", "lyrics_file", {".lrc"}),
            ("background", "background_file", IMAGE_EXTS),
        ):
            expected = str(expected_hashes.get(key, "")).lower()
            if not re.fullmatch(r"[0-9a-f]{64}", expected):
                errors.append(f"asset_sha256.{key} must be a 64-character SHA-256 digest")
                continue
            try:
                actual = hashlib.sha256(safe_asset(entry.get(field), extensions).read_bytes()).hexdigest()
                if actual != expected:
                    errors.append(f"asset_sha256.{key} does not match the supplied asset")
            except ValueError:
                pass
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
    pattern = re.compile(r"\[(\d{1,2}):(\d{2})(?:\.(\d{1,2}))?\](.*)")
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
    if any(rows[i][0] >= rows[i + 1][0] for i in range(len(rows) - 1)):
        raise ValueError(f"Duplicate or non-increasing LRC timestamps in {path.name}.")
    return rows


def _ass_time(seconds: float) -> str:
    centiseconds = max(0, int(round(float(seconds) * 100)))
    hours, remainder = divmod(centiseconds, 360000)
    minutes, remainder = divmod(remainder, 6000)
    whole_seconds, fraction = divmod(remainder, 100)
    return f"{hours}:{minutes:02d}:{whole_seconds:02d}.{fraction:02d}"


def _ass_escape(value: str) -> str:
    value = str(value).replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}")
    return value.replace("\r", "").replace("\n", "\\N")


def _probe_duration(path: Path) -> float:
    if not shutil.which("ffprobe"):
        raise RuntimeError("ffprobe is required for music render validation.")
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        check=True, capture_output=True, text=True,
    )
    try:
        duration = float(result.stdout.strip())
    except ValueError as exc:
        raise RuntimeError(f"Could not read audio duration for {path.name}.") from exc
    if duration <= 1:
        raise RuntimeError(f"Audio duration is invalid or too short: {duration}.")
    return duration


def _build_ass(rows, duration: float, title: str, artist: str, width=1920, height=1080) -> str:
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Lyrics,DejaVu Sans,58,&H00FFFFFF,&H0000FFFF,&H00141414,&H99000000,1,0,0,0,100,100,0,0,1,4,2,2,100,100,145,1
Style: Title,DejaVu Sans,64,&H00FFFFFF,&H0000FFFF,&H00141414,&H99000000,1,0,0,0,100,100,0,0,1,4,2,8,120,120,90,1
Style: Watermark,DejaVu Sans,30,&H00FFFFFF,&H0000FFFF,&H00141414,&H99000000,1,0,0,0,100,100,0,0,1,2,1,1,55,55,45,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = [
        f"Dialogue: 0,0:00:00.00,{_ass_time(min(5.0, duration))},Title,,0,0,0,,{_ass_escape(title)}\\N{_ass_escape(artist)}",
        f"Dialogue: 1,0:00:00.00,{_ass_time(duration)},Watermark,,0,0,0,,© KoalaTV 2026",
    ]
    for index, (start, lyric) in enumerate(rows):
        end = rows[index + 1][0] if index + 1 < len(rows) else duration
        if start >= duration:
            continue
        end = min(duration, max(start + 0.25, end))
        events.append(
            f"Dialogue: 2,{_ass_time(start)},{_ass_time(end)},Lyrics,,0,0,0,,{_ass_escape(lyric)}"
        )
    return header + "\n".join(events) + "\n"


def _ffmpeg_filter_path(path: Path) -> str:
    value = str(path.resolve()).replace("\\", "/")
    return value.replace(":", "\\:").replace("'", "\\'")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def render_entry(entry, out_dir):
    errors = validate_entry(entry)
    if errors:
        raise ValueError("Rights/assets validation blocked render: " + "; ".join(errors))
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise RuntimeError("Both ffmpeg and ffprobe must be installed.")
    audio = safe_asset(entry["audio_file"], AUDIO_EXTS)
    lyrics = safe_asset(entry["lyrics_file"], {".lrc"})
    background = safe_asset(entry["background_file"], IMAGE_EXTS)
    rows = parse_lrc(lyrics)
    duration = _probe_duration(audio)
    if rows[0][0] < 0 or rows[-1][0] >= duration:
        raise ValueError("LRC timestamps must fall within the audio duration.")
    slug = re.sub(r"[^a-z0-9]+", "-", f"{entry['artist']}-{entry['title']}".casefold()).strip("-")[:90] or "track"
    folder = Path(out_dir) / slug
    folder.mkdir(parents=True, exist_ok=True)
    video = folder / "lyric_video_1080p.mp4"
    thumbnail = folder / "thumbnail_1280x720.jpg"
    ass_path = folder / "lyrics.ass"
    ass_path.write_text(_build_ass(rows, duration, entry["title"], entry["artist"]), encoding="utf-8")
    video_filter = (
        "scale=1920:1080:force_original_aspect_ratio=increase,"
        "crop=1920:1080,setsar=1,subtitles='" + _ffmpeg_filter_path(ass_path) + "'"
    )
    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-loop", "1", "-framerate", "30", "-i", str(background), "-i", str(audio),
        "-map", "0:v:0", "-map", "1:a:0", "-vf", video_filter,
        "-t", f"{duration:.3f}", "-c:v", "libx264", "-preset", "medium",
        "-crf", "20", "-pix_fmt", "yuv420p", "-r", "30",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart", "-shortest", str(video),
    ], check=True, capture_output=True, text=True)
    thumb_ass = folder / "thumbnail.ass"
    thumb_ass.write_text(_build_ass([], 10.0, entry["title"], entry["artist"], 1280, 720), encoding="utf-8")
    thumb_filter = (
        "scale=1280:720:force_original_aspect_ratio=increase,"
        "crop=1280:720,setsar=1,subtitles='" + _ffmpeg_filter_path(thumb_ass) + "'"
    )
    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(background), "-vf", thumb_filter, "-frames:v", "1",
        "-q:v", "2", str(thumbnail),
    ], check=True, capture_output=True, text=True)
    probe = subprocess.run([
        "ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height",
        "-show_entries", "format=duration", "-of", "json", str(video),
    ], check=True, capture_output=True, text=True)
    media = json.loads(probe.stdout)
    video_stream = next((stream for stream in media.get("streams", []) if stream.get("codec_type") == "video"), {})
    audio_stream = next((stream for stream in media.get("streams", []) if stream.get("codec_type") == "audio"), {})
    rendered_duration = float(media.get("format", {}).get("duration", 0))
    if (video_stream.get("width"), video_stream.get("height")) != (1920, 1080):
        raise RuntimeError("Rendered lyric video is not 1920x1080.")
    if not audio_stream or abs(rendered_duration - duration) > 0.35:
        raise RuntimeError("Rendered audio/video duration validation failed.")
    av_sync_report = inspect_av(video, tolerance=0.35)
    if not video.is_file() or video.stat().st_size < 100_000 or not thumbnail.is_file() or thumbnail.stat().st_size < 10_000:
        raise RuntimeError("Rendered video or thumbnail is missing/too small.")
    return {
        "status": "RENDERED_AWAITING_INDEPENDENT_REVIEW",
        "artist": entry["artist"], "title": entry["title"],
        "territory": entry["territory"], "rank": entry["rank"],
        "video": str(video.relative_to(ROOT)), "thumbnail": str(thumbnail.relative_to(ROOT)),
        "duration_seconds": round(rendered_duration, 3), "resolution": "1920x1080",
        "lyric_lines": len(rows), "video_sha256": _sha256(video),
        "thumbnail_sha256": _sha256(thumbnail), "rights_validated": True,
        "av_sync": av_sync_report, "independent_reviews": "not_run", "uploaded": False,
    }


def run(render=False):
    BASE.mkdir(parents=True, exist_ok=True)
    if not MANIFEST.exists():
        template = {"week_key": date.today().strftime("%G-W%V"), "entries": []}
        MANIFEST.write_text(json.dumps(template, indent=2) + "\n", encoding="utf-8")
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("entries"), list):
        raise ValueError("Weekly manifest must be an object with an entries list.")
    week_key = str(data.get("week_key", "")).strip()
    if not re.fullmatch(r"\d{4}-W\d{2}", week_key):
        raise ValueError("Manifest week_key must use YYYY-Www format.")
    results = []
    for index, entry in enumerate(data["entries"], 1):
        errors = validate_entry(entry)
        if errors:
            results.append({"index": index, "status": "BLOCKED_RIGHTS_OR_ASSETS", "errors": errors,
                            "artist": entry.get("artist", "") if isinstance(entry, dict) else "",
                            "title": entry.get("title", "") if isinstance(entry, dict) else ""})
        elif render:
            try:
                results.append({"index": index, **render_entry(entry, OUTPUT / week_key)})
            except Exception as exc:
                results.append({"index": index, "status": "RENDER_FAILED", "error": f"{type(exc).__name__}: {exc}"})
        else:
            results.append({"index": index, "status": "VALIDATED_NOT_RENDERED",
                            "artist": entry["artist"], "title": entry["title"]})
    rendered = [item for item in results if item.get("status") == "RENDERED_AWAITING_INDEPENDENT_REVIEW"]
    blocked = [item for item in results if item.get("status") != "RENDERED_AWAITING_INDEPENDENT_REVIEW"]
    summary = [
        "# Weekly lyric-video production run", "",
        f"**Week:** {week_key}",
        "**Target:** 20 chart lyric videos (10 Philippines + 10 global)",
        f"**Manifest entries:** {len(data['entries'])}",
        f"**Rendered and integrity-checked:** {len(rendered)}",
        f"**Blocked/failed/not rendered:** {len(blocked)}",
        "**Publishing:** Not performed; independent reviews and hash-bound Publisher approval remain required.", "",
    ]
    for item in results:
        summary.append(f"## {item.get('artist', 'Unknown')} — {item.get('title', 'Unknown')}")
        summary.append(f"**Status:** {item['status']}")
        for error in item.get("errors", []):
            summary.append(f"- BLOCKED: {error}")
        if item.get("error"):
            summary.append(f"- ERROR: {item['error']}")
        summary.append("")
    status_path = BASE / "LATEST_RUN.md"
    status_path.write_text("\n".join(summary) + "\n", encoding="utf-8")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    handoff = {"week_key": week_key, "target": 20, "rendered": len(rendered),
               "publisher_review_required": True, "publishing_performed": False, "videos": rendered}
    (OUTPUT / week_key).mkdir(parents=True, exist_ok=True)
    (OUTPUT / week_key / "publisher_handoff.json").write_text(
        json.dumps(handoff, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print("\n".join(summary))
    return 0 if not any(item.get("status") == "RENDER_FAILED" for item in results) else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--render", action="store_true", help="Render rights-cleared lyric videos with FFmpeg.")
    args = parser.parse_args()
    raise SystemExit(run(render=args.render))

