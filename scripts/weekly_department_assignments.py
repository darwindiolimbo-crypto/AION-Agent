"""Idempotently assign a full week of KoalaTV, account-growth, and music work."""
from __future__ import annotations
import json
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
TASKS = ROOT / "data" / "tasks.json"
STORY_HISTORY = ROOT / "production" / "koalatv" / "story_history.json"
TZ = ZoneInfo("Asia/Manila")


def main():
    now = datetime.now(TZ)
    monday = now.date() - timedelta(days=now.weekday())
    week_key = monday.strftime("%G-W%V")
    tasks = json.loads(TASKS.read_text(encoding="utf-8")) if TASKS.exists() else []
    scope_path = ROOT / "data" / "active_task_scope.json"
    try:
        active_scope = json.loads(scope_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError("Cannot verify active_task_scope.json; refusing to create weekly work.") from exc
    if not isinstance(active_scope, dict) or "pause_all_other_departments" not in active_scope:
        raise RuntimeError("active_task_scope.json is invalid; refusing to create weekly work.")
    if isinstance(active_scope, dict) and active_scope.get("pause_all_other_departments") is True:
        permitted_ids = {str(value) for value in active_scope.get("allowed_task_ids", [])}
        print(json.dumps({
            "status": "NO_NEW_TASKS_OWNER_FOCUS_LOCK",
            "allowed_task_ids": sorted(permitted_ids),
            "created": [],
            "reason": "Strict owner focus permits only the existing explicitly allowed task IDs; weekly rollover is paused until the owner changes active_task_scope.json.",
        }, indent=2))
        return
    existing = {
        (task.get("assignment_key") or (f"weekly-music-{task.get('week_key')}" if task.get("department") == "weekly_music" else ""))
        for task in tasks
    }
    next_id = max((int(task.get("id", 0)) for task in tasks), default=0) + 1
    assignments = [
        {
            "assignment_key": f"koalatv-story-room-{week_key}",
            "department": "children_animation",
            "assigned_agents": [
                "animation_director", "educational_researcher", "scriptwriter",
                "character_designer", "storyboard_artist", "voice_music_producer",
                "scene_producer", "video_editor", "story_editor", "child_safety_reviewer",
                "seo_specialist", "audience_growth_agent",
            ],
            "schedule": "weekly",
            "title": "KoalaTV weekly original story room",
            "description": f"""WEEKLY KOALATV STORY ROOM — {week_key}; prepare the next seven days of production (14 distinct episode briefs: two per day).

ALWAYS FOLLOW THE USER'S ESTABLISHED KOALATV CREATIVE MEMORY:
- Lead character is Koala, a mischievous little koala with a cheeky grin and playful schemes; preserve the established visual and personality continuity.
- Every episode needs a genuinely original storyline, clear beginning/middle/end, visual comedy, funny reactions, and a meaningful age-appropriate life lesson.
- Comedy structure: setup → suspense/build-up → ridiculous but harmless payoff → Koala's funny reaction.
- Make the action understandable even with sound off; add narration, dialogue, sound-effect cues, and music mood/timing notes.
- Do not recycle the same premise, prop gag, punchline, lesson, or ending from the previous four weeks. Keep a story ledger and explain how each story is distinct.
- Target children ages 3–8 and families. Avoid imitation hazards, dangerous stunts, bullying, humiliation, frightening imagery, unsafe food handling, privacy risks, and copyrighted characters/music.
- Keep each episode to four clear scenes, with scene-specific setting, action, camera framing, visual gag, narration/dialogue, sound cue, transition, and estimated duration.
- Each episode must end with a natural life lesson shown through the story, not a lecture.

Deliver:
1. Fourteen unique four-scene scripts, numbered by Manila release date and slot (08:00 and 18:00).
2. Character/prop continuity sheet and a previous-four-week originality comparison.
3. Voice/narration and sound-effect cue sheet with timestamps or relative scene timing.
4. Storyboard and free-only scene-generation prompts.
5. Educational objective, lesson, child-safety risks and mitigations per episode.
6. SEO title/description/tags/numeric category and thumbnail brief for each episode.
7. A handoff manifest for production and the four release reviewers.

MACHINE-READABLE OUTPUT IS REQUIRED: finish with exactly one valid JSON object (no Markdown fence) with keys "week_key" and "episodes". "episodes" must contain exactly 14 objects, each with "title", "prop", "lesson", and "scenes". "prop" must be one of: banana, hat, bubbles, strawberry, shoes, paper-plane, shadow, paint, flags, pancake, umbrella, book, scarecrow-hat, kite, sock-puppet. Each "scenes" array must contain exactly four objects, each with non-empty "setting", "action", "narration", and "sound_cue". The renderer consumes this weekly story bank; malformed or incomplete JSON is rejected and retried.

Do not claim scenes rendered, audio synchronized, reviews passed, or uploads completed. This is the weekly creative assignment; the cloud production pipeline separately renders and verifies each episode.""",
        },
        {
            "assignment_key": f"account-manager-weekly-growth-{week_key}",
            "department": "youtube",
            "assigned_agents": [
                "youtube_account_manager", "youtube_analyst", "audience_growth_agent",
                "seo_specialist", "thumbnail_designer", "content_strategist",
                "marketing_analyst", "community_manager", "youtube_publisher",
            ],
            "schedule": "weekly",
            "title": "KoalaTV weekly audience growth execution review",
            "description": f"""WEEKLY ACCOUNT MANAGER ASSIGNMENT — {week_key}.

The Account Manager is the primary owner of KoalaTV channel management and genuine audience growth. This is an execution and measurement task, not a generic strategy essay.

Use the latest verified hourly supervisor report included in task context to establish the actual baseline. If no report or metrics are available, state exactly which authorization/data is missing; never invent subscribers, visitors, viewers, views, retention, watch time, or conversion.

Deliver a 7-day plan and report with:
- current subscriber count, public video count, views, unique viewers, returning viewers, watch time, average view duration, impressions, impression click-through rate, likes, shares, comments, subscribers gained/lost, top videos, and traffic sources where available;
- separate subscribed viewers from non-subscribed viewers wherever YouTube Analytics exposes the breakdown; do not call non-viewers "viewers" or invent individual identities;
- compare the latest 7 complete days with the previous 7 days, track daily/weekly changes, and measure progress toward the existing 30-day ambitious goal of 10,000–15,000 genuine net new subscribers (never present as guaranteed);
- make the main objective measurable growth in genuine viewers, subscribers, likes, shares, returning viewers and watch time; improve impressions-to-views conversion without clickbait or engagement manipulation;
- one measurable daily action with owner, due date, output, KPI, and evidence;
- channel-page, playlist, metadata, thumbnails, retention, Shorts, and release-time improvements;
- prepare video recommendation strategy for existing/subscribed viewers and new/non-subscribed audiences: relevant topics, strong openings, playlists/end screens, clear titles/thumbnails and audience-specific packaging; never claim we can force YouTube recommendations;
- viewer feedback and comment-care priorities; draft next-video suggestion requests after every verified upload;
- draft-only Community posts and collaboration approaches for exact human approval;
- prepare one respectful support request stating KoalaTV is a new/small channel, its verified status and growth objectives, with specific questions about discovery, recommendations and analytics. Use official YouTube Help Community, Send feedback or @TeamYouTube; use Creator Support chat only if eligible. For API-specific technical issues use the YouTube API Issue Tracker. Do not invent a general support email, send bulk email or contact unrelated staff.

Account Manager owns channel management, comments, moderation recommendations, analytics and growth. Publisher alone uploads. Do not buy/fake engagement, spam, scrape individual viewers, send unsolicited DMs, or publish/comment/change settings without explicit approval. YouTube does not reveal individual visitor identities; report aggregate unique viewers and traffic sources only where Analytics exposes them.

Separate measured results, actions actually completed, proposed actions, and blockers. Every recommendation must have a measurable verification method. The hourly supervisor performs read-only channel checks and safe production retries; this weekly assignment must turn its findings into a practical growth plan.""",
        },
        {
            "assignment_key": f"weekly-music-top10-{week_key}",
            "department": "weekly_music",
            "assigned_agents": [
                "music_chart_researcher", "music_rights_clearance", "music_producer", "lyric_video_producer", "music_video_editor", "gemini_monitor", "aion_developer_repair", "youtube_account_manager", "youtube_publisher",
            ],
            "schedule": "Monday 08:30 Asia/Manila",
            "not_before": datetime(monday.year, monday.month, monday.day, 8, 30, tzinfo=TZ).isoformat(),
            "title": "Weekly Philippines and international Top 10 lyric-video research",
            "description": f"""WEEKLY MUSIC LYRIC VIDEO PIPELINE — {week_key}. Research exactly two dated lists: Philippines Top 10 and international/global Top 10. Preferred primary chart sources: Billboard Philippines Top Philippine Songs or the Official Philippines Chart (PRM/IFPI), plus Billboard Global 200 for international. Verify chart publisher, week/date, rank, artist, title and source URL for every track. Each list must contain ten unique recordings. If a track appears in both charts, keep its higher-ranked placement and replace the duplicate in the other list with the next eligible chart-ranked track until both lists contain ten unique entries; preserve source rank and replacement reason.

Search for lyric sources only from official artists, publishers, labels or licensed lyric providers. Record URLs, but do not copy full copyrighted lyrics into reports or assets. Publicly visible lyrics are not permission. Rights Clearance must verify written permission for BOTH the master recording and composition/lyrics synchronization, YouTube territory, term and monetization scope. Credits, attribution or streaming subscriptions are not licenses. Mark uncleared tracks BLOCKED and move to the next unique chart entry.

Use the canonical `projects/music_lyric_videos/WORKFLOW.md` and Task #4 as the production contract. Render only with the dedicated weekly Top 10 FFmpeg pipeline on GitHub-hosted Actions; FFmpeg is forbidden for all other departments. Require genuine full-length source audio, complete vocal-aligned lyrics, a unique song-specific animated GIF, distortion-free audio, complete decode/FFprobe QA and exact-file hashes. Do not substitute Clipchamp, test media, placeholders or paid services. Only the weekly_music Publisher handoff may upload after every rights, review and channel gate passes.

Deliver both dated 10-track chart sheets, duplicate audit, official lyric-source links, rights ledger, cleared/blocked lists, permission evidence, Clipchamp-ready project/timing package, and production manifest. Hand approved assets only to youtube_publisher; youtube_account_manager owns channel management, comments, moderation and analytics. Music agents never upload or publish. Report research, rights permission, editor project, rendered video and upload as separate verified stages."""
        },
    ]
    # Owner focus mode: do not enqueue story-room or audience-growth assignments.
    assignments = [item for item in assignments if item.get("department") == "weekly_music"]

    history_data = {}
    try:
        history_data = json.loads(STORY_HISTORY.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        history_data = {}
    prior_weeks = history_data.get("weeks", []) if isinstance(history_data, dict) else []
    prior_titles = [title for week in prior_weeks[-4:] for title in week.get("titles", [])]
    prior_lessons = [lesson for week in prior_weeks[-4:] for lesson in week.get("lessons", [])]
    built_in_titles = [
        "Koala's Banana Boomerang", "Koala and the Wobbly Hat", "Koala's Bubble Trouble",
        "Koala's Strawberry Mix-Up", "The Squeaky Shoe Orchestra", "The Paper Plane Parade",
        "Koala and the Missing Shadow", "The Great Painty Pawprint", "The Tiny Helpful Parade",
        "The Patient Pancake Flip", "The Puddle Dance Mystery", "The Whispering Library",
        "The Scarecrow's Silly Hat", "The Kite That Waited", "Koala's Sock Puppet Surprise",
    ]
    history_note = (
        "\n\nORIGINALITY HISTORY — do not reuse these previous titles or lessons:\n"
        + "\n".join(f"- {title}" for title in (prior_titles + built_in_titles))
        + "\nRecent lessons to avoid repeating: "
        + "; ".join(prior_lessons[-40:])
    )
    for assignment in assignments:
        if assignment["assignment_key"].startswith("koalatv-story-room-"):
            assignment["description"] += history_note

    created = []
    for assignment in assignments:
        if assignment["assignment_key"] in existing:
            continue
        task = {
            "id": next_id,
            **assignment,
            "week_key": week_key,
            "week_start_manila": monday.isoformat(),
            "status": "pending",
            "created": now.isoformat(),
        }
        tasks.append(task)
        created.append({"id": next_id, "assignment_key": assignment["assignment_key"], "department": assignment["department"]})
        next_id += 1
    if created:
        temp = TASKS.with_suffix(".json.tmp")
        temp.write_text(json.dumps(tasks, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        temp.replace(TASKS)
    print(json.dumps({"week_key": week_key, "created": created, "already_assigned": len(assignments) - len(created)}, indent=2))


if __name__ == "__main__":
    main()
