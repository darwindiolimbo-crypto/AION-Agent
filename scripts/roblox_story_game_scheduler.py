#!/usr/bin/env python3
"""Idempotently materialize one Roblox episode task for a scheduled Manila slot."""
from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
TZ = ZoneInfo("Asia/Manila")
TASKS_PATH = ROOT / "data" / "tasks.json"
SCOPE_PATH = ROOT / "data" / "active_task_scope.json"
TEMPLATE_PATH = ROOT / "data" / "task_state" / "task_42.json"
SCHEDULE_PATH = ROOT / "production" / "roblox_story_game" / "episode_schedule.json"


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(path)


def main():
    now = datetime.now(TZ)
    slot_number = int(os.getenv("AION_EPISODE_SLOT", "0"))
    if slot_number not in (1, 2):
        raise SystemExit("AION_EPISODE_SLOT must be 1 or 2")
    schedule = read_json(SCHEDULE_PATH)
    slots = schedule.get("slots", [])
    slot = next((item for item in slots if int(item.get("sequence", 0)) == slot_number), None)
    if not slot:
        raise SystemExit(f"No configured schedule slot for episode {slot_number}")
    slot_time = str(slot.get("local_time", ""))
    if not slot_time:
        raise SystemExit("Episode slot has no explicit local_time")
    date_key = now.strftime("%Y-%m-%d")
    episode_id = f"{date_key}-episode-{slot_number}"
    idempotency_key = f"{date_key}/{slot.get('slot')}"
    task_id = int(date_key.replace("-", "") + str(slot_number))

    tasks = read_json(TASKS_PATH)
    if not isinstance(tasks, list):
        raise SystemExit("data/tasks.json must contain a list")
    template = read_json(TEMPLATE_PATH)
    existing = next((item for item in tasks if item.get("idempotency_key") == idempotency_key), None)
    if existing is None:
        existing = next((item for item in tasks if int(item.get("id", 0) or 0) == task_id), None)
    if existing is None:
        description = (
            str(template.get("description", "")).strip()
            + f"\n\nEPISODE SLOT EXECUTION: Create episode {episode_id} for {date_key}, "
            + f"slot {slot_number} at {slot_time} Asia/Manila. Use isolated episode-specific "
            + "assets, state, logs, hashes and review evidence. Do not reuse another episode's "
            + "assets or mark this slot complete without the actual final video file and QA evidence."
        )
        existing = {
            "id": task_id,
            "episode_id": episode_id,
            "episode_date": date_key,
            "episode_slot": slot.get("slot"),
            "idempotency_key": idempotency_key,
            "department": "roblox_story_game",
            "title": f"KoalaTV Roblox Story Game — {date_key} Episode {slot_number}",
            "priority": "P0",
            "status": "pending",
            "assigned_agents": list(template.get("assigned_agents", [])),
            "schedule": f"{slot.get('slot')} at {slot_time} Asia/Manila",
            "cadence": "daily",
            "timezone": "Asia/Manila",
            "created": now.isoformat(),
            "updated": now.isoformat(),
            "agent_statuses": {},
            "agent_cycle_complete": False,
            "production_complete": False,
            "production_root": f"production/roblox_story_game/{episode_id}",
            "evidence_root": f"reports/roblox_story_game/{episode_id}",
            "description": description,
            "parent_task_id": 42,
            "episode_sequence": slot_number,
            "next_action": "Dispatch all assigned episode specialists, then capture/render and verify actual complete episode footage."
        }
        tasks.append(existing)
    else:
        if existing.get("status") in {"pending", "failed"}:
            existing["updated"] = now.isoformat()
        existing["idempotency_key"] = idempotency_key
        existing["episode_id"] = episode_id
        existing["episode_slot"] = slot.get("slot")

    scope = read_json(SCOPE_PATH)
    allowed = {int(value) for value in scope.get("allowed_task_ids", [])}
    allowed.add(42)
    allowed.add(task_id)
    scope["allowed_task_ids"] = sorted(allowed)
    scope["active_departments"] = ["roblox_story_game"]
    scope["pause_all_other_departments"] = True
    scope["last_materialized_episode"] = {
        "episode_id": episode_id,
        "task_id": task_id,
        "slot": slot.get("slot"),
        "materialized_at": now.isoformat(),
    }
    write_json(TASKS_PATH, tasks)
    write_json(SCOPE_PATH, scope)
    state_path = ROOT / "data" / "task_state" / f"task_{task_id}.json"
    write_json(state_path, existing)
    output = os.getenv("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as handle:
            handle.write(f"task_id={task_id}\n")
            handle.write(f"episode_id={episode_id}\n")
    print(json.dumps({
        "episode_id": episode_id,
        "task_id": task_id,
        "slot": slot.get("slot"),
        "scheduled_local_time": slot_time,
        "status": existing.get("status"),
        "idempotent_reuse": existing.get("created") != now.isoformat(),
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
