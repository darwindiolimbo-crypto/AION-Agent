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
    "publisher, rank, artist, title and source URL. Fill each list with ten unique tracks. "
    "If a track appears in both lists, keep it in its higher-ranked list and replace the "
    "duplicate in the other list with the next eligible chart-ranked track; never count "
    "the same recording twice. Preserve source rank and replacement reason. "
    "Search for lyrics only at official artist, publisher, label or licensed lyric sources; "
    "record source URLs, but do not copy full copyrighted lyrics into reports or assets. "
    "A public lyric page is not a synchronization license. Rights Clearance must verify "
    "written permission for BOTH master recording and composition/lyrics synchronization, "
    "YouTube territory, term and monetization scope. Credits, streaming subscriptions or "
    "attribution do not replace permission. Block every uncleared track and move to the "
    "next unique chart entry; never publish an unauthorized lyric video. "
    "WEEKLY OUTPUT TARGET: prepare 20 distinct lyric videos per ISO week (10 Philippines + "
    "10 global), not merely 20 concepts. Use only rights-holder/user-supplied audio, LRC "
    "timed lyrics, artwork and written evidence stored under "
    "production/music_lyric_videos/assets/. The free FFmpeg/Pillow renderer in "
    "scripts/music_lyric_video_pipeline.py creates portrait MP4s, thumbnails and a "
    "Publisher handoff package. Do not use an AI video generator, paid editor, downloaded "
    "commercial audio or unlicensed lyrics. Populate production/music_lyric_videos/"
    "weekly_manifest.json with exactly 10 ranked unique tracks per chart, complete source "
    "URLs, audio/lyrics/artwork paths and separate master + composition synchronization "
    "permission records. Build Clipchamp edit packages only for entries that pass all checks; never render locally. If any "
    "asset or permission is missing, mark that track BLOCKED and report the exact count; "
    "never claim 20 renders unless 20 MP4s pass FFprobe. Hand rendered assets only to "
    "youtube_publisher for independent approval; music agents never upload or publish. "
    "Report research, rights, Clipchamp package, actual export, Publisher review and upload as separate verified stages."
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
        "schedule": "Monday 08:30 Asia/Manila assignment; 09:00 Clipchamp package build; Account Manager and Publisher review via hourly cloud worker.",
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
