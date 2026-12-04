from __future__ import annotations

import os
from datetime import datetime, timezone

from aion_brain import AionBrain
from modules.free_video_pipeline import render_episode_video


def run_daily_pipeline() -> None:
    run_id = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    topic = os.getenv(
        "AION_TOPIC_PROMPT",
        "Practical AI automation, tech tips, and productivity workflows",
    )
    brain = AionBrain()
    plan = brain.plan_episode(niche_prompt=topic, namespace="production")
    output = f"production/video_out/aion_{run_id}.mp4"
    video_path = brain.execute_with_retry(
        "render_episode_video",
        lambda: render_episode_video(plan, output_mp4=output),
        retries=2,
    )

    video_url = ""
    if os.getenv("AION_AUTO_UPLOAD", "false").lower() == "true":
        try:
            import youtube_connect  # type: ignore
            uploader = getattr(youtube_connect, "upload_video", None)
            if uploader is None:
                raise RuntimeError("youtube_connect.upload_video is unavailable.")
            video_url = uploader(
                file_path=video_path, title=plan.title,
                description=plan.description, tags=plan.tags,
            ) or ""
            if not video_url:
                raise RuntimeError("Uploader returned no verified video URL.")
        except Exception as exc:
            brain.memory.remember(
                tier="handoff", namespace="promotion", key=f"pending_upload_{run_id}",
                content=f"Video rendered at {video_path}; upload not confirmed: {exc}",
                importance=9,
            )

    manifest = brain.record_completion(
        run_id, plan, video_path=video_path, video_url=video_url,
    )
    print(f"[AION] Render complete -> {video_path}")
    print(f"[AION] Manifest -> {manifest}")
    print(f"[AION] Publication status -> {'published' if video_url else 'not_published'}")


if __name__ == "__main__":
    run_daily_pipeline()
