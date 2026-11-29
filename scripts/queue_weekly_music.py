"""Queue one weekly music-department assignment; safe to rerun."""
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TASKS = ROOT / "data" / "tasks.json"

DESCRIPTION = (
    "WEEKLY MUSIC LYRIC VIDEO PIPELINE — Research exactly two dated chart lists: "
    "Philippines Top 10 and international/global Top 10. Preferred primary sources: "
    "Billboard Philippines Top Philippine Songs or the Official Philippines Chart "
    "(PRM/IFPI); international source: Billboard Global 200. Record chart week/date, "
    "publisher, rank, artist, title and source URL. Deduplicate across lists and replace "
    "overlaps with the next eligible ranked entry; never invent chart data. "
    "The music agents—not the user—must discover and retrieve audio, lawful lyrics/captions "
    "and artwork. Accept only verifiable public-domain, CC0, CC BY or CC BY-SA sources "
    "whose exact terms permit YouTube synchronization, edits and commercial monetization "
    "in the target territories. Verify master and composition rights separately, preserve "
    "source/license URLs and checksums, and skip incompatible tracks. Never treat chart "
    "position, a public lyric page or streaming access as permission. Generate timed LRC/SRT "
    "from lawful captions or local ASR/forced alignment. Render landscape 1920x1080 MP4s "
    "on free GitHub-hosted cloud runners, add visible © KoalaTV 2026 throughout and create "
    "original thumbnails. Do not use Clipchamp or require the user's device, browser, files "
    "or manual editing. Validate transcript quality, audio/video streams, dimensions, "
    "duration, watermark and thumbnail. The first autonomous test is Auld Lang Syne using "
    "a CC0 recording and public-domain composition; it is a pipeline test, not a chart entry. "
    "Publisher may upload only after all rights/quality gates pass and YouTube OAuth/API/"
    "channel eligibility are configured; otherwise report the exact blocker. Account Manager "
    "coordinates releases and promotion drafts after verified uploads. Report research, "
    "rights, render, Publisher review, upload and public visibility as separate verified stages."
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
        "schedule": "Monday 08:30 Asia/Manila assignment; 09:00 autonomous cloud source acquisition, transcription, rendering and validation; Publisher review follows the validated MP4.",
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
