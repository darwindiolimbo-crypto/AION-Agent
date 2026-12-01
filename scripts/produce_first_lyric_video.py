#!/usr/bin/env python3
"""Autonomously fetch, transcribe, render, and validate KoalaTV's first lyric-video test."""
from __future__ import annotations
import argparse, hashlib, json, re, shutil, subprocess, urllib.request, sys
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from modules.av_sync import inspect_av

AUDIO_URL = "https://upload.wikimedia.org/wikipedia/commons/a/a6/AuldLangSyne.ogg"
AUDIO_SHA1 = "1cf4acdffc1c85e3d3b0ef94be8922cec28c61e2"
FILE_PAGE = "https://commons.wikimedia.org/wiki/File:AuldLangSyne.ogg"
TIMED_TEXT_PAGE = "https://commons.wikimedia.org/wiki/TimedText:AuldLangSyne.ogg.en.srt"
LICENSE_URL = "https://creativecommons.org/publicdomain/zero/1.0/"
WIDTH, HEIGHT, FPS = 1920, 1080, 30

def run(command):
    return subprocess.run(command, check=True, text=True, capture_output=True).stdout.strip()

def download_audio(destination):
    request = urllib.request.Request(AUDIO_URL, headers={"User-Agent": "KoalaTV-AION-LyricVideo/1.0"})
    with urllib.request.urlopen(request, timeout=60) as response, destination.open("wb") as out:
        shutil.copyfileobj(response, out)
    digest = hashlib.sha1(destination.read_bytes()).hexdigest()
    if digest != AUDIO_SHA1:
        raise RuntimeError(f"Source audio checksum mismatch: expected {AUDIO_SHA1}, got {digest}")

def normalize_words(text):
    return re.findall(r"[a-z]+", text.casefold().replace("’", "'"))

def timestamp_srt(seconds):
    millis = max(0, int(round(seconds * 1000)))
    hours, remainder = divmod(millis, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    secs, millis = divmod(remainder, 1000)
    return f"{hours:02}:{minutes:02}:{secs:02},{millis:03}"

def timestamp_lrc(seconds):
    total = max(0, int(round(seconds * 100)))
    minutes, remainder = divmod(total, 6000)
    secs, hundredths = divmod(remainder, 100)
    return f"[{minutes:02}:{secs:02}.{hundredths:02}]"

def prepare_captions(audio_path, output_dir):
    # Wikimedia Commons provides the canonical public-domain lyrics in its
    # TimedText page. Its cue timeline ends at 59s while this recording is
    # 42.7s, so normalize every cue proportionally to the verified audio
    # duration. The report explicitly marks this timing as approximate.
    source_cues = [
        (0.0, 6.0, "Should old acquaintance be forgot,"),
        (6.0, 11.0, "and never brought to mind?"),
        (11.0, 16.0, "Should old acquaintance be forgot,"),
        (16.0, 20.0, "and auld lang syne?"),
        (28.5, 34.5, "For auld lang syne,"),
        (34.5, 36.0, "my dear,"),
        (36.0, 43.0, "for auld lang syne,"),
        (43.0, 51.0, "we'll take a cup of kindness yet,"),
        (51.0, 59.0, "for auld lang syne."),
    ]
    duration = float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(audio_path)]))
    scale = duration / 59.0
    srt_path, lrc_path = output_dir / "lyrics.srt", output_dir / "lyrics.lrc"
    srt_lines, lrc_lines, captions = [], [], []
    for index, (source_start, source_end, lyric) in enumerate(source_cues, 1):
        start = max(0.0, source_start * scale)
        end = min(duration, source_end * scale)
        if end <= start:
            continue
        captions.append({"start": start, "end": end, "text": lyric})
        srt_lines.extend([str(index), f"{timestamp_srt(start)} --> {timestamp_srt(end)}", lyric, ""])
        lrc_lines.append(f"{timestamp_lrc(start)}{lyric}")
    if len(captions) != len(source_cues):
        raise RuntimeError("One or more canonical lyric cues could not be mapped to the audio duration.")
    srt_path.write_text("\n".join(srt_lines), encoding="utf-8")
    lrc_path.write_text("\n".join(lrc_lines) + "\n", encoding="utf-8")
    return srt_path, lrc_path, {
        "method": "Wikimedia Commons timed-text source; no ASR model or paid service required",
        "lyric_text_source": TIMED_TEXT_PAGE,
        "timing_method": "Source cue boundaries proportionally normalized from the 59-second timed-text timeline to the verified audio duration; approximate timing, requires listening review",
        "timing_confidence": "APPROXIMATE_REQUIRES_LISTENING_REVIEW",
        "timing_scale_factor": round(scale, 6),
        "caption_lines": len(captions),
        "audio_duration_seconds": round(duration, 3),
    }, captions

