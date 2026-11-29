"""Queue the Account Manager's recurring daily growth task without duplicating it."""
import json
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
TASKS = ROOT / "data" / "tasks.json"
TARGET_ID = 5

def main():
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
