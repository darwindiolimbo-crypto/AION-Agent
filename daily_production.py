from datetime import datetime, timezone
import os

from brain import AionBrain
from modules.free_video_pipeline import render_episode_video
from modules.option2_free_pipeline import render_free_video


def run_daily_pipeline() -> None:
    run_id = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    niche = os.getenv(
        "AION_TOPIC_PROMPT",
        "Practical AI automation, tech tips, and productivity workflows",
    )

    brain = AionBrain()
    plan = brain.plan_episode(niche_prompt=niche, namespace="production")
    output_mp4 = f"production/video_out/aion_{run_id}.mp4"

    video_path = brain.execute_with_retry(
        "render_episode_video",
        lambda: render_episode_video(plan, output_mp4=output_mp4),
        fallback_fn=lambda: render_free_video(
            script=plan.full_narration,
            output_mp4=output_mp4,
        ),
        retries=2,
    )

    video_url = ""
    if os.getenv("AION_AUTO_UPLOAD", "false").lower() == "true":
        try:
            import youtube_connect  # type: ignore

            if hasattr(youtube_connect, "upload_video"):
                video_url = youtube_connect.upload_video(
                    file_path=video_path,
                    title=plan.title,
                    description=plan.description,
                    tags=plan.tags,
                ) or ""
        except Exception as exc:
            brain.memory.remember(
                tier="handoff",
                namespace="promotion",
                key=f"pending_upload_{run_id}",
                content=f"Video rendered at {video_path} but upload deferred: {exc}",
                importance=9,
            )

    brain.record_completion(run_id, plan, video_path=video_path, video_url=video_url)
    print(f"[AION] Run {run_id} complete -> {video_path}")


if __name__ == "__main__":
    run_daily_pipeline()
