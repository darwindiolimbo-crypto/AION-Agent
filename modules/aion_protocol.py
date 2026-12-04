from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any

from brain import EpisodePlan
from modules.aion_memory import AionMemory


@dataclass
class AgentMessage:
    task_id: str
    sender: str
    recipient: str
    stage: str  # "research" | "script" | "critique" | "render" | "publish"
    status: str = "ok"  # "ok" | "needs_revision" | "failed"
    payload: dict[str, Any] = field(default_factory=dict)
    error: str = ""
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False)


class AgentBus:
    """Coordinates structured handoffs between AION agents and canonical memory."""

    def __init__(self, memory: AionMemory) -> None:
        self.memory = memory

    def send(self, msg: AgentMessage, *, namespace: str = "pipeline", ttl_hours: int = 24) -> None:
        key = f"{msg.task_id}:{msg.stage}:{msg.sender}->{msg.recipient}"
        self.memory.remember(
            tier="handoff",
            namespace=namespace,
            key=key,
            content=f"[{msg.status.upper()}] {msg.sender} -> {msg.recipient} ({msg.stage}): {msg.error or 'handoff payload recorded'}",
            importance=8 if msg.status != "ok" else 6,
            metadata=asdict(msg),
            ttl_hours=ttl_hours,
        )

    def critique_plan(self, plan: EpisodePlan, *, target_min_words: int = 90, target_max_words: int = 180) -> tuple[bool, str]:
        """Deterministic quality & originality gate before rendering video."""
        words = len(plan.full_narration.split())
        if words < target_min_words:
            return False, f"Script too short ({words} words; target {target_min_words}-{target_max_words})."
        if words > target_max_words:
            return False, f"Script too long ({words} words; target {target_min_words}-{target_max_words})."

        # Check for repetitive scene headlines
        headlines = [re.sub(r"\\W+", "", s.headline.lower()) for s in plan.scenes]
        if len(headlines) != len(set(headlines)):
            return False, "Duplicate scene headlines detected; vary visual beats."

        if self.memory.is_topic_covered(plan.topic_slug):
            return False, f"Topic slug '{plan.topic_slug}' already exists in published_topics."

        return True, "Passed quality and originality gate."
