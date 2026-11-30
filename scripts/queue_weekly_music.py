"""Queue one weekly music-department assignment; safe to rerun."""
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TASKS = ROOT / "data" / "tasks.json"

DESCRIPTION = (
    "WEEKLY MUSIC DEPARTMENT ASSIGNMENT — Research exactly two dated chart lists: "
    "Philippines Top 10 and international/global Top 10. Preferred primary sources: "
    "Billboard Philippines Top Philippine Songs or the Official Philippines Chart "
    "(PRM/IFPI); international source: Billboard Global 200. Record chart week/date, "
    "publisher, rank, artist, title and source URL. Deduplicate overlaps and replace "
    "them with the next eligible ranked entry; never invent chart data. "
    "For each candidate, verify master-recording and composition/lyrics rights separately. "
    "Accept only verifiable public-domain, CC0, CC BY or CC BY-SA assets whose exact terms "
    "permit YouTube synchronization, edits and commercial monetization in the intended "
    "territories. Preserve license URLs, attribution requirements and file checksums. "
    "Skip candidates without sufficient evidence; chart position, public lyrics and "
    "streaming access are not permission. Find lawful audio, lyrics/captions and artwork "
    "without asking the user to supply them. Generate timed LRC/SRT from lawful captions "
    "or local ASR/forced alignment; review transcript and timing quality. "
    "IMPORTANT CURRENT IMPLEMENTATION LIMIT: this scheduled workflow only queues this "
    "assignment. The separate weekly 09:00 UTC+8 Actions workflow currently renders the "
    "Auld Lang Syne CC0 smoke test only; it does NOT research or render the 20 chart videos. "
    "Do not mark chart research, rights clearance, rendering or publishing complete until "
    "each stage has verifiable output. A future chart-production workflow must render "
    "vertical 1080x1920 MP4s, create original thumbnails, apply visible © KoalaTV 2026, "
    "validate streams/dimensions/duration/transcript/watermark, and preserve provenance. "
    "Publisher may upload only after all rights and quality gates pass and YouTube OAuth, "
    "API eligibility and channel permissions are configured. Report every stage separately."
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
            "youtube_account_manager",
            "youtube_publisher",
        ],
        "cadence": "weekly",
        "schedule": (
            "Monday 08:30 Asia/Manila (UTC+8): queue the assignment. "
            "Monday 09:00 Asia/Manila (UTC+8): run the CC0 Auld Lang Syne smoke test. "
            "This is not yet the automated Top 10 chart-production schedule."
        ),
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
