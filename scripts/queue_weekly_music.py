"""Queue one weekly music-department assignment; safe to rerun."""
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TASKS = ROOT / "data" / "tasks.json"

DESCRIPTION = (
    "WEEKLY MUSIC LYRIC VIDEO PIPELINE — Research the current Philippines Top 10 "
    "and Global Top 10 separately. For every song provide chart rank, chart publisher, "
    "chart week/date, and a source URL that can be independently verified. Never invent "
    "or infer chart entries. If current sources cannot be accessed or verified, mark chart "
    "research BLOCKED and list the missing source evidence. For each candidate, "
    "music_rights_clearance must request/record written authorization for BOTH master "
    "recording and composition/lyrics synchronization, YouTube territory, term, and "
    "monetization scope. Give credits exactly as required by rights holders; credits do "
    "not replace permission. Mark uncleared tracks BLOCKED. lyric_video_producer may "
    "create timed lyric-video concepts, visual prompts, edit plans, captions and thumbnail "
    "briefs only for rights-cleared tracks or documented original/public-domain material. "
    "Never copy full copyrighted lyrics or use commercial audio without permission. "
    "Prepare source sheets, rights ledger, cleared/blocked lists, production packages and "
    "handoff manifest. Hand approved assets and metadata to the existing youtube_publisher "
    "only; youtube_account_manager retains channel management, comments, moderation and "
    "analytics. Music agents must never upload or publish. Report honestly: this worker "
    "creates reviewable text deliverables only; never claim rendered MP4s, obtained "
    "licenses, or uploads without evidence."
)


def main():
    now = datetime.now(timezone.utc)
    iso = now.isocalendar()
    week_key = f"{iso.year}-W{iso.week:02d}"
    tasks = json.loads(TASKS.read_text(encoding="utf-8"))
    if not isinstance(tasks, list):
        raise ValueError("data/tasks.json must contain a JSON list")

    for task in tasks:
        if task.get("department") == "weekly_music" and task.get("week_key") == week_key:
            print(f"Weekly music task already queued: #{task.get('id')} ({week_key})")
            return

    next_id = max((int(task.get("id", 0)) for task in tasks), default=0) + 1
    tasks.append({
        "id": next_id,
        "department": "weekly_music",
        "assigned_agents": [
            "music_chart_researcher",
            "music_rights_clearance",
            "lyric_video_producer",
        ],
        "cadence": "weekly",
        "week_key": week_key,
        "description": DESCRIPTION,
        "status": "pending",
        "created": now.isoformat().replace("+00:00", "Z"),
    })
    temp = TASKS.with_suffix(".json.tmp")
    temp.write_text(json.dumps(tasks, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temp.replace(TASKS)
    print(f"Queued weekly music department task #{next_id} for {week_key}")


if __name__ == "__main__":
    main()
