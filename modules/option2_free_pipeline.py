from __future__ import annotations

import asyncio
import os
import subprocess
from pathlib import Path

import edge_tts
from PIL import Image, ImageDraw


async def _synth_tts_with_retry(
    text: str,
    audio_path: Path,
    srt_path: Path,
    voice: str = "en-US-ChristopherNeural",
    retries: int = 3,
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
                raise RuntimeError("edge-tts returned empty audio stream")

            audio_path.write_bytes(bytes(audio_chunks))
            srt_path.write_text(submaker.get_srt(), encoding="utf-8")
            return
        except Exception as exc:
            last_err = exc
            if attempt < retries:
                await asyncio.sleep(2 * attempt)

    raise RuntimeError(f"TTS failed after {retries} attempts: {last_err}")


def _build_scene_image(
    image_path: Path,
    width: int = 1080,
    height: int = 1920,
    bg_color: tuple[int, int, int] = (15, 23, 42),
    accent_color: tuple[int, int, int] = (56, 189, 248),
) -> None:
    # Oversized slightly so subtle zoom/pan in FFmpeg avoids black edges
    w, h = int(width * 1.15), int(height * 1.15)
    img = Image.new("RGB", (w, h), color=bg_color)
    draw = ImageDraw.Draw(img)
    draw.rectangle([60, 60, w - 60, h - 60], outline=accent_color, width=8)
    img.save(image_path)


def render_free_video(
    script: str,
    output_mp4: str = "production/video_out/aion_short.mp4",
    voice: str = "en-US-ChristopherNeural",
    width: int = 1080,
    height: int = 1920,
    bg_color: tuple[int, int, int] = (15, 23, 42),
    accent_color: tuple[int, int, int] = (56, 189, 248),
) -> str:
    """100% free pipeline: edge-tts voiceover + Pillow scene + FFmpeg zoom & captions."""
    out_path = Path(output_mp4)
    work_dir = out_path.parent / f"opt2_{out_path.stem}"
    work_dir.mkdir(parents=True, exist_ok=True)

    audio_path = work_dir / "voiceover.mp3"
    srt_path = work_dir / "captions.srt"
    bg_path = work_dir / "scene_bg.png"

    asyncio.run(_synth_tts_with_retry(script, audio_path, srt_path, voice=voice))
    _build_scene_image(
        bg_path,
        width=width,
        height=height,
        bg_color=bg_color,
        accent_color=accent_color,
    )

    vf_chain = (
        f"zoompan=z='min(zoom+0.0005,1.12)':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={width}x{height}:fps=30,"
        f"subtitles={srt_path}:force_style='FontName=DejaVu Sans,FontSize=18,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=2,Alignment=2,MarginV=180'"
    )

    cmd = [
        "ffmpeg",
        "-y",
        "-loop", "1",
        "-i", str(bg_path),
        "-i", str(audio_path),
        "-vf", vf_chain,
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "23",
        "-c:a", "aac",
        "-b:a", "192k",
        "-pix_fmt", "yuv420p",
        "-shortest",
        str(out_path),
    ]
    subprocess.run(cmd, check=True)
    return str(out_path)


if __name__ == "__main__":
    sample = os.getenv("AION_VIDEO_SCRIPT", "AION Option 2 free video pipeline ready.")
    print(render_free_video(sample))
