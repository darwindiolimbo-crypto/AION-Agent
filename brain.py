from __future__ import annotations

import json
import os
import re
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, TypeVar

from google import genai
from google.genai import types

from modules.aion_memory import AionMemory

T = TypeVar("T")


@dataclass
class SceneCard:
    narration: str
    headline: str
    accent_color: str = "#38BDF8"


@dataclass
class EpisodePlan:
    topic_slug: str
    title: str
    description: str
    tags: list[str]
    scenes: list[SceneCard] = field(default_factory=list)

    @property
    def full_narration(self) -> str:
        return " ".join(s.narration.strip() for s in self.scenes if s.narration.strip())

    def validate(self) -> None:
        if not self.title.strip():
            raise ValueError("EpisodePlan missing title.")
        if not self.scenes:
            raise ValueError("EpisodePlan must contain at least 1 scene.")
        if len(self.full_narration) < 40:
            raise ValueError("EpisodePlan narration is too short (<40 chars).")


class AionBrain:
    """Core reasoning, memory-aware planning, and resilient execution engine for AION."""

    def __init__(
        self,
        model: str | None = None,
        memory_db: str = "memory/aion_canonical.db",
        runs_dir: str = "production/runs",
    ) -> None:
        resolved_model = (
            model
            or os.environ.get("AION_GEMINI_MODEL", "").strip()
            or "gemini-3.5-flash-lite"
        )
        if resolved_model.startswith("models/"):
            resolved_model = resolved_model.split("models/", 1)[1]

        self.model = resolved_model
        self.memory = AionMemory(db_path=memory_db)
        self.runs_dir = Path(runs_dir)
        self.runs_dir.mkdir(parents=True, exist_ok=True)
        self.client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

        self.memory.remember(
            tier="canonical",
            key="on_time_video_rule",
            content="Always inspect canonical memory, task state, and prior handoffs; produce and upload videos on time without duplicate topics.",
            importance=10,
        )

    def execute_with_retry(
        self,
        step_name: str,
        fn: Callable[[], T],
        *,
        fallback_fn: Callable[[], T] | None = None,
        retries: int = 3,
        delay_sec: float = 2.0,
    ) -> T:
        last_err: Exception | None = None
        for attempt in range(1, retries + 1):
            try:
                return fn()
            except Exception as exc:
                last_err = exc
                err_str = str(exc)
                if "404" in err_str and "NOT_FOUND" in err_str:
                    break
                if attempt < retries:
                    time.sleep(delay_sec * attempt)

        if fallback_fn is not None:
            return fallback_fn()

        raise RuntimeError(f"[{step_name}] failed after {retries} retries: {last_err}")

    def _fallback_plan(self, niche_prompt: str, slug: str) -> EpisodePlan:
        return EpisodePlan(
            topic_slug=slug,
            title=f"AION Dispatch: {niche_prompt[:52]}",
            description=f"Automated AION production brief on {niche_prompt}. #AION #Shorts",
            tags=["AION", "Automation", "CreatorWorkflow"],
            scenes=[
                SceneCard(
                    headline="Hook & Setup",
                    narration=f"Today on AION, we break down {niche_prompt} into clear steps you can apply right away.",
                    accent_color="#38BDF8",
                ),
                SceneCard(
                    headline="Core Execution",
                    narration="Consistency, clean handoffs, and repeatable pipelines beat one-off effort every single time.",
                    accent_color="#22C55E",
                ),
                SceneCard(
                    headline="Takeaway",
                    narration="Save this workflow in your system, refine what works, and ship on schedule.",
                    accent_color="#F59E0B",
                ),
            ],
        )

    def plan_episode(self, niche_prompt: str, namespace: str = "production") -> EpisodePlan:
        context_block = self.memory.build_prompt_context(niche_prompt, namespace=namespace)
        system_instruction = (
            "You are AION's executive production brain. "
            "Follow all CANONICAL RULES and ACTIVE DEPARTMENT HANDOFFS strictly. "
            "Produce an original, age-appropriate 35-55 second vertical video script "
            "broken into 4 to 6 punchy scenes. Return ONLY valid JSON matching the schema."
        )
        prompt = f"""{context_block}

## TASK
Create an original episode plan for: {niche_prompt}

JSON Schema:
{{
  "topic_slug": "kebab-case-unique-slug",
  "title": "Catchy under-70-char title",
  "description": "2-sentence SEO description with hashtags",
  "tags": ["tag1", "tag2", "tag3"],
  "scenes": [
    {{
      "headline": "3-6 word on-screen hook/title",
      "narration": "1-2 spoken sentences for this scene",
      "accent_color": "#38BDF8"
    }}
  ]
}}
"""

        def _call_gemini() -> EpisodePlan:
            resp = self.client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    response_mime_type="application/json",
                ),
            )
            raw = json.loads(resp.text)
            slug = re.sub(r"[^a-z0-9-]+", "-", raw["topic_slug"].lower()).strip("-")
            if self.memory.is_topic_covered(slug):
                slug = f"{slug}-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M')}"

            scenes = [
                SceneCard(
                    narration=s["narration"],
                    headline=s.get("headline", raw["title"]),
                    accent_color=s.get("accent_color", "#38BDF8"),
                )
                for s in raw.get("scenes", [])
            ]
            plan = EpisodePlan(
                topic_slug=slug,
                title=raw["title"],
                description=raw.get("description", raw["title"]),
                tags=raw.get("tags", ["AION", "Shorts"]),
                scenes=scenes,
            )
            plan.validate()
            return plan

        base_slug = re.sub(r"[^a-z0-9-]+", "-", niche_prompt.lower()).strip("-")[:40] or "aion-episode"
        if self.memory.is_topic_covered(base_slug):
            base_slug = f"{base_slug}-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M')}"

        def _plan_fallback() -> EpisodePlan:
            self.memory.remember(
                tier="handoff",
                namespace=namespace,
                key=f"planner_fallback_{base_slug}",
                content=f"Gemini planner ({self.model}) unavailable; used structured fallback plan for '{niche_prompt}'.",
                importance=8,
                ttl_hours=48,
            )
            return self._fallback_plan(niche_prompt, base_slug)

        plan = self.execute_with_retry(
            "plan_episode", _call_gemini, fallback_fn=_plan_fallback, retries=3,
        )
        self.memory.remember(
            tier="handoff", namespace=namespace, key="latest_planned_episode",
            content=f"Planned '{plan.title}' ({plan.topic_slug}) with {len(plan.scenes)} scenes using {self.model}.",
            metadata=asdict(plan), ttl_hours=48,
        )
        return plan

    def record_completion(
        self, run_id: str, plan: EpisodePlan, video_path: str,
        video_url: str = "", *, publication_verified: bool = False,
    ) -> Path:
        if publication_verified and video_url.startswith(("https://www.youtube.com/", "https://youtu.be/")):
            self.memory.mark_topic_published(
                topic_slug=plan.topic_slug, title=plan.title,
                platform="youtube", video_url=video_url,
            )
        self.memory.remember(
            tier="episodic", namespace="production", key=f"run_{run_id}",
            content=f"Rendered '{plan.title}' -> {video_path} "
                    f"({'verified YouTube publication: ' + video_url if publication_verified else 'publication not verified'})",
            importance=7,
        )
        manifest = self.runs_dir / f"{run_id}.json"
        manifest.write_text(
            json.dumps({
                "run_id": run_id,
                "completed_at": datetime.now(timezone.utc).isoformat(),
                "video_path": video_path,
                "video_url": video_url,
                "publication_verified": bool(publication_verified),
                "plan": asdict(plan),
            }, indent=2),
            encoding="utf-8",
        )
        return manifest
