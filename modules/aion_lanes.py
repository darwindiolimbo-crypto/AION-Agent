from __future__ import annotations

import asyncio
import json
import os
import re
import subprocess
import textwrap
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import edge_tts
from PIL import Image, ImageDraw, ImageFont

from modules.aion_memory import AionMemory


@dataclass
class LyricEntry:
    rank: int
    title: str
    artist: str
    lyric_line: str
    duration_sec: float = 4.0


@dataclass
class KoalaBeat:
    scene_no: int
    koala_mood: str  # "happy" | "curious" | "surprised" | "calm"
    headline: str
    dialogue: str
    bg_hex: str = "#1E293B"


@dataclass
class LanePackage:
    lane: str  # "koala_series" | "top10_lyrics"
    slug: str
    title: str
    description: str
    tags: list[str]
    rights_cleared: bool = False
    contains_synthetic_media: bool = True
    koala_beats: list[KoalaBeat] = field(default_factory=list)
    lyric_entries: list[LyricEntry] = field(default_factory=list)


def _hex_rgb(hex_str: str) -> tuple[int, int, int]:
    c = hex_str.lstrip("#")
    if len(c) != 6:
        return (30, 41, 59)
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16))


def _load_font(size: int, bold: bool = True) -> ImageFont.ImageFont:
    candidates = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ]
    )
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def draw_koala_character(
    img: Image.Image,
    cx: int,
    cy: int,
    mood: str = "happy",
    bob_offset: int = 0,
) -> None:
    """Consistent programmatic Koala character rig drawn with Pillow (no external video AI)."""
    draw = ImageDraw.Draw(img)
    y = cy + bob_offset

    fur = (138, 150, 168)
    fur_dark = (105, 118, 138)
    ear_inner = (226, 214, 218)
    nose_color = (52, 56, 66)
    belly = (214, 220, 228)

    # Left & Right fluffy round koala ears
    for dx in (-92, 92):
        draw.ellipse([cx + dx - 54, y - 135 - 54, cx + dx + 54, y - 135 + 54], fill=fur, outline=fur_dark, width=4)
        draw.ellipse([cx + dx - 32, y - 135 - 32, cx + dx + 32, y - 135 + 32], fill=ear_inner)

    # Body & belly
    draw.ellipse([cx - 82, y + 25, cx + 82, y + 215], fill=fur, outline=fur_dark, width=4)
    draw.ellipse([cx - 52, y + 55, cx + 52, y + 190], fill=belly)

    # Arms
    draw.ellipse([cx - 115, y + 45, cx - 55, y + 115], fill=fur, outline=fur_dark, width=3)
    draw.ellipse([cx + 55, y + 45, cx + 115, y + 115], fill=fur, outline=fur_dark, width=3)

    # Head
    draw.ellipse([cx - 96, y - 145, cx + 96, y + 42], fill=fur, outline=fur_dark, width=4)

    # Eyes by mood
    for ex in (cx - 36, cx + 36):
        ey = y - 62
        if mood == "happy":
            draw.arc([ex - 16, ey - 10, ex + 16, ey + 14], start=190, end=350, fill=(20, 24, 32), width=5)
        elif mood == "surprised":
            draw.ellipse([ex - 15, ey - 15, ex + 15, ey + 15], fill=(255, 255, 255), outline=(20, 24, 32), width=3)
            draw.ellipse([ex - 7, ey - 7, ex + 7, ey + 7], fill=(20, 24, 32))
        else:
            draw.ellipse([ex - 10, ey - 10, ex + 10, ey + 10], fill=(20, 24, 32))
            draw.ellipse([ex - 4, ey - 6, ex + 1, ey - 1], fill=(255, 255, 255))

    # Signature large oval koala nose
    draw.ellipse([cx - 24, y - 42, cx + 24, y + 14], fill=nose_color)

    # Mouth by mood
    if mood == "happy":
        draw.arc([cx - 26, y + 8, cx + 26, y + 34], start=10, end=170, fill=(35, 39, 48), width=4)
    elif mood == "surprised":
        draw.ellipse([cx - 12, y + 14, cx + 12, y + 36], fill=(90, 35, 45))
    else:
        draw.line([cx - 18, y + 22, cx + 18, y + 22], fill=(35, 39, 48), width=4)


