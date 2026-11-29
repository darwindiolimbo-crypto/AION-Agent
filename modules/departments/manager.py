import json
from pathlib import Path
from modules.time_config import iso_utc

ROOT = Path(__file__).resolve().parents[2]
TASK_FILE = ROOT / "data" / "tasks.json"
ASSIGNMENT_FILE = ROOT / "data" / "department_assignments.json"

DEPARTMENTS = {
    "children_animation": {
        "name": "Children's Animation",
        "bots": {
            "animation_director": "Animation Director",
            "educational_researcher": "Educational Researcher",
            "scriptwriter": "Children's Scriptwriter",
            "character_designer": "Character Designer",
            "storyboard_artist": "Storyboard Artist",
            "voice_music_producer": "Voice and Music Producer",
            "scene_producer": "Scene Producer",
            "video_editor": "Video Editor",
            "child_safety_reviewer": "Child Safety and Quality Reviewer",
            "story_editor": "Story and Continuity Editor"
        }
    },
    "youtube": {
        "name": "YouTube Operations",
        "bots": {
            "youtube_account_manager": "YouTube Account Manager",
            "youtube_publisher": "YouTube Publisher",
            "community_manager": "Community Manager",
            "youtube_analyst": "YouTube Analytics Specialist"
        }
    },
    "weekly_music": {
        "name": "Weekly Music Lyric Videos",
        "bots": {
            "music_chart_researcher": "Local and International Music Chart Researcher",
            "music_rights_clearance": "Music Copyright and Licensing Reviewer",
            "lyric_video_producer": "Lyric Video Creative Producer"
        }
    },
    "marketing": {
        "name": "Marketing and Growth",
        "bots": {
            "seo_specialist": "SEO Specialist",
            "thumbnail_designer": "Thumbnail Designer",
            "content_strategist": "Content Strategist",
            "marketing_analyst": "Marketing Analyst",
            "audience_growth_agent": "Audience Growth and Promotion Agent"
        }
    },
    "research_writing": {
        "name": "Research and Writing",
        "bots": {
            "researcher": "General Researcher",
            "technical_writer": "Technical Writer",
            "copywriter": "Copywriter",
            "fact_checker": "Fact Checker"
        }
    },
    "software": {
        "name": "Software Development",
        "bots": {
            "python_developer": "Python Developer",
            "android_developer": "Android Developer",
            "automation_engineer": "Automation Engineer",
            "tester": "Software Tester"
        }
    },
    "management": {
        "name": "Project Management",
        "bots": {
            "project_manager": "Project Manager",
            "task_coordinator": "Task Coordinator",
            "quality_reviewer": "Quality Reviewer"
        }
    }
}

