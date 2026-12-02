"""Queue one weekly music-department assignment; safe to rerun."""
import json
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TASKS = ROOT / "data" / "tasks.json"

DESCRIPTION = (
    "WEEKLY MUSIC DEPARTMENT ASSIGNMENT — Research exactly two dated chart lists: "
    "Philippines Top 10 and Billboard Global 200 Top 10. Record the exact chart week, "
    "publisher, territory, rank, artist, title and official source URL. Deduplicate the "
    "same recording across charts and replace overlaps only with the next distinct "
    "officially verified rank; never invent chart data. "
    "For every chart entry, research the exact master recording, composition and lyrics "
    "rights independently. Keep NOT_ASSESSED distinct from DENIED. Do not publish or "
    "upload until all required written rights and YouTube synchronization permissions "
    "are verified for the exact use, territory, term and monetization. "
    "The Lyric Video Producer MUST use Gemini's separately configured image/video-generation "
    "capability to create one unique original animated GIF background for EACH individual "
    "song/video. AION's current Gemini reasoning endpoint is text-only and cannot return GIF "
    "bytes; if no actual Gemini media endpoint is configured, record "
    "FREE_COMFYUI_BACKGROUND_GENERATION_NOT_CONFIGURED. The Gemini-authored prompt and ComfyUI-generated background must visually match that "
    "song's verified genre, mood, lyrical themes, tempo/energy and chart metadata; never "
    "reuse a generic GIF, random image, stock visual, album cover, artist likeness or "
    "music-video frame. Prompt Gemini with the exact artist/title/chart data, verified "
    "mood/themes, visual concept, palette, motion direction, seamless loop and 16:9-safe "
    "lyric-safe composition. Use the free ComfyUI server and open-source model to produce the actual animated GIF file. If Gemini cannot "
    "directly return GIF, ask it for a coherent sequence of original frames and assemble "
    "those frames into a real looping GIF with available media tooling. Never rename a "
    "still image as GIF or claim an asset exists before the file is downloaded and checked. "
    "Save each GIF under production/music_lyric_videos/assets/ and record its exact path, "
    "actual Gemini model/provider, generation timestamp, full prompt, visual-relevance "
    "explanation, response/artifact evidence reference, frame count and actual SHA-256 in "
    "the entry's background_generation manifest object. Verify GIF format, multiple "
    "frames, all-frame decode, animation duration, 16:9 composition and song-specific "
    "visual relevance. "
    "The producer must discover and retrieve audio, timed lyrics/captions and one ComfyUI/open-model animated GIF per track, with its visual prompt authored by Gemini free text; use only authorized audio. Generate timed "
    "LRC/SRT and validate them against the exact audio. Update the weekly manifest with "
    "real asset paths and evidence. The offline FFmpeg renderer on GitHub-hosted Actions "
    "must use the actual animated GIF as a looping video background and combine it with "
    "the exact authorized audio, synchronized lyrics and verified artist/title/chart "
    "metadata, visible © KoalaTV 2026 watermark, and create 1920x1080 MP4 plus thumbnail. "
    "Run full decode, FFprobe, AV-sync, lyric-timing, frame-sample and SHA-256 QA. "
    "A missing GIF is a per-track visual-asset blocker; continue other independent tracks. "
    "Do not fabricate Gemini calls, generated files, audio, lyrics, approvals or MP4s. "
    "Do not create smoke tests, placeholder videos or non-chart substitute releases. "
    "Keep rights, technical QA, human review and YouTube publication as separate stages. "
    "Only Publisher may upload after all independent hash-bound approvals and YouTube "
    "OAuth/API/channel eligibility pass; verify the returned video ID and public/read-back "
    "status. Keep Task #4 pending until the actual chart deliverables and release receipts "
    "are proven. Follow memory/KOALATV_MUSIC_VIDEO_BACKGROUND_STANDARD.md."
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