async def _tts_to_mp3(text: str, out_mp3: Path, voice: str = "en-US-AnaNeural") -> None:
    for attempt in range(1, 4):
        try:
            comm = edge_tts.Communicate(text, voice)
            buf = bytearray()
            async for chunk in comm.stream():
                if chunk["type"] == "audio":
                    buf.extend(chunk["data"])
            if not buf:
                raise RuntimeError("Empty audio output from edge-tts")
            out_mp3.write_bytes(bytes(buf))
            return
        except Exception:
            if attempt == 3:
                raise
            await asyncio.sleep(2 * attempt)


def _probe_sec(path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        text=True,
    ).strip()
    return max(float(out), 2.0)


def render_koala_episode(
    pkg: LanePackage,
    output_mp4: str,
    *,
    width: int = 1080,
    height: int = 1920,
    voice: str = "en-US-AnaNeural",
) -> str:
    """Renders an animated Koala episode using multi-beat Pillow character animation + edge-tts + FFmpeg."""
    out_file = Path(output_mp4)
    work = out_file.parent / f"koala_{pkg.slug}"
    work.mkdir(parents=True, exist_ok=True)

    full_dialogue = " ".join(b.dialogue.strip() for b in pkg.koala_beats if b.dialogue.strip())
    voice_mp3 = work / "koala_voice.mp3"
    asyncio.run(_tts_to_mp3(full_dialogue, voice_mp3, voice=voice))
    total_sec = _probe_sec(voice_mp3)

    weights = [max(len(b.dialogue.split()), 1) for b in pkg.koala_beats]
    total_w = sum(weights)

    title_font = _load_font(56, bold=True)
    sub_font = _load_font(38, bold=False)
    tag_font = _load_font(30, bold=True)

    beat_clips: list[Path] = []
    for i, (beat, w_count) in enumerate(zip(pkg.koala_beats, weights)):
        dur = max((w_count / total_w) * total_sec, 1.8)
        frames_dir = work / f"frames_{i:02d}"
        frames_dir.mkdir(parents=True, exist_ok=True)
        fps = 15
        n_frames = int(dur * fps)

        bg_rgb = _hex_rgb(beat.bg_hex)
        wrapped_line = textwrap.fill(beat.dialogue, width=34)

        for f in range(n_frames):
            frame = Image.new("RGB", (width, height), color=bg_rgb)
            draw = ImageDraw.Draw(frame)

            # Subtle eucalyptus / horizon band
            draw.rectangle([0, int(height * 0.72), width, height], fill=(22, 48, 42))
            draw.text((64, 70), f"{pkg.title}  •  EP {i + 1}/{len(pkg.koala_beats)}", fill=(134, 239, 172), font=tag_font)
            draw.text((64, 130), beat.headline.upper(), fill=(255, 255, 255), font=title_font)

            # Animated koala bobbing & blinking
            bob = int(12 * ((f % 10) / 10.0 - 0.5))
            mood = "calm" if (f % 30 == 0) else beat.koala_mood
            draw_koala_character(frame, cx=width // 2, cy=int(height * 0.52), mood=mood, bob_offset=bob)

            # Subtitle caption box
            draw.rounded_rectangle([64, int(height * 0.76), width - 64, height - 120], radius=28, fill=(15, 23, 42))
            draw.multiline_text((96, int(height * 0.79)), wrapped_line, fill=(248, 250, 252), font=sub_font, spacing=10)

            frame.save(frames_dir / f"f_{f:04d}.png")

        clip_path = work / f"beat_{i:02d}.mp4"
        subprocess.run(
            [
                "ffmpeg", "-y",
                "-framerate", str(fps),
                "-i", str(frames_dir / "f_%04d.png"),
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
                "-pix_fmt", "yuv420p",
                str(clip_path),
            ],
            check=True,
        )
        beat_clips.append(clip_path)

    concat_txt = work / "beats.txt"
    concat_txt.write_text("\n".join(f"file '{p.resolve()}'" for p in beat_clips), encoding="utf-8")
    merged_vid = work / "merged_koala.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(merged_vid)],
        check=True,
    )

    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", str(merged_vid),
            "-i", str(voice_mp3),
            "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k",
            "-shortest",
            str(out_file),
        ],
        check=True,
    )
    return str(out_file)


