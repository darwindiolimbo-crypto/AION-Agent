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
    "WEEKLY OUTPUT TARGET: prepare 20 distinct lyric-video projects per ISO week "
    "(10 Philippines + 10 global), not merely 20 concepts. Use only rights-holder/user-supplied "
    "audio, timed LRC lyrics, artwork and written evidence stored under "
    "production/music_lyric_videos/assets/. Use Microsoft Clipchamp free online editor only "
    "(https://app.clipchamp.com/); never use FFmpeg, a local editor, an AI video generator, "
    "paid editor features, premium stock or paid exports. Prepare Clipchamp-ready packages "
    "with a timeline CSV, timed lyric sheet, asset map, edit brief, thumbnail brief and visible "
    "© KoalaTV 2026 watermark. If an authorized signed-in Clipchamp browser session is not "
    "available, mark actual editing/export BLOCKED and do not claim an MP4 exists. Populate "
    "production/music_lyric_videos/weekly_manifest.json with ten ranked unique tracks per chart, "
    "complete source URLs, asset paths and separate master + composition synchronization "
    "permission records. Only package entries that pass all rights and asset checks. The "
    "youtube_account_manager coordinates weekly releases and prepares promotion drafts only "
    "after Publisher verifies an upload. The youtube_publisher independently reviews rights, "
    "the actual Clipchamp export, watermark, metadata and approval records; Publisher alone "
    "may upload after all release gates pass. Music agents and Account Manager never upload. "
    "Report research, rights, edit package, actual export, Publisher review and upload as "
    "separate verified stages."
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
