"""Daily queue for the KoalaTV Account Manager and delegated growth-team brain task."""
import json
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
TASKS = ROOT / "data" / "tasks.json"
DAILY_IDS = (5, 34)

def main():
    tasks = json.loads(TASKS.read_text(encoding="utf-8"))
    queued = []
    now = datetime.now(timezone.utc).isoformat()
    for task_id in DAILY_IDS:
        task = next((item for item in tasks if int(item.get("id", -1)) == task_id), None)
        if task is None:
            raise SystemExit(f"Daily growth task #{task_id} missing; refusing to queue partial cycle.")
        if task_id == 5 and (task.get("department") != "youtube" or "youtube_account_manager" not in task.get("assigned_agents", [])):
            raise SystemExit("Task #5 role assignment mismatch.")
        if task_id == 34 and task.get("department") != "marketing":
            raise SystemExit("Task #34 department mismatch.")
        task["status"] = "pending"
        task["daily_cycle_queued_at"] = now
        task.pop("processed_at", None)
        task.pop("report", None)
        queued.append(task_id)
    TASKS.write_text(json.dumps(tasks, indent=2, ensure_ascii=False) + "\\n", encoding="utf-8")
    print("Queued daily AION brain growth cycle: " + ", ".join(f"#{i}" for i in queued))

if __name__ == "__main__":
    main()
