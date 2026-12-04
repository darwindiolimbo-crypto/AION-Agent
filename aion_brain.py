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
        if len(self.scenes) > 8:
            raise ValueError("EpisodePlan contains too many scenes.")


class AionBrain:
    """Memory-aware Gemini planning engine for AION short-form video production."""

    def __init__(
        self, model: str = "gemini-3.5-flash-lite",
        memory_db: str = "memory/aion_canonical.db",
        runs_dir: str = "production/runs",
    ) -> None:
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError("GEMINI_API_KEY is not configured.")
        self.model = model
        self.memory = AionMemory(db_path=memory_db)
        self.runs_dir = Path(runs_dir)
        self.runs_dir.mkdir(parents=True, exist_ok=True)
        self.client = genai.Client(api_key=api_key)
        self.memory.remember(
            tier="canonical", key="on_time_video_rule",
            content=("Inspect canonical memory, task state and prior handoffs; "
                     "avoid duplicate topics and never claim a render or upload without evidence."),
            importance=10,
        )

    def execute_with_retry(
        self, step_name: str, fn: Callable[[], T], *,
        fallback_fn: Callable[[], T] | None = None,
        retries: int = 3, delay_sec: float = 2.0,
    ) -> T:
        last_err: Exception | None = None
        for attempt in range(1, retries + 1):
            try:
                return fn()
            except Exception as exc:
                last_err = exc
                if attempt < retries:
                    time.sleep(delay_sec * attempt)
        if fallback_fn is not None:
            return fallback_fn()
        raise RuntimeError(f"[{step_name}] failed after {retries} retries: {last_err}") from last_err

    def plan_episode(self, niche_prompt: str, namespace: str = "production") -> EpisodePlan:
        context = self.memory.build_prompt_context(niche_prompt, namespace=namespace)
        system_instruction = (
            "You are AION's executive production brain. Follow canonical rules and active "
            "department handoffs. Create an original, high-retention 35-55 second vertical "
            "video script in 4-6 concise scenes. Return only valid JSON."
        )
        prompt = f"""{context}

TASK: Create an original episode plan for: {niche_prompt}

Return JSON with this schema:
{{
  "topic_slug": "kebab-case-unique-slug",
  "title": "Catchy under-70-character title",
  "description": "Two-sentence SEO description with hashtags",
  "tags": ["tag1", "tag2", "tag3"],
  "scenes": [
    {{
      "headline": "3-6 word on-screen hook",
      "narration": "1-2 spoken sentences",
      "accent_color": "#38BDF8"
    }}
  ]
}}
"""
        def call_gemini() -> EpisodePlan:
            response = self.client.models.generate_content(
                model=self.model, contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    response_mime_type="application/json", temperature=0.7,
                ),
            )
            if not response.text:
                raise RuntimeError("Gemini returned an empty response.")
            raw = json.loads(response.text)
            slug = re.sub(r"[^a-z0-9-]+", "-", raw["topic_slug"].lower()).strip("-")
            if not slug:
                raise ValueError("Gemini returned an invalid topic_slug.")
            if self.memory.is_topic_covered(slug):
                raise ValueError(f"Topic already published; refusing duplicate: {slug}")
            scenes = [SceneCard(
                narration=s["narration"], headline=s.get("headline", raw["title"]),
                accent_color=s.get("accent_color", "#38BDF8"),
            ) for s in raw.get("scenes", [])]
            plan = EpisodePlan(
                topic_slug=slug, title=raw["title"],
                description=raw.get("description", raw["title"]),
                tags=raw.get("tags", ["AION", "Shorts"]), scenes=scenes,
            )
            plan.validate()
            return plan

        plan = self.execute_with_retry("plan_episode", call_gemini, retries=3)
        self.memory.remember(
            tier="handoff", namespace=namespace, key="latest_planned_episode",
            content=f"Planned '{plan.title}' ({plan.topic_slug}) with {len(plan.scenes)} scenes.",
            metadata=asdict(plan), ttl_hours=48,
        )
        return plan

    def record_completion(
        self, run_id: str, plan: EpisodePlan, video_path: str, video_url: str = ""
    ) -> Path:
        # A topic is marked published only after a real platform URL is returned.
        if video_url:
            self.memory.mark_topic_published(
                topic_slug=plan.topic_slug, title=plan.title,
                platform="youtube", video_url=video_url,
            )
        self.memory.remember(
            tier="episodic", namespace="production", key=f"run_{run_id}",
            content=f"Rendered '{plan.title}' -> {video_path} ({video_url or 'artifact-only'})",
            importance=7,
        )
        manifest = self.runs_dir / f"{run_id}.json"
        manifest.write_text(json.dumps({
            "run_id": run_id, "completed_at": datetime.now(timezone.utc).isoformat(),
            "video_path": video_path, "video_url": video_url,
            "publication_status": "published" if video_url else "rendered_not_published",
            "plan": asdict(plan),
        }, indent=2), encoding="utf-8")
        return manifest
