from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from brain import AionBrain
from modules.brain.router import ask as router_ask
from modules.free_video_pipeline import render_episode_video
from modules.option2_free_pipeline import render_free_video

EPISODES_PER_DAY = 2
PARTS_PER_EPISODE = 4
SERIES_BRIEF = (
    "a mischievous little koala in funny children's entertainment; "
    "make it age-appropriate, original, kind, and suitable for family viewing"
)
SPECIALISTS = (
    ("scriptwriter", "Write an original, engaging children's episode script with a strong opening, clear conflict, and satisfying ending."),
    ("storyboard_artist", "Turn the script into a visual storyboard with scene-by-scene action, framing, and transitions."),
    ("video_editor", "Create an edit plan from the storyboard: pacing, scene order, on-screen text, narration cues, and sound design notes."),
    ("safety_reviewer", "Review the script, storyboard, and edit plan for child safety, age suitability, privacy, and harmful imitation. End with exactly one line: DECISION: APPROVED or DECISION: REVISIONS REQUIRED or DECISION: REJECTED."),
    ("metadata_specialist", "Prepare a truthful title, description, and tags. End with exactly one line: DECISION: APPROVED or DECISION: REVISIONS REQUIRED or DECISION: REJECTED."),
    ("story_reviewer", "Review story coherence, originality, continuity, and whether the ending resolves the story. End with exactly one line: DECISION: APPROVED or DECISION: REVISIONS REQUIRED or DECISION: REJECTED."),
    ("growth_reviewer", "Review audience clarity, opening hook, retention, and packaging without clickbait or misleading claims. End with exactly one line: DECISION: APPROVED or DECISION: REVISIONS REQUIRED or DECISION: REJECTED."),
)
REVIEW_STAGES = {"safety_reviewer", "metadata_specialist", "story_reviewer", "growth_reviewer"}
ROOT = Path(__file__).resolve().parent


def ask(message: str, provider: str = "gemini", history: list[dict[str, str]] | None = None) -> str:
    """Compatibility API for specialist calls; this deployment deliberately uses Gemini only."""
    selected = str(provider).strip().lower()
    if selected not in {"gemini", "auto"}:
        raise ValueError("AION specialist workflow supports Gemini only; OpenRouter is disabled.")
    return router_ask(message, provider="gemini", history=history)


def _decision(output: str) -> str:
    match = re.search(r"^\s*DECISION\s*:\s*(APPROVED|REVISIONS REQUIRED|REJECTED)\s*$",
                      output or "", flags=re.IGNORECASE | re.MULTILINE)
    return match.group(1).upper() if match else "MISSING"


def _report_path(episode_date: str, episode_number: int) -> Path:
    safe_date = re.sub(r"[^0-9-]", "", str(episode_date)) or "undated"
    return ROOT / "production" / "episodes" / safe_date / f"episode_{episode_number}" / "review_report.json"


def build_episode(episode_date: str, episode_number: int) -> str:
    """Run seven sequential Gemini stages; persist each handoff and fail closed."""
    if episode_number < 1 or episode_number > EPISODES_PER_DAY:
        raise ValueError(f"episode_number must be between 1 and {EPISODES_PER_DAY}")
    outputs: dict[str, str] = {}
    decisions: dict[str, str] = {}
    path = _report_path(episode_date, episode_number)
    path.parent.mkdir(parents=True, exist_ok=True)

    def persist(status: str) -> None:
        stages = [{"specialist": name, "status": "responded" if outputs.get(name) else "failed",
                   "decision": decisions.get(name), "output": outputs.get(name, "")}
                  for name, _ in SPECIALISTS]
        all_responded = all(item["status"] == "responded" for item in stages)
        all_approved = len(decisions) == len(REVIEW_STAGES) and all(v == "APPROVED" for v in decisions.values())
        approved = status == "COMPLETE" and all_responded and all_approved
        report = {"episode_date": str(episode_date), "episode_number": episode_number,
            "series_brief": SERIES_BRIEF, "provider": "gemini", "stages": stages,
            "review_decisions": decisions, "all_specialists_responded": all_responded,
            "all_reviews_approved": all_approved,
            "review_status": "AGENT REVIEWS PASSED" if approved else "BLOCKED",
            "approved_for_render": approved, "parts_per_episode": PARTS_PER_EPISODE,
            "stage_execution_status": status, "rendered": False, "published": False}
        path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    for specialist, instruction in SPECIALISTS:
        prior = "\n\n".join(f"### {name} output\n{value}" for name, value in outputs.items()) or "No prior specialist output."
        prompt = (f"Series brief: {SERIES_BRIEF}.\n"
            f"Production date: {episode_date}; episode: {episode_number} of {EPISODES_PER_DAY}.\n"
            f"Structure: exactly {PARTS_PER_EPISODE} clearly labeled parts within this episode.\n"
            f"Your role: {specialist}.\nTask: {instruction}\n"
            "Use prior specialist handoffs below, correct problems rather than repeating them, "
            "and preserve continuity. Do not claim assets were generated, edited, or exported.\n\n" + prior)
        try:
            response = ask(prompt, provider="gemini")
            output = response.strip() if isinstance(response, str) else ""
            if not output:
                raise RuntimeError("Gemini returned an empty specialist response.")
            outputs[specialist] = output
            if specialist in REVIEW_STAGES:
                decisions[specialist] = _decision(output)
            persist("IN_PROGRESS")
        except Exception as exc:
            outputs[specialist] = ""
            persist(f"FAILED:{specialist}")
            raise RuntimeError(f"Episode {episode_number} specialist {specialist} failed; partial handoffs saved to {path}: {exc}") from exc

    persist("COMPLETE")
    final_report = json.loads(path.read_text(encoding="utf-8"))
    lines = [f"Episode {episode_number} — {episode_date}"]
    for name, _ in SPECIALISTS:
        lines.extend([f"\n## {name}\n", outputs.get(name, "")])
    lines.append("\nAGENT REVIEWS PASSED" if final_report["approved_for_render"] else
        "\nAGENT REVIEWS BLOCKED: " + ", ".join(f"{name}={value}" for name, value in decisions.items() if value != "APPROVED"))
    lines.append(f"\nReview report: {path.relative_to(ROOT)}")
    return "\n".join(lines)