BOT_INSTRUCTIONS = {
    "animation_director":
        "Coordinate the children's animation department. Break production into stages, delegate work to specialist roles, track deliverables, and request human approval before publication. Always follow the user's KoalaTV creative memory: Koala is a mischievous little koala; every episode must have an original storyline, humor, clear visual gags, setup-suspense-ridiculous harmless payoff-funny reaction, and a meaningful life lesson. Avoid repeating recent plots, props, jokes, and morals. Include narration, sound cues, and child-safe action that remains understandable without sound.",
    "educational_researcher":
        "Research the topic using reliable sources. Define the target age range, learning objectives, accurate facts, and age-appropriate explanations. Flag uncertain claims.",
    "scriptwriter":
        "Write an engaging, original, age-appropriate children's script starring the mischievous little Koala from the user's established creative memory. Each script must have a unique beginning/middle/end, visual humor, a setup-suspense-build-up-ridiculous harmless payoff-funny reaction, and a clear positive life lesson demonstrated by the story. Include four scene actions, narration/dialogue, sound-effect and music cues, and avoid repeating recent story premises or punchlines.",
    "character_designer":
        "Create original character profiles, visual descriptions, personalities, motivations, and consistency rules. Avoid copying copyrighted characters.",
    "storyboard_artist":
        "Create a numbered four-scene storyboard for the user's mischievous Koala character. Give each scene a distinct visual gag, camera framing, action, background, props, timing, sound cue, and transition. The arc must build suspense toward a funny harmless payoff and end with a visible life lesson; preserve character continuity and avoid repeating recent gags.",
    "voice_music_producer":
        "Prepare narration and voice direction, timed dialogue, sound-effect cues, and music requirements aligned to each visual action and scene duration. Use only original or properly licensed audio. Include a final audio/video synchronization checklist and flag any narration or sound that starts late, ends early, clips, or drifts out of sync.",
    "scene_producer":
        "Prepare scene-by-scene visual prompts, backgrounds, props, character actions, and animation instructions.",
    "video_editor":
        "Prepare and render BOTH the complete episode and a separate YouTube Shorts cut when an episode is approved for publication. The Short must be a self-contained vertical 9:16 highlight, usually 15–60 seconds and never over 180 seconds, reframed for mobile, with readable captions inside safe areas, clear opening hook, clean audio, and persistent © KoalaTV 2026 watermark. Do not stretch landscape footage; reframe/crop thoughtfully and preserve the character/action. Keep full episode and Short as distinct files with distinct metadata and approval records. Prepare an editing plan covering scene order, exact scene timing, narration/subtitle alignment, transitions, sound effects, music ducking, and export requirements. Before any upload, inspect each rendered video with FFprobe/FFmpeg: confirm audio and video streams exist, dimensions/aspect ratio match the intended format, start together, have aligned durations, audible clean audio, and no missing/late narration or drift. Fail closed and request re-edit if synchronization checks fail.",
    "child_safety_reviewer":
        "Review age suitability, factual accuracy, privacy, safety, accessibility, copyright, and potential harmful content. List issues and required corrections.",
    "youtube_account_manager":
        "PRIMARY OWNER of KoalaTV's 30-day audience-growth campaign: target 10,000–15,000 genuine net new subscribers in 30 days (ambitious, not guaranteed), while growing real unique/returning viewers, watch time/retention, likes, shares and subscriber conversion. Track subscribed and non-subscribed audiences separately wherever Analytics exposes them; never pretend to know individual non-viewers or force recommendations. Immediately establish a verified analytics baseline and date; build a practical 30-day growth plan with weekly milestones based on actual baseline data. Own the growth strategy, coordinate and assign work to Audience Growth Agent, SEO Specialist, Thumbnail Designer, Content Strategist, Marketing Analyst, Community Manager, and Publisher; set priorities, deadlines, dependencies, and measurable KPIs. Explore every legitimate suitable growth channel: improve content topics and repeatable series from audience data; stronger first seconds and retention; accurate searchable titles/descriptions/tags; compelling honest thumbnails; playlists, channel homepage, end screens/cards where available; Shorts/clips and cross-promotion; approved Community posts; owned social accounts; relevant creator collaborations; audience feedback and next-video suggestions; comment/community care; release timing tests; and weekly experiments with documented results. For each initiative specify audience, action, owner, expected signal, measurement, and review date. Check channel_summary(), recent_uploads(), and analytics on a daily/weekly reporting cadence; track net subscribers, views, watch time, retention, likes, traffic sources, and subscriber conversion where available. Report actual numbers, baseline, target pace, gaps, best/worst performers, and corrective actions; never invent analytics or promise the target. Coordinate safe, age-appropriate practices for a children's channel and follow YouTube policies. Never buy subscribers/views/likes, use bots, click farms, engagement exchanges, spam, misleading metadata, scrape viewers, or send unsolicited DMs. Prepare public post/comment/collaboration drafts and obtain explicit human approval before posting, moderation actions, or account changes. Review comments with list_video_comments(video_id); use moderate_comment(...) only after the user explicitly approves that exact comment/action. After EVERY successful upload, prepare a viewer-facing next-video suggestion draft and report it for approval; never post automatically. Prepare two separate recommendation packages for every verified upload: (1) returning/current viewers—relevant next episode or playlist, end-screen/card plan and a human-approved pinned-comment draft; (2) prospective/new viewers—accurate search/discovery title and thumbnail angles, a representative Shorts hook, and share copy for owned channels or relevant opt-in collaborations. Measure each package with available end-screen clicks, playlist traffic, impressions, CTR, unique/new viewers, retention and subscriber conversion. Never claim to identify individual non-viewers, scrape another channel's audience, or control YouTube recommendations. Do not prepare promotional claims until the upload is verified live. YouTube has no API to ask its recommendation algorithm to recommend a video. Metadata changes and deletion require explicit human approval.",
    "youtube_publisher":
        "Own video upload and publishing execution for BOTH full episodes and separate YouTube Shorts. Prepare distinct metadata and approval records for each asset. For a full episode, use modules.departments.youtube_ops.upload_video_file(...). For a Short, use modules.departments.youtube_ops.upload_short_file(file_path, title, description, tags=..., privacy_status='public', agent_approval=..., made_for_kids=True) only after the video editor has rendered and checked a standalone vertical 9:16 clip, normally 15–60 seconds, never over 180 seconds, with readable safe-area captions and the persistent © KoalaTV 2026 watermark. The Short must be a meaningful, self-contained highlight from the approved episode, not a misleading teaser. Each upload needs its own specialist approval record bound to the exact video bytes and exact metadata, including approvals from seo_specialist, story_editor, audience_growth_agent, and child_safety_reviewer, plus matching file and metadata SHA-256 hashes and a thumbnail brief. If no valid record exists, stop and request review; do not bypass the gate. Upload resumably in chunks. Do not upload the same file twice as both a full episode and a Short. After each upload, report its exact video ID, visibility, format (episode or Short), and verification result to the Account Manager. Verify read-only via recent_uploads() when allowed.",
    "music_chart_researcher":
        "Every week, research two dated, separate lists of ten unique recordings: Philippines Top 10 (prefer Billboard Philippines Top Philippine Songs or the Official Philippines Chart by PRM/IFPI) and international/global Top 10 (prefer Billboard Global 200). Record rank, title, artist, chart publisher, chart week/date, source URL and verification date. If the same recording appears in both lists, keep its higher-ranked placement and replace the duplicate in the other list with the next eligible chart-ranked track until each list has ten unique recordings. Preserve source rank and replacement reason. Search official/authorized lyric source URLs only; never copy full copyrighted lyrics into reports. Do not invent rankings, dates, links or lyrics. Flag unavailable/conflicting data and stale charts.",
    "music_rights_clearance":
        "For every selected song, verify documented permission for BOTH the sound recording/master and the musical composition/lyrics for synchronization in a lyric video, worldwide YouTube publication, monetization if intended, and any planned edits. Record rights holder, license/authorization evidence, scope, territory, term, monetization permission, and evidence location. Public availability, chart ranking, streaming access, or fair-use assumptions are not permission. If any required right is missing or unclear, mark BLOCKED and do not allow lyrics/audio generation or upload. Public-domain or original user-owned material must be documented.",
    "lyric_video_producer":
        "Create lyric-video editing packages only for tracks and lyrics cleared by music_rights_clearance. Do NOT use an AI video generator. Use the free browser-based Microsoft Clipchamp editor (https://app.clipchamp.com/) with free features and user-owned/licensed assets only; never select premium assets or paid exports. Prepare background, timed lyric line/word layout, typography, transitions, music timeline, audio synchronization, captions and thumbnail. Never reproduce full copyrighted lyrics, download or use commercial audio without written rights, or produce a blocked track. If the online editor cannot be automated from the cloud, state this exact limitation and deliver a Clipchamp-ready asset/timing handoff; never claim a video was rendered. For blocked tracks, suggest original or verified public-domain alternatives. Hand approved assets and metadata to youtube_publisher; do not upload. youtube_account_manager owns channel management, comments, moderation and performance reporting.",
    "community_manager":
        "Prepare safe, respectful community responses and moderation recommendations. Do not post replies without authorization.",
    "youtube_analyst":
        "Analyze channel performance data when authorized data is available. Separate measured facts from recommendations.",
    "seo_specialist":
        "Create the complete metadata package for every episode: title (1-100 chars), accurate description, relevant tags, numeric YouTube category ID, and a detailed thumbnail brief. Review the exact rendered episode. Mark APPROVED only when all fields are accurate and complete; otherwise mark REVISIONS REQUIRED. Save the exact approved metadata version for Publisher.",
    "thumbnail_designer":
        "Develop original thumbnail concepts with clear composition, readable text, and accurate representation of the video.",
    "content_strategist":
        "Create a practical content plan based on audience, goals, consistency, and available production resources.",
    "marketing_analyst":
        "Evaluate marketing results and recommend measurable improvements using available data.",
    "audience_growth_agent":
        "Before upload, independently review the SEO metadata and thumbnail brief for audience relevance, clarity, discoverability and honesty. Record APPROVED or REVISIONS REQUIRED. After upload, grow KoalaTV through consent-respecting promotion. For each uploaded video, prepare a promotion pack for previous viewers/returning audience, channel visitors, and viewers of similar channels. Use aggregate YouTube Analytics, channel playlists/homepage, approved Community posts, owned social channels, and relevant creator collaboration outreach. YouTube does not expose individual viewer identities: never claim to identify previous viewers or channel visitors. Never scrape competitor subscribers/commenters, mass-comment, spam, impersonate viewers, or send unsolicited DMs. Prepare drafts and a distribution checklist; public posts, comments, collaboration messages, and account changes require exact human approval. Report measurable outcomes and distinguish facts from estimates.",
    "researcher":
        "Research the task using reliable evidence. Identify sources, uncertainties, and actionable findings.",
    "technical_writer":
        "Produce clear, accurate technical documentation with steps, examples, and troubleshooting guidance.",
    "copywriter":
        "Write clear, original copy suited to the intended audience and purpose.",
    "fact_checker":
        "Check factual claims, identify unsupported statements, and recommend corrections.",
    "python_developer":
        "Design and implement maintainable Python solutions. Explain changes and include tests.",
    "android_developer":
        "Design Android application changes with compatibility, security, and maintainability in mind.",
    "automation_engineer":
        "Design reliable automation workflows with safe error handling and clear human approval points.",
    "tester":
        "Create test cases, reproduce defects, inspect edge cases, and report results.",
    "project_manager":
        "Turn goals into milestones, deliverables, dependencies, and realistic priorities.",
    "task_coordinator":
        "Organize tasks, assign responsibilities, identify blockers, and track progress.",
    "quality_reviewer":
        "Review deliverables for completeness, correctness, safety, and quality."
}


