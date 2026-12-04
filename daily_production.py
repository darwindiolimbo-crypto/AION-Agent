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
    renderer_used = "multi_scene_pipeline"

    def _option2_fallback() -> str:
        nonlocal renderer_used
        renderer_used = "option2_free_pipeline"
        brain.memory.remember(
            tier="handoff",
            namespace="production",
            key=f"fallback_render_{run_id}",
            content=(
                f"Multi-scene render fell back to Option 2 free renderer for "
                f"'{plan.title}' ({plan.topic_slug}) -> {output_mp4}"
            ),
            importance=8,
            metadata={
                "run_id": run_id,
                "topic_slug": plan.topic_slug,
                "renderer": renderer_used,
                "output_mp4": output_mp4,
            },
            ttl_hours=72,
        )
        return render_free_video(
            script=plan.full_narration,
            output_mp4=output_mp4,
        )

    video_path = brain.execute_with_retry(
        "render_episode_video",
        lambda: render_episode_video(plan, output_mp4=output_mp4),
        fallback_fn=_option2_fallback,
        retries=2,
    )

    brain.memory.remember(
        tier="working",
        namespace="production",
        key=f"renderer_used_{run_id}",
        content=f"Run {run_id} rendered via {renderer_used}",
        importance=6,
        metadata={"run_id": run_id, "renderer": renderer_used, "video_path": video_path},
        ttl_hours=48,
    )

    video_url = ""
    if os.getenv("AION_AUTO_UPLOAD", "false").lower() == "true":
        try:
            import youtube_connect

            upload_res = youtube_connect.upload_video(
                file_path=video_path,
                title=plan.title,
                description=plan.description,
                tags=plan.tags,
            )
            video_url = upload_res.get("watch_url", "") if isinstance(upload_res, dict) else str(upload_res or "")
            brain.memory.remember(
                tier="handoff",
                namespace="promotion",
                key=f"uploaded_{run_id}",
                content=f"Uploaded '{plan.title}' to YouTube -> {video_url}",
                importance=8,
                metadata={"run_id": run_id, "upload": upload_res},
                ttl_hours=72,
            )
        except Exception as exc:
            brain.memory.remember(
                tier="handoff",
                namespace="promotion",
                key=f"pending_upload_{run_id}",
                content=f"Video rendered at {video_path} but upload deferred: {exc}",
                importance=9,
                metadata={"run_id": run_id, "video_path": video_path, "error": str(exc)},
                ttl_hours=96,
            )

    brain.record_completion(run_id, plan, video_path=video_path, video_url=video_url)
    print(f"[AION] Run {run_id} complete ({renderer_used}) -> {video_path} | url={video_url or 'none'}")


if __name__ == "__main__":
    run_daily_pipeline()