def render_top10_lyric_video(
    pkg: LanePackage,
    audio_file_path: str,
    output_mp4: str,
    *,
    width: int = 1920,
    height: int = 1080,
) -> str:
    """Renders a Top 10 lyric video using a provided audio track + Pillow cards + FFmpeg."""
    if not pkg.rights_cleared:
        raise PermissionError(
            f"Refusing to render '{pkg.slug}' because rights_cleared is False. "
            "Verify licensing/rights before rendering music lyric videos."
        )
    audio_src = Path(audio_file_path)
    if not audio_src.exists():
        raise FileNotFoundError(f"Audio track not found: {audio_src}")

    out_file = Path(output_mp4)
    work = out_file.parent / f"lyrics_{pkg.slug}"
    work.mkdir(parents=True, exist_ok=True)

    rank_font = _load_font(84, bold=True)
    title_font = _load_font(54, bold=True)
    lyric_font = _load_font(44, bold=False)

    clips: list[Path] = []
    for idx, entry in enumerate(pkg.lyric_entries):
        card_png = work / f"entry_{idx:02d}.png"
        img = Image.new("RGB", (width, height), color=(12, 14, 24))
        draw = ImageDraw.Draw(img)

        accent = (244, 63, 94) if idx % 2 == 0 else (56, 189, 248)
        draw.rectangle([40, 40, width - 40, height - 40], outline=accent, width=6)
        draw.text((90, 90), f"#{entry.rank}", fill=accent, font=rank_font)
        draw.text((250, 105), f"{entry.title} — {entry.artist}", fill=(255, 255, 255), font=title_font)

        wrapped_lyric = textwrap.fill(f"“{entry.lyric_line}”", width=48)
        draw.multiline_text((90, int(height * 0.42)), wrapped_lyric, fill=(241, 245, 249), font=lyric_font, spacing=16)
        img.save(card_png)

        clip = work / f"lyric_{idx:02d}.mp4"
        subprocess.run(
            [
                "ffmpeg", "-y",
                "-loop", "1", "-i", str(card_png),
                "-t", f"{entry.duration_sec:.2f}",
                "-vf", f"scale={width}:{height},setsar=1",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
                "-pix_fmt", "yuv420p",
                str(clip),
            ],
            check=True,
        )
        clips.append(clip)

    list_file = work / "lyric_clips.txt"
    list_file.write_text("\n".join(f"file '{c.resolve()}'" for c in clips), encoding="utf-8")
    visual_only = work / "lyrics_visual.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(list_file), "-c", "copy", str(visual_only)],
        check=True,
    )

    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", str(visual_only),
            "-i", str(audio_src),
            "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k",
            "-shortest",
            str(out_file),
        ],
        check=True,
    )
    return str(out_file)


class LaneCoordinator:
    """Tracks episode continuity, rights gates, and upload safety in AionMemory."""

    def __init__(self, memory: AionMemory) -> None:
        self.memory = memory

    def next_koala_episode_number(self) -> int:
        past = self.memory.recall("koala episode", tier="episodic", namespace="koala_series", limit=50)
        return len(past) + 1

    def save_package_handoff(self, pkg: LanePackage) -> None:
        self.memory.remember(
            tier="handoff",
            namespace=pkg.lane,
            key=f"pkg_{pkg.slug}",
            content=f"[{pkg.lane}] {pkg.title} (rights_cleared={pkg.rights_cleared})",
            importance=8,
            metadata=asdict(pkg),
            ttl_hours=72,
        )