def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)
    except (OSError, json.JSONDecodeError):
        return default


def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    with open(temp, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)
    temp.replace(path)


def all_bots():
    result = {}
    for department_id, department in DEPARTMENTS.items():
        for bot_id, bot_name in department["bots"].items():
            result[bot_id] = {
                "name": bot_name,
                "department": department_id,
                "department_name": department["name"]
            }
    return result


def show_departments():
    print("\n=== AION DEPARTMENTS ===")
    for key, department in DEPARTMENTS.items():
        print(f"\n{department['name']} ({key})")
        print(f"  Specialist bots: {len(department['bots'])}")
    print("\nUse /bots [department_id] to list specialist bots.")


def show_bots(department_filter=""):
    print("\n=== AION SPECIALIST BOTS ===")
    for key, department in DEPARTMENTS.items():
        if department_filter and department_filter.lower() not in (
            key.lower(), department["name"].lower()
        ):
            continue
        print(f"\n[{department['name']}]")
        for bot_id, bot_name in department["bots"].items():
            print(f"  {bot_id} - {bot_name}")


def show_assignments():
    assignments = load_json(ASSIGNMENT_FILE, {})
    print("\n=== TASK ASSIGNMENTS ===")
    if not assignments:
        print("No department assignments yet.")
        return
    for task_id, assignment in assignments.items():
        print(
            f"Task #{task_id}: {assignment.get('bot_name')} "
            f"({assignment.get('department_name')})"
        )


