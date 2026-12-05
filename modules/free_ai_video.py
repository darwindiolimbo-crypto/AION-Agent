from __future__ import annotations

import json
import os
import subprocess
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from modules.aion_memory import AionMemory


@dataclass
class GeneratedClip:
    scene_index: int
    clip_path: Path | None
    provider: str  # "external_free_ai" | "local_ffmpeg_fallback"
    detail: str


class FreeAIVideoGenerator:
    """Non-blocking free AI video generator with ffprobe verification and local fallback."""

    def __init__(
        self,
        output_dir: str = "production/koala_clips",
        db_path: str = "memory/aion_canonical.db",
    ) -> None:
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.memory = AionMemory(db_path=db_path)
        self.endpoint = os.environ.get("FREE_AI_VIDEO_ENDPOINT", "").strip()
        self.api_key = os.environ.get("FREE_AI_VIDEO_API_KEY", "").strip()
        self.timeout_sec = int(os.environ.get("FREE_AI_VIDEO_TIMEOUT", "30"))

    def build_prompt(self, headline: str, narration: str, style_accent: str = "#38BDF8") -> str:
        koala_bible = (
            "Consistent stylized 3D/2D animated koala character with soft grey fur, "
            "large expressive eyes, fluffy cream inner ears, warm eucalyptus forest backdrop, "
            "smooth cinematic camera motion, clean framing, no text overlays, no watermarks."
        )
        return f"{koala_bible} Scene: {headline}. Action: {narration} Color accent: {style_accent}."

    def _verify_video_stream(self, clip_path: Path) -> bool:
        if not clip_path.is_file() or clip_path.stat().st_size == 0:
            return False
        res = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=codec_name,width,height",
                "-of",
                "default=noprint_wrappers=1",
                str(clip_path),
            ],
            capture_output=True,
            text=True,
        )
        return res.returncode == 0 and "codec_name=" in res.stdout

    def generate_scene_clip(
        self,
        scene_index: int,
        headline: str,
        narration: str,
        duration_sec: int = 5,
        style_accent: str = "#38BDF8",
    ) -> GeneratedClip:
        prompt = self.build_prompt(headline, narration, style_accent)

        if not self.endpoint:
            return GeneratedClip(
                scene_index=scene_index,
                clip_path=None,
                provider="local_ffmpeg_fallback",
                detail="FREE_AI_VIDEO_ENDPOINT not configured; using deterministic local Pillow/FFmpeg renderer.",
            )

        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        payload = json.dumps(
            {
                "prompt": prompt,
                "duration": duration_sec,
                "aspect_ratio": "16:9",
            }
        ).encode("utf-8")

        try:
            req = urllib.request.Request(self.endpoint, data=payload, headers=headers, method="POST")
            with urllib.request.urlopen(req, timeout=self.timeout_sec) as resp:
                data = json.loads(resp.read().decode("utf-8"))

            video_url = str(data.get("video_url") or data.get("url") or "").strip()
            if not video_url:
                raise RuntimeError("Endpoint returned no video_url.")

            clip_path = self.output_dir / f"koala_scene_{scene_index:02d}.mp4"
            urllib.request.urlretrieve(video_url, clip_path)

            if not self._verify_video_stream(clip_path):
                clip_path.unlink(missing_ok=True)
                raise RuntimeError("Downloaded clip failed ffprobe video stream verification.")

            self.memory.remember(
                tier="episodic",
                namespace="production",
                key=f"koala_ai_clip_{scene_index}",
                content=f"Verified free AI clip generated for scene {scene_index}: {headline}",
                importance=6,
            )
            return GeneratedClip(
                scene_index=scene_index,
                clip_path=clip_path,
                provider="external_free_ai",
                detail=str(clip_path),
            )
        except Exception as exc:
            self.memory.remember(
                tier="handoff",
                namespace="production",
                key=f"koala_ai_clip_fallback_{scene_index}",
                content=f"Free AI video provider unavailable on scene {scene_index} ({exc}); falling back to local Pillow/FFmpeg.",
                importance=7,
                ttl_hours=24,
            )
            return GeneratedClip(
                scene_index=scene_index,
                clip_path=None,
                provider="local_ffmpeg_fallback",
                detail=str(exc),
            )