def font(size, bold=False):
    path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    return ImageFont.truetype(path, size=size)

def create_artwork(output_dir):
    """Create original 16:9 landscape artwork and a 1280x720 thumbnail."""
    background = Image.new("RGB", (WIDTH, HEIGHT))
    pixels = background.load()
    top, bottom = (12, 20, 46), (65, 34, 78)
    for y in range(HEIGHT):
        ratio = y / max(1, HEIGHT - 1)
        color = tuple(int(top[i] * (1 - ratio) + bottom[i] * ratio) for i in range(3))
        for x in range(WIDTH):
            glow = max(0.0, 1.0 - (((x - WIDTH * .52) / 1250) ** 2 + ((y - HEIGHT * .42) / 780) ** 2))
            pixels[x, y] = tuple(min(255, int(c + glow * (18, 15, 30)[i])) for i, c in enumerate(color))
    draw = ImageDraw.Draw(background, "RGBA")
    draw.ellipse((620, 35, 1300, 715), outline=(235, 201, 143, 90), width=3)
    draw.ellipse((690, 105, 1230, 645), outline=(235, 201, 143, 45), width=2)
    draw.ellipse((760, 175, 1160, 575), outline=(235, 201, 143, 35), width=2)

    def centered(text, y, fnt, fill=(255, 246, 224, 255)):
        box = draw.textbbox((0, 0), text, font=fnt)
        draw.text(((WIDTH - (box[2] - box[0])) / 2, y), text, font=fnt, fill=fill)

    centered("KOALATV MUSIC", 70, font(34, True), (224, 190, 132, 255))
    centered("AULD LANG SYNE", 285, font(104, True))
    centered("A song of friendship & remembrance", 430, font(38), (225, 220, 220, 255))
    centered("Performed by Bautsch · CC0 recording", 600, font(28), (210, 205, 220, 255))
    centered("Traditional composition · Public domain", 650, font(26), (210, 205, 220, 255))
    centered("© KoalaTV 2026", 990, font(30, True), (255, 230, 183, 255))
    bg_path = output_dir / "background.png"
    background.save(bg_path, optimize=True)

    thumb = Image.new("RGB", (1280, 720))
    tp = thumb.load()
    for y in range(720):
        ratio = y / 719
        color = tuple(int(top[i] * (1 - ratio) + bottom[i] * ratio) for i in range(3))
        for x in range(1280):
            tp[x, y] = color
    td = ImageDraw.Draw(thumb, "RGBA")
    td.ellipse((730, -140, 1270, 400), outline=(235, 201, 143, 100), width=3)
    td.ellipse((780, -90, 1220, 350), outline=(235, 201, 143, 60), width=2)
    td.text((75, 90), "KOALATV MUSIC", font=font(30, True), fill=(224, 190, 132, 255))
    td.text((70, 235), "AULD LANG SYNE", font=font(82, True), fill=(255, 246, 224, 255))
    td.text((75, 365), "A song of friendship & remembrance", font=font(30), fill=(225, 220, 220, 255))
    td.text((75, 625), "© KoalaTV 2026", font=font(26, True), fill=(255, 230, 183, 255))
    thumb_path = output_dir / "thumbnail.png"
    thumb.save(thumb_path, optimize=True)
    return bg_path, thumb_path

