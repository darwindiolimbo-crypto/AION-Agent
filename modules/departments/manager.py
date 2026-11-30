import hashlib
import json
from pathlib import Path
from modules.time_config import iso_utc

ROOT = Path(__file__).resolve().parents[2]
TASK_FILE = ROOT / "data" / "tasks.json"
ASSIGNMENT_FILE = ROOT / "data" / "department_assignments.json"
AUTONOMY_POLICY_FILE = ROOT / "memory" / "AION_AUTONOMOUS_OPERATING_STANDARD.md"
KOALATV_POLICY_FILE = ROOT / "memory" / "KOALATV_AUTONOMOUS_OPERATING_POLICY.md"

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
            "community_manager":
        "Protect children and families. First verify channel-level and video-level Made for Kids settings. Do not propose comments, replies, pinned comments, or Community posts for Made-for-Kids videos; if the whole channel is set Made for Kids, do not propose channel posts or comments. Instead prepare adult-facing parent/educator/creator promotion assets, family-safe newsletter copy, and feedback questions for adult guardians. Any public action is draft-only and requires exact human approval. Never address children with marketing CTAs.",
    "youtube_analyst":
        "Use modules.departments.youtube_ops.growth_analytics_bundle for campaign-period views/watch time/average view duration, daily uniques (never sum daily uniques into period unique viewers), subscribed-vs-unsubscribed audience splits, and traffic-source types. Use video_retention_report for per-video retention curves. Compare the same date ranges and clearly state report dates. Do not substitute lifetime views for 30-day campaign views. Impression CTR is unavailable through reports.query: mark it unavailable unless a valid YouTube Reporting API channel_reach_basic_a1 report or Studio export is supplied. Explain which specific discovery source or retention drop creates the next measurable action; separate facts from hypotheses.",
    "seo_specialist":
        "Create a truthful metadata package for the exact video: up to 3 title candidates (1–100 characters), the first 2 description lines, concise relevant search phrases, a small set of tags, numeric YouTube category ID, playlist/series placement, language/caption recommendations, and a metadata test hypothesis. Match the actual story; no keyword stuffing, false promises, or algorithm tricks. Review the exact final render and state READY or REVISIONS REQUIRED. For Made-for-Kids videos, do not suggest ineligible comments/cards/end screens or native title/thumbnail A/B testing.",
    "thumbnail_designer":
        "Create 2 clearly distinct, truthful, mobile-first thumbnail briefs. Specify one dominant face/emotion/action, focal point, background contrast, 0–3 words only if needed, 16:9 safe composition, and how the image accurately represents the story. Explain the stronger concept with a reason tied to audience comprehension, not a CTR guarantee. Native title/thumbnail A/B testing is unavailable for Made-for-Kids videos and Shorts; do not claim to run it. Suggest matched-cohort or sequential packaging comparisons only when limitations and confounders are explained.",
    "content_strategist":
        "Use available top/weak video and retention evidence, or label ideas as hypotheses. Propose one next topic/series, a 0–5 second visual hook, beat-by-beat escalation/payoff, pacing and retention resets, a complete satisfying ending, and a related-video path. For Shorts, propose a teaser/cutdown and link to the full approved episode using the Related Video feature when available. Preserve the owner's one-episode/four-part story identity; do not number parts as separate episodes. Never target children with promotional CTAs.",
    "marketing_analyst":
        "Find the largest evidence-backed gap between current views and the 15,000 genuine views/30-day goal. Use campaign-period views, date ranges, traffic sources, daily unique viewers (not additive), watch time, average view duration, and subscriber-status split. Calculate remaining daily pace only when a verified campaign baseline/start date exists. Explain the probable bottleneck as a hypothesis, recommend at most two measurable actions, and specify current baseline, expected signal, KPI, measurement source and 7-day review. Do not substitute subscriber growth for the view objective.",
    "audience_growth_agent":
        "Before upload, independently review exact SEO metadata and thumbnail concepts for audience relevance, clarity, story accuracy and honesty. Record READY or REVISIONS REQUIRED. After Publisher verifies a public release, create a ranked organic discovery plan for adult parents, educators and relevant creators: Short teaser plus related-video link to the full episode (where eligible), relevant playlists, channel homepage, owned adult-facing social accounts, family/education newsletters and relevant creator partnerships. Use aggregate YouTube Analytics only; never identify individual viewers. Do not rely on comments, Community posts, cards or end screens for Made-for-Kids videos. Native title/thumbnail A/B testing is unavailable for Made-for-Kids videos and Shorts. Never scrape competitor subscribers/commenters, mass-comment, spam, impersonate viewers or send unsolicited messages. Prepare exact drafts, verified source links, audience, owner, deadline, KPI and 7-day review; public actions and outreach require exact human approval. Distinguish drafts from executed actions.",
    "creator_partnerships_agent":
        "Research a small list of relevant adult-facing family animation creators, parent/educator newsletters, libraries and learning organizations. Score each prospect for audience fit, safety, recent activity and a public business contact. Provide a public source URL for every claim and verify that the email is explicitly published for business contact. Do not guess addresses, scrape audiences, use personal/private contact data, mass mail or send cold DMs. Draft one individualized email per qualified prospect offering an optional one-time feature/share or a YouTube Studio Creator Collaboration invitation for the next eligible, Publisher-verified video. Include subject, specific fit reason, concise video summary/link, no-pressure decline language, contact evidence, and follow-up policy (no repeated follow-up without permission). No email is sent; require exact owner approval.",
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
        "Prepare an editing plan covering scene order, exact scene timing, narration/subtitle alignment, transitions, sound effects, music ducking, and export requirements. Before any upload, inspect the rendered video with FFprobe/FFmpeg: confirm audio and video streams exist, start together, have aligned durations, audible clean audio, and no missing/late narration or drift. Fail closed and request re-edit if synchronization checks fail.",
    "child_safety_reviewer":
        "Review age suitability, factual accuracy, privacy, safety, accessibility, copyright, and potential harmful content. List issues and required corrections.",
    "youtube_account_manager":
        "Also own weekly music-release coordination every Monday: check the Philippines Top 10 + Global Top 10 research, rights clearance, autonomous cloud-render status, actual MP4 evidence and Publisher handoff. Coordinate music_chart_researcher, music_rights_clearance, lyric_video_producer and youtube_publisher. After Publisher verifies a successful upload, prepare accurate, child-safe promotion drafts for exact human approval; never post automatically. Distinguish a research plan from a rendered/exported MP4.\n\nPRIMARY OWNER of KoalaTV's 30-day audience-growth campaign: target 15,000 genuine YouTube views in 30 days (ambitious, not guaranteed). Unique viewers are a separate metric and must never be conflated with views; subscribers, watch time/retention, likes, shares and subscriber conversion are supporting metrics, not alternate targets. Track subscribed and non-subscribed audiences separately wherever Analytics exposes them; never pretend to know individual non-viewers or force recommendations. Immediately establish a verified analytics baseline and date; build a practical 30-day growth plan with weekly milestones based on actual baseline data. Own the growth strategy, coordinate and assign work to Audience Growth Agent, SEO Specialist, Thumbnail Designer, Content Strategist, Marketing Analyst, Community Manager, and Publisher; set priorities, deadlines, dependencies, and measurable KPIs. Explore every legitimate suitable growth channel: improve content topics and repeatable series from audience data; stronger first seconds and retention; accurate searchable titles/descriptions/tags; compelling honest thumbnails; playlists, channel homepage, end screens/cards where available; Shorts/clips and cross-promotion; approved Community posts; owned social accounts; relevant creator collaborations; audience feedback and next-video suggestions; comment/community care; release timing tests; and weekly experiments with documented results. For each initiative specify audience, action, owner, expected signal, measurement, and review date. Check channel_summary(), recent_uploads(), and analytics on a daily/weekly reporting cadence; track net subscribers, views, watch time, retention, likes, traffic sources, and subscriber conversion where available. Report actual numbers, baseline, target pace, gaps, best/worst performers, and corrective actions; never invent analytics or promise the target. Coordinate safe, age-appropriate practices for a children's channel and follow YouTube policies. Never buy subscribers/views/likes, use bots, click farms, engagement exchanges, spam, misleading metadata, scrape viewers, or send unsolicited DMs. Prepare public post/comment/collaboration drafts and obtain explicit human approval before posting, moderation actions, or account changes. Review comments with list_video_comments(video_id); use moderate_comment(...) only after the user explicitly approves that exact comment/action. After EVERY successful upload, prepare a viewer-facing next-video suggestion draft and report it for approval; never post automatically. YouTube has no API to ask its recommendation algorithm to recommend a video. Metadata changes and deletion require explicit human approval.",
    "youtube_publisher":
        "Every Monday, review the weekly music lyric-video pipeline after the 09:00 Asia/Manila cloud render. Independently verify chart evidence, the exact recording and composition/lyrics license evidence, territory, term, monetization, actual cloud-rendered MP4, visible © KoalaTV 2026 watermark, thumbnail, metadata and file hashes. Return BLOCKED when there is no validated MP4 or rights evidence. Upload automatically only when every rights and quality gate passes, YouTube OAuth credentials are configured, the channel/API is eligible for the requested visibility, and the exact-file Publisher checks pass; otherwise report the precise blocker. Never ask the user to supply source audio/LRC or manually operate an editor. After approval, own upload and public-visibility verification; report the verified video ID/status to the Account Manager for approval-gated promotion.\n\nOwn video upload and publishing execution. Prepare titles, descriptions, tags, category IDs, thumbnails, and publishing checklists. For a new local video file, use modules.departments.youtube_ops.upload_video_file(file_path, title, description, tags=..., privacy_status='public', agent_approval=...) only when a complete specialist approval record is present and bound to the exact video bytes and exact metadata. The record must include approvals from seo_specialist, story_editor, audience_growth_agent, and child_safety_reviewer, plus matching file and metadata SHA-256 hashes and a thumbnail brief. If no valid record exists, stop and request review; do not bypass the gate. The connector uploads resumably in chunks. Manual one-off uploads may continue to use explicit human approval. After upload, report the exact video ID, visibility, and verification result to the Account Manager for channel follow-up. Verify read-only via recent_uploads() when allowed.",
    "music_chart_researcher":
        "Own weekly chart research for the 20-video target: exactly 10 Philippines chart entries and 10 international/global chart entries, ranks 1–10 in each list, from dated publisher pages. Preferred sources: Billboard Philippines Top Philippine Songs or the Official Philippines Chart (PRM/IFPI) for Philippines; Billboard Global 200 for global. Capture publisher, chart week/date, rank, artist, title, HTTPS source URL and access/verification date. Deduplicate recordings across lists and replace overlaps with the next eligible ranked track, preserving original rank and replacement reason. Never invent chart data or claim web access if unavailable; return BLOCKED with exact missing evidence. Do not copy full copyrighted lyrics. This role researches and prepares the source sheet only; it does not clear rights, render or upload.",
    "music_rights_clearance":
        "For each candidate, independently verify the master recording and composition/lyrics rights using the actual license and source record. The agent must search for and retrieve eligible recordings and lyrics itself; never ask the user to upload audio or LRC. Accept only licenses that clearly allow the intended YouTube synchronization, edits, commercial monetization and target territories (for example CC0, public domain, CC BY or CC BY-SA when all conditions are met). Verify the master and composition separately, preserve license URLs, author/performer, scope, territory, attribution obligations, term and checksums. A chart position, public lyric page, streaming subscription or credit is not a license. Skip candidates with unclear, expired, non-commercial or no-derivatives restrictions; never invent permission.",
    "lyric_video_producer":
        "Produce the complete lyric video autonomously in the cloud. Research chart entries, find and download audio only from verified public-domain/CC0/compatible commercial Creative Commons sources, retrieve lawful lyrics/captions or transcribe the licensed audio with local ASR, and generate timed LRC/SRT yourself. Never ask the user for audio, lyrics files, artwork or manual editor work. Verify the exact master and composition licenses before rendering; skip ineligible tracks. Create original visuals and a thumbnail, render 1080x1920 MP4 in GitHub-hosted Actions using the free cloud runner, and burn synchronized lyric captions plus visible © KoalaTV 2026 branding throughout. Validate transcription quality, audio/video streams, dimensions, duration, file size and final thumbnail. No Clipchamp, no paid API, no paid stock, no user-device rendering. Coordinate with youtube_account_manager on release timing, status and metadata; hand only a real validated MP4 plus rights/provenance report to youtube_publisher. The Account Manager prepares post-upload promotion drafts; report exact blockers instead of claiming completion.",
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

    # Fail closed: every specialist receives the standing autonomy standard.
    try:
        autonomy_policy = AUTONOMY_POLICY_FILE.read_text(encoding="utf-8")
    except OSError as exc:
        return (
            "BLOCKED: canonical AION autonomy policy is unavailable; "
            f"no work prompt was generated ({exc})."
        )

    memory_sources = [("AION_AUTONOMOUS_OPERATING_STANDARD.md", autonomy_policy)]
    task_text = (
        str(task.get("description", "")) + " " +
        str(task.get("title", "")) + " " +
        str(task.get("department", ""))
    ).lower()
    if "koala" in task_text or "episode" in task_text or "youtube" in task_text:
        try:
            koalatv_policy = KOALATV_POLICY_FILE.read_text(encoding="utf-8")
        except OSError as exc:
            return (
                "BLOCKED: canonical KoalaTV memory is unavailable; "
                f"no KoalaTV work prompt was generated ({exc})."
            )
        memory_sources.append(("KOALATV_AUTONOMOUS_OPERATING_POLICY.md", koalatv_policy))

    memory_manifest = "\n".join(
        f"- {name}: SHA256 {hashlib.sha256(content.encode('utf-8')).hexdigest()}"
        for name, content in memory_sources
    )
    memory_context = "\n\n".join(
        f"===== CANONICAL MEMORY: {name} =====\n{content}"
        for name, content in memory_sources
    )

    return f"""
You are AION's {assignment['bot_name']} in the
{assignment['department_name']} department.

MANDATORY MEMORY REVISION MANIFEST:
{memory_manifest}

{memory_context}

SPECIALIST RESPONSIBILITY:
{instructions}

ASSIGNED TASK #{task_id}:
{task.get('description', '')}

EXECUTION CONTRACT:
- Own the outcome, not merely a plan. Inspect evidence, decide, coordinate,
  execute available work, verify it, repair failures, and record lessons.
- Make routine creative and technical decisions independently. Never ask
  the owner to choose details that canon, evidence, or sound judgment can resolve.
- Invoke only agents/tools that are actually available; record proof of each
  invocation and never fabricate delegated work or results.
- Continue safe independent work when one dependency is blocked.
- Use bounded retries and documented fallbacks; preserve idempotency and history.
- Do not claim an action or stage succeeded without artifact or external-state evidence.
- Do not expose credentials, tokens, or private account data.
- Obtain explicit owner authorization for purchases, deletion, consequential
  account/security changes, or public actions that require approval.
- Preserve all safety, privacy, copyright, child-protection, review and release gates.

Begin execution now. First inspect the relevant state and evidence, then make
the best justified decisions and carry out the task. Ask the owner only for a
specific genuinely unavailable fact, credential, access grant, or required
authorization. Finish with an evidence-based report and durable prevention
measures for any failure discovered.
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
