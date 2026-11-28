"""AION scheduled cloud worker: handles the pending queue using OpenRouter free router.
Writes reviewable reports only; never executes commands or edits source files.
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
        tasks = json.load(handle)
    if not isinstance(tasks, list):
        raise ValueError("data/tasks.json must contain a JSON list")
    return tasks


def save_tasks(tasks):
    temp = TASKS.with_suffix(".json.tmp")
    with temp.open("w", encoding="utf-8") as handle:
        json.dump(tasks, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    temp.replace(TASKS)


def make_prompt(task_id, description):
    return f"""AION CLOUD WORKER — TASK #{task_id}

TASK:
{description}

CONTEXT:
Private AION-Agent repository. You have only the task description and general
context; do not claim to inspect repository files, edit code, run tests,
access accounts, upload or publish anything.

DELIVERABLE:
Create concrete Markdown work. For implementation tasks: prioritized plan,
files likely affected, acceptance checks, risks, and next executable step.
For creative tasks: usable draft/content and safety/originality checks.
For broad tasks: milestones and a tangible first deliverable.

SAFETY:
- Never reveal or request secrets/tokens.
- Never recommend enabling paid API use.
- No publishing, uploading, messaging, purchasing, account changes, or shell/code execution.
- Distinguish analysis/proposal from actions actually performed.
- For children's content, prioritize age-appropriate, privacy-safe, accurate, original material.
- Finish with "Human review required" and specific review checks.
"""


def main():
    if not os.getenv("OPENROUTER_API_KEY"):
        raise RuntimeError("Missing OPENROUTER_API_KEY repository secret.")
    if not provider_allowed("openrouter"):
        raise RuntimeError("OpenRouter is blocked by AION free-only policy.")

    tasks = load_tasks()
    pending = sorted(
        (t for t in tasks if t.get("status") == "pending"),
        key=lambda t: int(t.get("id", 0)),
    )
    if not pending:
        print("AION: queue empty; no API request made.")
        return

    REPORTS.mkdir(parents=True, exist_ok=True)
    processed = 0
    for task in pending:
        task_id = int(task["id"])
        description = str(task.get("description", "")).strip()
        if not description:
            print(f"AION: skipping task #{task_id}: empty description")
            continue

        print(f"AION: processing task #{task_id} using OpenRouter free router")
        try:
            result = ask(make_prompt(task_id, description), provider="openrouter", history=[])
            if not result or not result.strip():
                raise RuntimeError("AI returned an empty deliverable")
        except Exception as error:
            print(f"AION: task #{task_id} failed; leaving pending for retry: {error}")
            continue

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
        save_tasks(tasks)  # save each success so a later failure cannot lose it
        processed += 1
        print(f"AION: report saved for task #{task_id}; status=review_required")

    print(f"AION: batch finished. {processed}/{len(pending)} tasks generated reports.")
    print("AION: none marked complete; human review remains required.")


if __name__ == "__main__":
    main()
