"""Queue one weekly music-department assignment; safe to rerun."""
import json
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TASKS = ROOT / "data" / "tasks.json"

DESCRIPTION = (
    "WEEKLY TOP 10 ORIGINAL MUSIC LYRIC-VIDEO TASK. Research the dated Philippines Hot 100 "
    "Top 10 and Billboard Global 200 Top 10 as trend references only. Preserve exact official "
    "chart weeks, ranks, artists, titles and source URLs. Produce 20 distinct song references "
    "across both territories: when a song appears on both lists, keep the first territory's "
    "rank and replace the duplicate in the second list with the next unique ranked entry; "
    "record the duplicate and replacement explicitly. Never alter a verified rank without "
    "recording why the replacement was needed. Do not copy or use chart recordings, lyrics, "
    "samples or commercial compositions. Each KoalaTV release must be an original composition, "
    "original lyrics and a genuine full-length original vocal performance. "
    "music_producer must use a real provider that returns the actual vocal/audio file and "
    "retain provider/model/job provenance, terms and SHA-256. Do not treat Gemini text as audio. "
    "Free-first: if no genuine free vocal provider is configured, record "
    "BLOCKED_NO_GENUINE_VOCAL_PROVIDER and stop that entry; do not create procedural or "
    "instrumental placeholders, template lyrics, synthetic timestamps or demos. "
    "Derive LRC and SRT from the actual original vocal recording, verify exact lyric/audio "
    "synchronization to the vocal performance, and retain timing evidence. Each entry must have "
    "a different ComfyUI-generated song-specific "
    "animated GIF plus original artwork/thumbnail, with prompt/model/job/output evidence and "
    "SHA-256. Never substitute Pillow/procedural stills or a repeated generic GIF. "
    "Only after actual source media passes deterministic checks may music_video_editor use "
    "FFmpeg for the weekly Top 10 lyric-video render: complete song duration, 1920x1080 16:9, "
    "true audio playback, clean/no distorted audio, synchronized lyrics, unique animated "
    "background, readable typography and © KoalaTV 2026 watermark. FFmpeg is not an audio "
    "generator or GIF provider. Verify full decode, FFprobe duration/codecs, audio loudness/"
    "clipping, AV sync, lyric timing, actual GIF frames, thumbnail and video SHA-256. "
    "Require the four independent assigned reviewers (SEO Specialist, Story Editor, Audience "
    "Growth Agent and Child Safety Reviewer) to approve the exact video/audio/LRC/SRT/GIF/"
    "artwork/thumbnail and metadata hashes with distinct reviewer identities, timestamps and "
    "notes. The creator cannot approve their own assets. youtube_account_manager performs "
    "post-upload public-readback review. youtube_publisher must not upload until every real "
    "asset, hash-bound approval, owner authorization and YouTube API/channel preflight passes. "
    "Record genuine YouTube API receipts and public visibility read-back only. No smoke tests, "
    "test uploads, placeholder media, fabricated files, receipts or approvals. Keep every "
    "missing provider, source asset, review or receipt as a specific blocker; never mark a "
    "Gemini response as a completed production deliverable. Follow the active Task #4 owner "
    "scope and memory/KOALATV_AUTONOMOUS_OPERATING_POLICY.md."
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
            "music_video_editor",
            "gemini_monitor",
            "aion_developer_repair",
            "youtube_account_manager",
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
