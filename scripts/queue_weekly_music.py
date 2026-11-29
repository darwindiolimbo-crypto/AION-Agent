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
    "NO AI VIDEO GENERATOR: use a free browser-based editor, preferring Microsoft Clipchamp "
    "free tier at https://app.clipchamp.com/, with personal/cleared assets only; avoid "
    "premium stock, paid features and paid exports. Build a lyric timeline, background, "
    "typography, transitions and audio sync only for rights-cleared lyrics/audio. If the "
    "online editor cannot be automated or a free feature is unavailable, report the exact "
    "limitation and prepare an editable timeline/asset handoff; do not claim a rendered "
    "video. Never switch to a paid service or AI video generator. For cleared songs, create "
    "background artwork, line/word timestamps, audio alignment, opening/closing cards, "
    "thumbnail, captions and metadata. Verify lyric timing against licensed audio before "
    "handoff. Prepare 10+10 chart sheets, duplicate audit, lyrics source links, rights "
    "ledger, cleared/blocked lists and production manifest. Hand approved assets only to "
    "youtube_publisher; youtube_account_manager retains channel management, comments, "
    "moderation and analytics. Music agents never upload or publish. Report research, "
    "permissions, editor project, render and upload as separate verified stages."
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
