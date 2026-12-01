"""Queue one weekly music-department assignment; safe to rerun."""
import json
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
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
    "The dedicated GitHub Actions renderer is .github/workflows/weekly-music-render.yml; "
    "it runs scripts/music_lyric_video_pipeline.py --render with FFmpeg on a free cloud runner. "
    "The producer must discover and retrieve audio, lawful lyrics/captions and artwork, "
    "then place verified assets and exact checksums under production/music_lyric_videos/assets "
    "and update production/music_lyric_videos/weekly_manifest.json. The manifest validator "
    "requires written master and composition/lyrics permission evidence, YouTube sync, "
    "derivative edits, monetization, territory and unexpired term. The renderer creates "
    "landscape 1920x1080 MP4s, 1280x720 thumbnails, animated FFmpeg backgrounds, visible "
    "© KoalaTV 2026, FFprobe/FFmpeg QA and SHA-256 evidence. The workflow never uploads. "
    "The existing Publisher may act only after all four independent hash-bound approvals "
    "and YouTube OAuth/API/channel eligibility pass. Keep Task #4 pending until real chart "
    "entries, rights evidence, source assets, MP4s and Publisher release receipts exist. "
    "Report each stage and blocker separately."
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
    local_tz = ZoneInfo("Asia/Manila")
    local_now = now.astimezone(local_tz)
    monday = local_now.date() - timedelta(days=local_now.weekday())
    not_before = datetime(monday.year, monday.month, monday.day, 8, 30, tzinfo=local_tz).isoformat()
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
        "not_before": not_before,
        "schedule": (
            "Monday 08:30 Asia/Manila (UTC+8): queue the assignment. "
            "Monday 09:30 Asia/Manila (UTC+8): run the dedicated FFmpeg chart renderer. "
            "The renderer processes only entries that pass independent rights and asset validation."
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
