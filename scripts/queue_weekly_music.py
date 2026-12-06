"""Queue one weekly music-department assignment; safe to rerun."""
import json
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TASKS = ROOT / "data" / "tasks.json"

DESCRIPTION = (
    "WEEKLY TOP 10 CHART LYRIC-VIDEO TASK. Research the dated Philippines Hot 100 "
    "Top 10 and Billboard Global 200 Top 10; preserve exact chart weeks, ranks, artists, "
    "titles and official source URLs. Deduplicate cross-territory repeats using the next "
    "eligible rank and record each replacement. For every track, find a lawful direct "
    "full-track MP3 download and independently verify permission for downloading, "
    "reproduction, synchronization, YouTube publication, monetization and territory. "
    "Never rip YouTube/Spotify/streaming audio, bypass DRM, use previews or guess URLs. "
    "Find lyrics from an authorized internet source and independently verify lyric-text "
    "reproduction/synchronization rights. Missing permission means BLOCKED_AUDIO_SOURCE "
    "or BLOCKED_LYRICS_RIGHTS; continue other eligible entries. Never compose, synthesize, "
    "generate or modify audio. Align every licensed lyric line to the actual MP3 vocals and "
    "produce LRC plus SRT with genuine audio-derived timestamps; never invent lyrics or "
    "evenly space cues. Create one unique still JPG per track in the free Gemini Apps "
    "image generator, with a scene clearly related to the exact song title/theme. The owner "
    "generates and saves each JPG in free Gemini Apps; AION runs scripts/aion_gemini_jpg_handoff.py to watch Downloads, import, verify, hash and register each image automatically. No per-track registration command. Do not "
    "call the Gemini image API, enable billing or use another image backend; if free Gemini "
    "Apps quota is unavailable, mark BLOCKED_GEMINI_APPS_QUOTA. Render the full authorized "
    "MP3 + timed LRC/SRT + still JPG as a complete 1920x1080 16:9 MP4 using FFmpeg/FFprobe "
    "in Android Termux. No GIF stage, audio generation, audio looping/stretching, demo media "
    "or smoke tests. Verify full decode, source duration, audio integrity/clipping, AV sync, "
    "lyric timing, JPG and video hashes. Require four independent reviewers to approve the "
    "exact video/audio/LRC/SRT/JPG/thumbnail/metadata hashes. Publisher must not upload "
    "until rights, QA, owner authorization, reviews and YouTube preflight pass. Preserve "
    "genuine API receipts and public visibility read-back only. Follow Task #4 scope and "
    "memory/KOALATV_AUTONOMOUS_OPERATING_POLICY.md."
)


def main():
    now = datetime.now(timezone.utc)
    iso = now.isocalendar()
    week_key = f"{iso.year}-W{iso.week:02d}"
    tasks = json.loads(TASKS.read_text(encoding="utf-8"))
    if not isinstance(tasks, list):
        raise ValueError("data/tasks.json must contain a JSON list")

    scope_path = ROOT / "data" / "active_task_scope.json"
    try:
        active_scope = json.loads(scope_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError("Cannot verify active_task_scope.json; refusing to create weekly work.") from exc
    if not isinstance(active_scope, dict) or "pause_all_other_departments" not in active_scope:
        raise RuntimeError("active_task_scope.json is invalid; refusing to create weekly work.")
    if isinstance(active_scope, dict) and active_scope.get("pause_all_other_departments") is True:
        print(json.dumps({
            "status": "NO_NEW_WEEKLY_TASK_OWNER_FOCUS_LOCK",
            "allowed_task_ids": active_scope.get("allowed_task_ids", []),
            "created": [],
            "reason": "Strict owner focus allows only existing task IDs; do not create a new weekly_music task until the owner changes active_task_scope.json.",
        }, indent=2))
        return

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
            "music_producer",
            "lyric_video_producer",
            "lyrics_source_agent",
            "lyrics_audio_sync_agent",
            "lyrics_scrutiny_agent",
            "music_video_editor",
            "gemini_monitor",
            "aion_developer_repair",
            "youtube_account_manager",
            "youtube_copyright_guardian",
            "youtube_publisher",
            "seo_specialist",
            "story_editor",
            "audience_growth_agent",
            "child_safety_reviewer",
            "task_completion_auditor",
        ],
        "cadence": "weekly",
        "not_before": not_before,
        "schedule": (
            "Monday 08:30 Asia/Manila (UTC+8): queue the assignment. "
            "Monday 09:30 Asia/Manila (UTC+8): run the dedicated FFmpeg chart renderer. "
            "The renderer processes entries with complete authorized production media; rights remain a separate mandatory release/upload gate."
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
