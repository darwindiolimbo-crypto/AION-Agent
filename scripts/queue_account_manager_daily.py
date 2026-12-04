"""Queue the Account Manager's recurring daily growth task without duplicating it."""
import json
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
TASKS = ROOT / "data" / "tasks.json"
TARGET_ID = 5

def main():
    scope_path = ROOT / "data" / "active_task_scope.json"
    try:
        scope = json.loads(scope_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit("Task #5 queue blocked: cannot verify active owner scope.") from exc
    if not isinstance(scope, dict) or "pause_all_other_departments" not in scope:
        raise SystemExit("Task #5 queue blocked: active owner scope is invalid.")
    if scope.get("pause_all_other_departments") is True:
        print("Task #5 remains paused by the strict weekly Top 10 owner scope; no queue state was changed.")
        return

    tasks = json.loads(TASKS.read_text(encoding="utf-8"))
    task = next((t for t in tasks if int(t.get("id", -1)) == TARGET_ID), None)
    if task is None:
        raise SystemExit("Task #5 missing: Account Manager campaign is not configured.")
    if task.get("department") != "youtube" or "youtube_account_manager" not in task.get("assigned_agents", []):
        raise SystemExit("Task #5 assignment mismatch; refusing to queue.")
    task["status"] = "pending"
    task["daily_cycle_queued_at"] = datetime.now(timezone.utc).isoformat()
    task.pop("processed_at", None)
    task.pop("report", None)
    TASKS.write_text(json.dumps(tasks, indent=2, ensure_ascii=False) + chr(10), encoding="utf-8")
    print("Queued recurring Account Manager Task #5 for today's reviewable report.")

if __name__ == "__main__":
    main()
