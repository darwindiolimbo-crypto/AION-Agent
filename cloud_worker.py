"""AION scheduled cloud worker.

Processes one pending task per run using the OpenRouter free router.
Generated work is saved for human review; it is never treated as completed
or used to publish, purchase, execute shell commands, or modify source code.
"""
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from modules.brain.router import ask, provider_allowed

ROOT = Path(__file__).resolve().parent
TASKS = ROOT / "data" / "tasks.json"
REPORTS = ROOT / "reports"


def load_tasks():
    with TASKS.open(encoding="utf-8") as handle:
        value = json.load(handle)
    if not isinstance(value, list):
        raise ValueError("data/tasks.json must contain a JSON list")
    return value


def save_tasks(tasks):
    temp = TASKS.with_suffix(".json.tmp")
    with temp.open("w", encoding="utf-8") as handle:
        json.dump(tasks, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    temp.replace(TASKS)


def main():
    if not os.getenv("OPENROUTER_API_KEY"):
        raise RuntimeError(
            "Missing OPENROUTER_API_KEY repository secret. "
            "Add it under Settings > Secrets and variables > Actions."
        )
    if not provider_allowed("openrouter"):
        raise RuntimeError("OpenRouter is blocked by AION's free-only policy.")

    tasks = load_tasks()
    pending = [
        task for task in tasks
        if task.get("status") == "pending"
    ]
    if not pending:
        print("AION: no pending tasks. No AI request made.")
        return

    task = sorted(pending, key=lambda item: int(item.get("id", 0)))[0]
    task_id = int(task["id"])
    description = str(task.get("description", "")).strip()
    if not description:
        raise ValueError(f"Task #{task_id} has an empty description")

    prompt = f"""AION CLOUD WORKER — TASK #{task_id}

TASK:
{description}

REPOSITORY CONTEXT:
You are running in the private AION-Agent repository. You may use the task
description and the supplied repository context only. Do not claim to have
edited files, run tests, accessed accounts, uploaded or published anything.

DELIVERABLE:
Produce useful, concrete work in Markdown. For implementation tasks, provide
a prioritized implementation plan, exact files likely needing changes,
acceptance checks, and risks. For creative tasks, provide the requested
draft/material with safety and originality checks. For broad missions, break
the work into milestones and identify the first actionable deliverable.

SAFETY:
- Never request, reveal, or reproduce secrets or tokens.
- Do not recommend enabling paid API use.
- Do not publish, upload, send messages, purchase, or perform account changes.
- Clearly distinguish completed analysis from proposed actions.
- End with a short section titled "Human review required".
"""

    print(f"AION: processing task #{task_id} with OpenRouter free router")
    result = ask(prompt, provider="openrouter", history=[])
    if not result.strip():
        raise RuntimeError("OpenRouter returned an empty task result")

    REPORTS.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)
    stamp = now.strftime("%Y%m%dT%H%M%SZ")
    report_path = REPORTS / f"task_{task_id}_{stamp}.md"
    report_path.write_text(
        f"# AION Task #{task_id}\n\n"
        f"**Task:** {description}\n\n"
        f"**Generated:** {now.isoformat()}\n\n"
        f"**Status:** Review required — AI-generated deliverable, not execution proof.\n\n"
        f"---\n\n{result.strip()}\n",
        encoding="utf-8",
    )

    task["status"] = "review_required"
    task["processed_at"] = now.isoformat()
    task["report"] = str(report_path.relative_to(ROOT))
    save_tasks(tasks)

    print(f"AION: saved {report_path.relative_to(ROOT)}")
    print(f"AION: task #{task_id} moved to review_required, not completed")


if __name__ == "__main__":
    main()
