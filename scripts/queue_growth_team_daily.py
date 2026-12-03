"""Daily queue for the KoalaTV Account Manager and delegated growth-team brain task."""
import json
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
TASKS = ROOT / "data" / "tasks.json"
TARGETS = ROOT / "data" / "growth_campaign_targets.json"
DAILY_IDS = (5, 34)

def main():
    scope_path = ROOT / "data" / "active_task_scope.json"
    try:
        scope = json.loads(scope_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        scope = {}
    allowed_departments = set(scope.get("active_departments", []))
    allowed_ids = {int(value) for value in scope.get("allowed_task_ids", [])}
    if scope.get("pause_all_other_departments") and not (
        "youtube" in allowed_departments or "marketing" in allowed_departments
        or DAILY_IDS[0] in allowed_ids or DAILY_IDS[1] in allowed_ids
    ):
        print("Growth queue paused by owner scope: only weekly Top 10 music lyric-video work is active; no growth tasks were re-queued.")
        return
    tasks = json.loads(TASKS.read_text(encoding="utf-8"))
    targets = json.loads(TARGETS.read_text(encoding="utf-8"))
    campaign = targets.get("campaign", {})
    execution = targets.get("execution_targets", {})
    daily_targets = execution.get("daily", {})
    weekly_targets = execution.get("weekly", {})
    if campaign.get("target") != 15000 or campaign.get("average_daily_pace") != 500:
        raise SystemExit("Growth campaign target mismatch: expected 15,000 views / 30 days / 500 per day.")
    if daily_targets.get("qualified_partner_prospects") != 5 or daily_targets.get("individualized_outreach_drafts") != 3:
        raise SystemExit("Outreach daily execution floor is missing or changed.")
    if daily_targets.get("youtube_collaboration_handoffs") != 3:
        raise SystemExit("Daily YouTube Studio collaboration handoff target is missing.")
    if weekly_targets.get("accepted_external_promotion_placements_target") != 1:
        raise SystemExit("Weekly accepted-promotion outcome target is missing.")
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
    TASKS.write_text(json.dumps(tasks, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("Queued daily AION brain growth cycle: " + ", ".join(f"#{i}" for i in queued))

if __name__ == "__main__":
    main()
