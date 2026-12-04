from __future__ import annotations

import asyncio
import subprocess
import textwrap
from pathlib import Path

import edge_tts
from PIL import Image, ImageDraw, ImageFont

from aion_brain import EpisodePlan, SceneCard


async def _synth_tts_with_retry(
    text: str, audio_path: Path, srt_path: Path,
    voice: str = "en-US-ChristopherNeural", retries: int = 3,
) -> None:
    last_err: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            communicate = edge_tts.Communicate(text, voice)
            submaker = edge_tts.SubMaker()
            audio_chunks = bytearray()
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    audio_chunks.extend(chunk["data"])
                elif chunk["type"] in ("WordBoundary", "SentenceBoundary"):
                    submaker.feed(chunk)
            if not audio_chunks:
                raise RuntimeError("Empty audio stream returned by edge-tts.")
            audio_path.write_bytes(bytes(audio_chunks))
            srt_path.write_text(submaker.get_srt(), encoding="utf-8")
            return
        except Exception as exc:
            last_err = exc
            if attempt < retries:
                await asyncio.sleep(2 * attempt)
    raise RuntimeError(f"TTS synthesis failed after {retries} attempts: {last_err}") from last_err


def _hex_to_rgb(value: str) -> tuple[int, int, int]:
    cleaned = value.lstrip("#")
    if len(cleaned) != 6:
        return (56, 189, 248)
    try:
        return tuple(int(cleaned[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]
    except ValueError:
        return (56, 189, 248)


def _render_scene_card(
    scene: SceneCard, index: int, total: int, image_path: Path,
    width: int = 1080, height: int = 1920,
) -> None:
    w, h = int(width * 1.12), int(height * 1.12)
    accent = _hex_to_rgb(scene.accent_color)
    img = Image.new("RGB", (w, h), color=(11, 17, 30))
    draw = ImageDraw.Draw(img)
    draw.rectangle([50, 50, w - 50, h - 50], outline=accent, width=6)
    progress_w = int((w - 140) * ((index + 1) / max(total, 1)))
    draw.rectangle([70, 90, 70 + progress_w, 108], fill=accent)
    try:
        title_font = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 68)
        badge_font = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 34)
    except OSError:
        title_font = badge_font = ImageFont.load_default()
    draw.text((80, 150), f"AION // SCENE {index + 1}/{total}", fill=accent, font=badge_font)
    draw.multiline_text(
        (80, 320), textwrap.fill(scene.headline.upper(), width=20),
        fill=(248, 250, 252), font=title_font, spacing=18,
    )
    img.save(image_path)


def _probe_duration(path: Path) -> float:
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path),
    ], text=True).strip()
    return max(float(out), 3.0)


def render_episode_video(
    plan: EpisodePlan, output_mp4: str = "production/video_out/aion_episode.mp4",
    voice: str = "en-US-ChristopherNeural", width: int = 1080, height: int = 1920,
) -> str:
    if not plan.scenes:
        raise ValueError("Cannot render an episode with no scenes.")
    out_path = Path(output_mp4)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    work_dir = out_path.parent / f"tmp_{plan.topic_slug}"
    work_dir.mkdir(parents=True, exist_ok=True)
    audio_path, srt_path = work_dir / "narration.mp3", work_dir / "captions.srt"
    asyncio.run(_synth_tts_with_retry(plan.full_narration, audio_path, srt_path, voice=voice))
    total_duration = _probe_duration(audio_path)
    counts = [max(len(s.narration.split()), 1) for s in plan.scenes]
    total_words = sum(counts)
    concat_path = work_dir / "concat.txt"
    concat_lines: list[str] = []

    for idx, (scene, word_count) in enumerate(zip(plan.scenes, counts)):
        scene_duration = max((word_count / total_words) * total_duration, 1.5)
        frames = max(int(scene_duration * 30), 45)
        image_path = work_dir / f"scene_{idx:02d}.png"
        clip_path = work_dir / f"clip_{idx:02d}.mp4"
        _render_scene_card(scene, idx, len(plan.scenes), image_path, width, height)
        zoom_filter = (
            f"zoompan=z='min(zoom+0.0006,1.10)':d=1:"
            f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
            f"s={width}x{height}:fps=30"
        )
        subprocess.run([
            "ffmpeg", "-y", "-loop", "1", "-framerate", "30", "-i", str(image_path),
            "-vf", zoom_filter, "-frames:v", str(frames),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
            "-pix_fmt", "yuv420p", str(clip_path),
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        concat_lines.append(f"file '{clip_path.resolve()}'")

    concat_path.write_text("\n".join(concat_lines) + "\n", encoding="utf-8")
    stitched = work_dir / "stitched.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_path),
        "-c", "copy", str(stitched),
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    subtitle_filter = f"subtitles='{srt_path.as_posix()}':force_style='FontName=DejaVu Sans,FontSize=18,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=2,Alignment=2,MarginV=190'"
    subprocess.run([
        "ffmpeg", "-y", "-i", str(stitched), "-i", str(audio_path),
        "-vf", subtitle_filter, "-c:v", "libx264", "-preset", "veryfast",
        "-crf", "22", "-c:a", "aac", "-b:a", "192k",
        "-pix_fmt", "yuv420p", "-shortest", str(out_path),
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    if not out_path.exists() or out_path.stat().st_size == 0:
        raise RuntimeError("FFmpeg reported success but the MP4 artifact is missing or empty.")
    return str(out_path)