def _render_and_verify(brain: AionBrain, plan: Any, output_mp4: Path, run_id: str) -> str:
    renderer_used = "multi_scene_pipeline"

    def fallback() -> str:
        nonlocal renderer_used
        renderer_used = "option2_free_pipeline"
        return render_free_video(script=plan.full_narration, output_mp4=str(output_mp4))

    video_path = brain.execute_with_retry(
        "render_episode_video",
        lambda: render_episode_video(plan, output_mp4=str(output_mp4)),
        fallback_fn=fallback,
        retries=2,
    )
    path = Path(video_path)
    if not path.is_file() or path.stat().st_size <= 0:
        raise RuntimeError(f"Renderer returned without a non-empty MP4: {video_path}")
    brain.memory.remember(
        tier="working", namespace="production", key=f"renderer_used_{run_id}",
        content=f"Run {run_id} rendered via {renderer_used}",
        importance=6,
        metadata={"run_id": run_id, "renderer": renderer_used,
                  "video_path": str(path), "bytes": path.stat().st_size},
        ttl_hours=48,
    )
    return str(path)


def run_daily_pipeline() -> None:
    episode_date = datetime.now(timezone.utc).date().isoformat()
    niche = os.getenv("AION_TOPIC_PROMPT", SERIES_BRIEF)
    for episode_number in range(1, EPISODES_PER_DAY + 1):
        build_episode(episode_date, episode_number)
        review_path = _report_path(episode_date, episode_number)
        review_report = json.loads(review_path.read_text(encoding="utf-8"))
        if review_report.get("approved_for_render") is not True:
            print(f"[AION] Episode {episode_number} blocked by specialist review; no render attempted.")
            continue

        run_id = f"{episode_date.replace('-', '')}_episode{episode_number}"
        report_path = review_path
        report = review_report
        edit_output = next(item["output"] for item in report["stages"]
                           if item["specialist"] == "video_editor")
        brain = AionBrain()
        planning_prompt = (
            f"{niche}. Episode {episode_number} of {EPISODES_PER_DAY}. "
            f"Build exactly {PARTS_PER_EPISODE} labeled story parts. "
            "Use this approved editor handoff as production guidance:\n" + edit_output
        )
        plan = brain.plan_episode(niche_prompt=planning_prompt, namespace="production")
        output_mp4 = ROOT / "production" / "video_out" / f"aion_{run_id}.mp4"
        try:
            video_path = _render_and_verify(brain, plan, output_mp4, run_id)
        except Exception as exc:
            report["render_status"] = "FAILED"
            report["render_error"] = str(exc)[:1000]
            report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                   encoding="utf-8")
            print(f"[AION] Episode {episode_number} render failed: {exc}")
            continue

        report["render_status"] = "RENDERED"
        report["rendered"] = True
        report["video_path"] = video_path
        report["video_bytes"] = Path(video_path).stat().st_size
        video_url = ""
        publication_verified = False
        if os.getenv("AION_AUTO_UPLOAD", "false").lower() == "true":
            try:
                import youtube_connect
                upload_res = youtube_connect.upload_video(
                    file_path=video_path, title=plan.title,
                    description=plan.description, tags=plan.tags,
                )
                if isinstance(upload_res, dict):
                    video_url = str(upload_res.get("watch_url", "") or "")
                    publication_verified = bool(upload_res.get("verified") is True and video_url)
                if video_url:
                    report["upload_status"] = "VERIFIED" if publication_verified else "UNVERIFIED_RECEIPT"
                    report["video_url"] = video_url
                else:
                    report["upload_status"] = "NO_VERIFIED_URL"
            except Exception as exc:
                report["upload_status"] = "FAILED"
                report["upload_error"] = str(exc)[:1000]

        brain.record_completion(
            run_id, plan, video_path=video_path, video_url=video_url,
            publication_verified=publication_verified,
        )
        report["published"] = publication_verified
        report["publication_status"] = "VERIFIED" if publication_verified else "NOT_VERIFIED"
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                               encoding="utf-8")
        print(f"[AION] Episode {episode_number} rendered -> {video_path}; "
              f"publication={'verified' if publication_verified else 'not verified'}")


if __name__ == "__main__":
    run_daily_pipeline()
