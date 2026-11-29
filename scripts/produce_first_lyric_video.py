#!/usr/bin/env python3
"""Autonomously fetch, transcribe, render, and validate KoalaTV's first lyric-video test."""
from __future__ import annotations
import argparse, difflib, hashlib, json, re, shutil, subprocess, urllib.request
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from faster_whisper import WhisperModel

AUDIO_URL = "https://upload.wikimedia.org/wikipedia/commons/a/a6/AuldLangSyne.ogg"
AUDIO_SHA1 = "1cf4acdffc1c85e3d3b0ef94be8922cec28c61e2"
FILE_PAGE = "https://commons.wikimedia.org/wiki/File:AuldLangSyne.ogg"
TIMED_TEXT_PAGE = "https://commons.wikimedia.org/wiki/TimedText:AuldLangSyne.ogg.en.srt"
LICENSE_URL = "https://creativecommons.org/publicdomain/zero/1.0/"
EXPECTED_WORDS = ("should old acquaintance be forgot and never brought to mind should old acquaintance be forgot and auld lang syne for auld lang syne my dear for auld lang syne we'll take a cup of kindness yet for auld lang syne")
WIDTH, HEIGHT, FPS = 1080, 1920, 30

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

def transcribe_to_captions(audio_path, output_dir):
    model = WhisperModel("base.en", device="cpu", compute_type="int8")
    segments, info = model.transcribe(str(audio_path), language="en", beam_size=5,
        word_timestamps=True, vad_filter=False, condition_on_previous_text=False)
    words, transcript_parts = [], []
    for segment in segments:
        transcript_parts.append(segment.text.strip())
        if segment.words:
            for word in segment.words:
                token = word.word.strip()
                if token:
                    words.append((float(word.start), float(word.end), token))
        elif segment.text.strip():
            words.append((float(segment.start), float(segment.end), segment.text.strip()))
    if len(words) < 8:
        raise RuntimeError(f"Speech recognition returned too few lyric words ({len(words)}).")
    transcript = " ".join(transcript_parts)
    transcript_words = normalize_words(transcript)
    expected_words = normalize_words(EXPECTED_WORDS)
    similarity = difflib.SequenceMatcher(None, " ".join(transcript_words), " ".join(expected_words)).ratio()
    if not any(token in transcript_words for token in ("auld", "syne", "acquaintance")):
        raise RuntimeError(f"Audio transcription did not identify the expected song; refusing to render. Transcript: {transcript!r}")

    # The Commons SRT provides the canonical public-domain lyric text, but its
    # published timestamps run beyond this 42.7-second recording. Use the ASR
    # word-boundary groups from the actual recording for line timing, while
    # replacing low-confidence sung-word ASR text with the verified song text.
    groups, current = [], []
    for word in words:
        if current and (word[0] - current[-1][1] > 0.55 or len(current) >= 6):
            groups.append(current)
            current = []
        current.append(word)
    if current:
        groups.append(current)
    canonical_lines = [
        "Should old acquaintance be forgot,",
        "and never brought to mind?",
        "Should old acquaintance be forgot,",
        "and auld lang syne?",
        "For auld lang syne, my dear,",
        "for auld lang syne,",
        "we'll take a cup of kindness yet,",
        "for auld lang syne.",
    ]
    if len(groups) != len(canonical_lines):
        raise RuntimeError(
            f"Expected {len(canonical_lines)} timed lyric phrases but ASR found {len(groups)}; "
            "refusing to guess line alignment."
        )
    srt_path, lrc_path = output_dir / "lyrics.srt", output_dir / "lyrics.lrc"
    duration = float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(audio_path)]))
    srt_lines, lrc_lines, captions = [], [], []
    for index, (group, lyric) in enumerate(zip(groups, canonical_lines), 1):
        start = max(0.0, group[0][0])
        end = min(duration, max(group[-1][1], start + 0.8))
        if end <= start:
            continue
        captions.append({"start": start, "end": end, "text": lyric})
        srt_lines.extend([str(index), f"{timestamp_srt(start)} --> {timestamp_srt(end)}", lyric, ""])
        lrc_lines.append(f"{timestamp_lrc(start)}{lyric}")
    if len(captions) != len(canonical_lines):
        raise RuntimeError("One or more canonical lyric captions could not be timed.")
    srt_path.write_text("\n".join(srt_lines), encoding="utf-8")
    lrc_path.write_text("\n".join(lrc_lines) + "\n", encoding="utf-8")
    return srt_path, lrc_path, {
        "asr_transcript": transcript,
        "asr_similarity_to_reference": round(similarity, 3),
        "asr_text_used_for_lyrics": False,
        "lyric_text_source": TIMED_TEXT_PAGE,
        "timing_method": "word-level ASR boundaries grouped from this audio; canonical public-domain lyric lines substituted for low-confidence sung-word transcription",
        "language": getattr(info, "language", "en"),
        "caption_lines": len(captions),
        "recognized_words": len(words),
        "audio_duration_seconds": round(duration, 3),
    }, captions