def render_video(audio_path, background, captions, output_path):
    filters = []
    caption_files = []
    font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    for index, caption in enumerate(captions, 1):
        text_path = output_path.parent / f"caption_{index:02}.txt"
        text_path.write_text(caption["text"], encoding="utf-8")
        caption_files.append(text_path)
        start, end = float(caption["start"]), float(caption["end"])
        filters.append(
            "drawtext=fontfile=" + font_path
            + ":textfile=" + text_path.as_posix()
            + ":fontcolor=white:fontsize=48:borderw=4:bordercolor=black"
            + ":shadowcolor=black:shadowx=2:shadowy=2"
            + ":x=(w-text_w)/2:y=h*0.72"
            + ":enable='between(t\\," + f"{start:.3f}" + "\\," + f"{end:.3f}" + ")'"
        )
    video_filter = ",".join(filters)
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-loop", "1", "-framerate", str(FPS), "-i", str(background), "-i", str(audio_path),
        "-vf", video_filter, "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
        "-pix_fmt", "yuv420p", "-r", str(FPS), "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-shortest", "-movflags", "+faststart", str(output_path)])

    # Verify a lyric is actually burned into the rendered frames, not merely
    # present in an unrendered sidecar subtitle file.
    first = captions[0]
    sample_time = (float(first["start"]) + float(first["end"])) / 2
    sample_path = output_path.parent / "caption_validation.png"
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{sample_time:.3f}",
        "-i", str(output_path), "-frames:v", "1", str(sample_path)])
    frame = Image.open(sample_path).convert("RGB")
    base = Image.open(background).convert("RGB")
    y0, y1 = int(HEIGHT * 0.68), int(HEIGHT * 0.80)
    frame_crop = frame.crop((80, y0, WIDTH - 80, y1))
    base_crop = base.crop((80, y0, WIDTH - 80, y1))
    from PIL import ImageChops
    diff = ImageChops.difference(frame_crop, base_crop)
    changed_pixels = sum(1 for pixel in diff.getdata() if sum(pixel) > 90)
    if changed_pixels < 250:
        raise RuntimeError("Burned-in lyric overlay was not detected in the rendered MP4.")

    probe = json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(output_path)]))
    video = next((s for s in probe.get("streams", []) if s.get("codec_type") == "video"), None)
    audio = next((s for s in probe.get("streams", []) if s.get("codec_type") == "audio"), None)
    if not video or not audio:
        raise RuntimeError("Rendered MP4 is missing an audio or video stream.")
    if (int(video.get("width", 0)), int(video.get("height", 0))) != (WIDTH, HEIGHT):
        raise RuntimeError("Rendered video dimensions are not 1080x1920.")
    if not audio or int(audio.get("sample_rate", 0)) != 48000:
        raise RuntimeError("Rendered AAC audio must be 48 kHz.")
    if video.get("r_frame_rate") != "30/1":
        raise RuntimeError("Rendered landscape video must be 30 fps.")
    if not output_path.is_file() or output_path.stat().st_size < 100_000:
        raise RuntimeError("Rendered MP4 is missing or unexpectedly small.")
    # Full decode and shared A/V integrity, silence and loudness checks.
    run(["ffmpeg", "-v", "error", "-i", str(output_path), "-f", "null", "-"])
    av_report = inspect_av(output_path, tolerance=0.20)
    return {"video_codec": video.get("codec_name"), "audio_codec": audio.get("codec_name"),
        "audio_sample_rate": int(audio.get("sample_rate", 0)),
        "width": video.get("width"), "height": video.get("height"), "aspect_ratio": "16:9", "orientation": "landscape",
        "fps": FPS, "duration_seconds": round(float(probe["format"]["duration"]), 3),
        "file_size_bytes": output_path.stat().st_size,
        "burned_in_lyric_overlay_pixels_detected": changed_pixels,
        "av_sync_and_audio_qc": av_report}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default="artifacts/first_music_video")
    args = parser.parse_args()
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    audio = out / "AuldLangSyne.ogg"
    mp4 = out / "KoalaTV_Auld_Lang_Syne_Lyric_Video.mp4"
    download_audio(audio)
    srt, lrc, transcription, captions = prepare_captions(audio, out)
    background, thumbnail = create_artwork(out)
    render = render_video(audio, background, captions, mp4)
    report = {
        "status": "RENDERED_AND_VALIDATED",
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "title": "Auld Lang Syne — KoalaTV Lyric Video",
        "artist": "Bautsch", "composition": "Traditional Scottish song; public domain",
        "recording_license": "CC0 1.0 Universal Public Domain Dedication",
        "recording_author": "Bautsch", "recording_source": FILE_PAGE, "audio_download": AUDIO_URL,
        "license_url": LICENSE_URL, "timed_text_reference": TIMED_TEXT_PAGE,
        "audio_sha1_verified": AUDIO_SHA1, "rendered_at_utc": datetime.now(timezone.utc).isoformat(),
        "transcription": transcription, "render": render,
        "files": {"video": mp4.name, "thumbnail": thumbnail.name, "lrc": lrc.name,
            "srt": srt.name, "background": background.name},
        "youtube_upload": "NOT_ATTEMPTED: this first-run workflow produces a verified artifact; publishing is a separate configured Publisher action."
    }
    (out / "production_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (out / "SOURCE_AND_RIGHTS.md").write_text(
        "# Source and rights record\n\n- Song: Auld Lang Syne (traditional Scottish composition; public domain).\n"
        "- Recording: Bautsch, uploaded 10 March 2025.\n- Recording license: CC0 1.0 Universal Public Domain Dedication.\n"
        f"- Recording page: {FILE_PAGE}\n- Direct audio: {AUDIO_URL}\n- License deed: {LICENSE_URL}\n"
        f"- Audio SHA-1 verified: {AUDIO_SHA1}\n- Timed-text reference: {TIMED_TEXT_PAGE}\n"
        "- KoalaTV branding: © KoalaTV 2026.\n- Attribution is included as provenance although CC0 does not require it.\n",
        encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