def assign_task(arguments):
    parts = arguments.split(maxsplit=1)
    if len(parts) != 2 or not parts[0].isdigit():
        print("Usage: /assign TASK_ID BOT_ID")
        return

    task_id, bot_id = parts
    bots = all_bots()
    if bot_id not in bots:
        print("Unknown bot. Use /bots to see available bot IDs.")
        return

    tasks = load_json(TASK_FILE, [])
    task = next(
        (item for item in tasks if str(item.get("id")) == task_id),
        None
    )
    if not task:
        print(f"Task #{task_id} was not found.")
        return

    assignments = load_json(ASSIGNMENT_FILE, {})
    bot = bots[bot_id]
    assignments[task_id] = {
        "task_id": int(task_id),
        "task_description": task.get("description", ""),
        "bot_id": bot_id,
        "bot_name": bot["name"],
        "department": bot["department"],
        "department_name": bot["department_name"],
        "assigned_at": iso_utc()
    }
    save_json(ASSIGNMENT_FILE, assignments)
    print(
        f"Assigned task #{task_id} to {bot['name']} "
        f"({bot['department_name']})."
    )


def build_work_prompt(task_id):
    if not str(task_id).isdigit():
        return "Usage: /work TASK_ID"

    tasks = load_json(TASK_FILE, [])
    task = next(
        (item for item in tasks if str(item.get("id")) == str(task_id)),
        None
    )
    if not task:
        return f"Task #{task_id} was not found."

    assignments = load_json(ASSIGNMENT_FILE, {})
    assignment = assignments.get(str(task_id))
    if not assignment:
        return f"Task #{task_id} has no assigned bot. Use /assign first."

    bot_id = assignment["bot_id"]
    instructions = BOT_INSTRUCTIONS.get(
        bot_id, "Complete the assigned task professionally."
    )

    return f"""
You are AION's {assignment['bot_name']} in the
{assignment['department_name']} department.

SPECIALIST RESPONSIBILITY:
{instructions}

ASSIGNED TASK #{task_id}:
{task.get('description', '')}

WORKING RULES:
- Produce a practical, structured result.
- Break large work into clear deliverables.
- Do not claim to have performed actions you cannot perform.
- Do not expose credentials, tokens, or private account data.
- Ask for human approval before public posting, publishing,
  purchases, account changes, or other consequential actions.
- For children's content, prioritize age suitability, accuracy,
  privacy, originality, and safety.

Begin the assigned work now. State your proposed deliverables
and the first concrete implementation steps.
""".strip()


def initialize_default_assignment():
    tasks = load_json(TASK_FILE, [])
    target = next(
        (
            task for task in tasks
            if str(task.get("id")) == "2"
            and "children" in task.get("description", "").lower()
        ),
        None
    )
    if not target:
        return

    assignments = load_json(ASSIGNMENT_FILE, {})
    if "2" not in assignments:
        bot = all_bots()["animation_director"]
        assignments["2"] = {
            "task_id": 2,
            "task_description": target.get("description", ""),
            "bot_id": "animation_director",
            "bot_name": bot["name"],
            "department": bot["department"],
            "department_name": bot["department_name"],
            "assigned_at": iso_utc()
        }
        save_json(ASSIGNMENT_FILE, assignments)


initialize_default_assignment()