def font(size, bold=False):
    path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    return ImageFont.truetype(path, size=size)

def create_artwork(output_dir):
    background = Image.new("RGB", (WIDTH, HEIGHT))
    pixels = background.load()
    top, bottom = (12, 20, 46), (65, 34, 78)
    for y in range(HEIGHT):
        ratio = y / (HEIGHT - 1)
        color = tuple(int(top[i] * (1 - ratio) + bottom[i] * ratio) for i in range(3))
        for x in range(WIDTH):
            glow = max(0.0, 1.0 - (((x - WIDTH * .52) / 700) ** 2 + ((y - 720) / 900) ** 2))
            pixels[x, y] = tuple(min(255, int(c + glow * (18, 15, 30)[i])) for i, c in enumerate(color))
    draw = ImageDraw.Draw(background, "RGBA")
    draw.ellipse((100, 260, 980, 1140), outline=(235, 201, 143, 90), width=3)
    draw.ellipse((160, 320, 920, 1080), outline=(235, 201, 143, 45), width=2)
    draw.ellipse((230, 390, 850, 1010), outline=(235, 201, 143, 35), width=2)
    def centered(text, y, fnt, fill=(255, 246, 224, 255)):
        box = draw.textbbox((0, 0), text, font=fnt)
        draw.text(((WIDTH - (box[2] - box[0])) / 2, y), text, font=fnt, fill=fill)
    centered("KOALATV MUSIC", 180, font(34, True), (224, 190, 132, 255))
    centered("AULD LANG", 560, font(86, True))
    centered("SYNE", 665, font(112, True))
    centered("A song of friendship & remembrance", 840, font(30), (225, 220, 220, 255))
    centered("Performed by Bautsch · CC0 recording", 1120, font(24), (210, 205, 220, 255))
    centered("Traditional composition · Public domain", 1165, font(22), (210, 205, 220, 255))
    centered("© KoalaTV 2026", 1780, font(30, True), (255, 230, 183, 255))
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
    td.ellipse((420, -180, 1100, 500), outline=(235, 201, 143, 100), width=3)
    td.ellipse((470, -130, 1050, 450), outline=(235, 201, 143, 60), width=2)
    td.text((95, 110), "KOALATV MUSIC", font=font(30, True), fill=(224, 190, 132, 255))
    td.text((90, 245), "AULD LANG SYNE", font=font(82, True), fill=(255, 246, 224, 255))
    td.text((95, 370), "A song of friendship & remembrance", font=font(30), fill=(225, 220, 220, 255))
    td.text((95, 625), "© KoalaTV 2026", font=font(26, True), fill=(255, 230, 183, 255))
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
        "-pix_fmt", "yuv420p", "-r", str(FPS), "-c:a", "aac", "-b:a", "192k",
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
    if not output_path.is_file() or output_path.stat().st_size < 100_000:
        raise RuntimeError("Rendered MP4 is missing or unexpectedly small.")
    return {"video_codec": video.get("codec_name"), "audio_codec": audio.get("codec_name"),
        "width": video.get("width"), "height": video.get("height"),
        "duration_seconds": round(float(probe["format"]["duration"]), 3),
        "file_size_bytes": output_path.stat().st_size,
        "burned_in_lyric_overlay_pixels_detected": changed_pixels}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default="artifacts/first_music_video")
    args = parser.parse_args()
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    audio = out / "AuldLangSyne.ogg"
    mp4 = out / "KoalaTV_Auld_Lang_Syne_Lyric_Video.mp4"
    download_audio(audio)
    srt, lrc, transcription, captions = transcribe_to_captions(audio, out)
    background, thumbnail = create_artwork(out)
    render = render_video(audio, background, captions, mp4)
    report = {
        "status": "RENDERED_AND_VALIDATED", "title": "Auld Lang Syne — KoalaTV Lyric Video",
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
