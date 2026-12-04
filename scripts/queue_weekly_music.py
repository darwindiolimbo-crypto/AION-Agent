"""Queue one weekly music-department assignment; safe to rerun."""
import json
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TASKS = ROOT / "data" / "tasks.json"

DESCRIPTION = (
    "WEEKLY MUSIC DEPARTMENT ASSIGNMENT — Research exactly two dated chart lists: "
    "Philippines Top 10 and Billboard Global 200 Top 10. Record exact chart week, "
    "publisher, territory, rank, artist, title and official source URL. Preserve a "
    "song's placement on both territory charts; deduplicate only within each territory. "
    "Never invent chart data or replace an official chart rank with a guess. "
    "For every chart entry, research the exact master recording, composition and lyrics "
    "rights independently. Keep NOT_ASSESSED distinct from DENIED. Do not publish or "
    "upload until all required written rights and YouTube synchronization permissions "
    "are verified for the exact use, territory, term and monetization. "
    "FREE-ONLY VISUAL PIPELINE: Gemini's free-tier text API writes a distinct, "
    "evidence-grounded visual prompt for each song. ComfyUI with open-source models "
    "generates the actual unique animated GIF. Gemini is prompt_provider; ComfyUI is "
    "provider. Never call paid image/video APIs, enable billing, or fall back to paid "
    "models. If the free Gemini quota or ComfyUI endpoint/model/workflow is unavailable, "
    "record FREE_COMFYUI_BACKGROUND_GENERATION_NOT_CONFIGURED and continue other tracks. "
    "The prompt and GIF must match verified genre, mood, lyrical themes, tempo/energy "
    "and chart metadata; unknown details remain unknown. Never reuse a generic GIF, "
    "random image, stock visual, album cover, artist likeness or music-video frame. "
    "Use a seamless 16:9 lyric-safe composition with no embedded text, logos or watermark. "
    "Save each actual GIF under production/music_lyric_videos/assets/ and record its "
    "path, ComfyUI model, Gemini prompt model, full prompt, visual relevance, generation "
    "timestamp, prompt and ComfyUI evidence references, frame count and actual SHA-256. "
    "Verify GIF format, multiple frames, full-frame decode, duration, landscape ratio "
    "and song-specific relevance. "
    "The producer must must discover and retrieve audio and timed lyrics/captions; use only authorized audio. "
    "Generate timed LRC/SRT and validate them against the exact audio. Update the weekly "
    "manifest with real asset paths and evidence. The offline FFmpeg renderer on "
    "GitHub-hosted Actions must use the actual animated GIF as a looping background "
    "and combine it with exact authorized audio, synchronized lyrics, verified metadata "
    "and visible © KoalaTV 2026 watermark, then create 1920x1080 MP4 plus thumbnail. "
    "Run full decode, FFprobe, AV-sync, lyric-timing, frame-sample and SHA-256 QA. "
    "A missing GIF is a per-track visual-asset blocker; continue other independent tracks. "
    "Do not fabricate Gemini calls, generated files, audio, lyrics, approvals or MP4s. "
    "Do not create smoke tests, placeholder videos or non-chart substitute releases. "
    "Keep rights, technical QA, human review and YouTube publication as separate stages. "
    "Only Publisher may upload after all independent hash-bound approvals and YouTube "
    "OAuth/API/channel eligibility pass; verify the returned video ID and public/read-back "
    "status. Keep Task #4 pending until actual chart deliverables and release receipts "
    "are proven. Follow memory/KOALATV_MUSIC_VIDEO_BACKGROUND_STANDARD.md."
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
