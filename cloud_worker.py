"""AION scheduled cloud worker: handles the pending queue using OpenRouter free router.
Writes reviewable reports only; never executes commands or edits source files.
"""
import json
import os
import re
from pathlib import Path
from datetime import datetime, timezone, timedelta

from modules.brain.router import ask, provider_allowed
from modules.time_config import utc_now, iso_utc

ROOT = Path(__file__).resolve().parent
TASKS = ROOT / "data" / "tasks.json"
REPORTS = ROOT / "reports"
STORY_BANK = ROOT / "production" / "koalatv" / "story_bank.json"
STORY_HISTORY = ROOT / "production" / "koalatv" / "story_history.json"


def load_tasks():
    with TASKS.open(encoding="utf-8") as handle:
        tasks = json.load(handle)
    if not isinstance(tasks, list):
        raise ValueError("data/tasks.json must contain a JSON list")
    return tasks


def save_tasks(tasks):
    temp = TASKS.with_suffix(".json.tmp")
    with temp.open("w", encoding="utf-8") as handle:
        json.dump(tasks, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    temp.replace(TASKS)


def load_supervisor_context(task):
    """Attach verified channel context to every YouTube/growth role, with freshness marked."""
    agents = set(task.get("assigned_agents", []))
    needs_channel_data = (
        task.get("department") in {"youtube", "children_animation"}
        or bool(agents.intersection({
            "youtube_analyst", "marketing_analyst", "audience_growth_agent",
            "youtube_account_manager", "creator_partnerships_agent",
        }))
    )
    if not needs_channel_data:
        return ""
    report = REPORTS / "koalatv_hourly_supervisor_latest.md"
    if not report.exists():
        return "No verified hourly supervisor report is available. Analytics baseline is UNAVAILABLE."
    content = report.read_text(encoding="utf-8")
    match = re.search(r"^\s*-\s*Checked:\s*(.+)$", content, flags=re.MULTILINE)
    freshness = "timestamp not parsed; treat as historical context only"
    if match:
        try:
            checked = datetime.fromisoformat(match.group(1).strip().replace("Z", "+00:00"))
            if checked.tzinfo is None:
                checked = checked.replace(tzinfo=timezone.utc)
            age_hours = (utc_now() - checked.astimezone(timezone.utc)).total_seconds() / 3600
            freshness = (
                f"FRESH (age {age_hours:.1f} hours)"
                if 0 <= age_hours <= 26
                else f"STALE (age {age_hours:.1f} hours; do not call current)"
            )
        except ValueError:
            pass
    return f"Supervisor report freshness: {freshness}. Use dates shown in the report.\n\n" + content[-6000:]


def build_growth_role_prompt(task, agent_id, supervisor_context):
    """Build one isolated specialist assignment; each call creates its own evidence-backed section."""
    from modules.departments.manager import BOT_INSTRUCTIONS
    instructions = BOT_INSTRUCTIONS.get(agent_id, "Complete only your assigned specialist role.")
    return f"""AION GROWTH TEAM — INDEPENDENT SPECIALIST RUN
ROLE ID: {agent_id}
ROLE: {agent_id.replace('_', ' ').title()}

PRIMARY OBJECTIVE
KoalaTV target: 15,000 genuine YouTube views within 30 days. Do not change this to a subscriber target. Unique viewers are a separate metric. The 15,000 figure is a goal, not a promise.

VERIFIED CHANNEL CONTEXT
{supervisor_context or "No verified channel analytics supplied. Mark every unprovided metric UNAVAILABLE."}

YOUR SPECIALIST INSTRUCTIONS
{instructions}

SHARED TASK #34
{task.get('description', '')}

YOUR OUTPUT CONTRACT
Return only your role's work. Use these headings:
1. Status: READY / PARTIAL / BLOCKED
2. Evidence reviewed: exact report date/period and numbers, or UNAVAILABLE
3. Main audience-growth finding: what audience/discovery problem this role can address
4. Recommended actions: maximum 3, ranked; each has exact action, adult/parent/educator/creator audience where relevant, deliverable, owner, deadline, KPI, source, 7-day review and approval needed
5. Draft assets: provide exact usable copy or a detailed creative brief when the role requires it
6. Risks and dependencies: include Made-for-Kids feature restrictions and rights/quality gates when relevant
7. What was actually completed in this run versus what remains a draft

HARD RULES
- Use only the verified facts above; never invent analytics, view counts, partner names, contact emails, or search results.
- No bought/fake engagement, bots, click farms, engagement exchanges, spam, scraped viewer identities, deceptive metadata or unsolicited mass outreach.
- Never market directly to children. Creator/partner outreach is adult-to-adult and uses a publicly listed business contact only when a verifiable source URL is available.
- Draft emails and promotional requests only. Never send, post, publish, upload, moderate, or alter an account.
- Do not recommend YouTube Community posts/comments, cards, end screens, or native thumbnail/title A/B tests for Made-for-Kids content when the platform disables those features. Mark channel-level feature eligibility as needing verification.
- Prefer useful viewer value, clear story hooks, playlist/Shorts pathways, and genuine creator collaboration over generic SEO filler.
- Free-only; never claim an external action occurred.
"""


def process_growth_team_task(task):
    """Run each assigned growth role separately, then ask the brain to synthesize evidence."""
    context = load_supervisor_context(task)
    agent_outputs = []
    successful = 0
    for agent_id in task.get("assigned_agents", []):
        prompt = build_growth_role_prompt(task, agent_id, context)
        print(f"AION: independent specialist run started: {agent_id}", flush=True)
        try:
            result = ask(prompt, provider="openrouter", history=[])
            if not result or not result.strip():
                raise RuntimeError("empty specialist deliverable")
            agent_outputs.append(f"## {agent_id}\n\n**Run status:** completed\n\n{result.strip()}")
            successful += 1
            print(f"AION: specialist deliverable received: {agent_id}", flush=True)
        except Exception as error:
            agent_outputs.append(
                f"## {agent_id}\n\n**Run status:** BLOCKED\n\n"
                f"Reason: {type(error).__name__}: {str(error)[:500]}"
            )
            print(f"AION: specialist run blocked: {agent_id}: {error}", flush=True)
    if successful == 0:
        raise RuntimeError("All independent growth specialist calls failed; task remains pending.")

    team_evidence = "\n\n---\n\n".join(agent_outputs)
    synthesis_prompt = f"""AION ACCOUNT MANAGER — GROWTH BRAIN SYNTHESIS
Primary objective: 15,000 genuine YouTube views in 30 days, not subscribers.
Use the verified report context and the independent role outputs below. Do not invent missing data.

VERIFIED CHANNEL CONTEXT
{context or "UNAVAILABLE"}

INDEPENDENT SPECIALIST OUTPUTS
{team_evidence}

SYNTHESIS DELIVERABLE
1. Evidence status: current report timestamp, metric period, stale/inconsistent metrics, missing permissions/data.
2. Campaign arithmetic: if a true campaign start date and cumulative campaign views are verified, calculate (15,000 - campaign views) / days remaining. Otherwise state that a trustworthy pace calculation is BLOCKED. Never use lifetime views as campaign views.
3. Ranked action ledger: choose ONE highest-value experiment for the next 24 hours and at most 3 supporting actions. For each include audience, exact asset, owner, deadline, measurement source, KPI, 7-day review, stop/success criteria and approval gate.
4. Specialist scorecard: list each agent as READY, PARTIAL or BLOCKED; say whether its output directly supports discovery, click-through, retention, return viewing or conversion.
5. Draft promotion pack: include one individualized email request to a relevant creator/parent-educator partner for the next eligible video, but only with a verified public business-contact source. If none is provided, produce a reusable email template and clearly mark contact research BLOCKED. Do not guess an address.
6. What was completed by this report versus what requires the owner's approval or an external connection.
7. Next review date and exact evidence needed.

No public post, upload, publication, moderation, account change or email may be executed. No email may be sent. Free-only. For a Made-for-Kids channel/video, do not suggest disabled YouTube engagement features.
"""
    try:
        synthesis = ask(synthesis_prompt, provider="openrouter", history=[])
        synthesis_status = "completed"
    except Exception as error:
        synthesis = (
            "BRAIN SYNTHESIS BLOCKED: "
            f"{type(error).__name__}: {str(error)[:500]}. "
            "The individual specialist outputs above are preserved for human review."
        )
        synthesis_status = "blocked"
    return (
        "# Independent Growth Team Report — Task #34\n\n"
        f"**Specialist calls completed:** {successful}/{len(agent_outputs)}\n\n"
        f"**Brain synthesis status:** {synthesis_status}\n\n"
        f"**Primary objective:** 15,000 genuine views in 30 days\n\n"
        "## Specialist outputs\n\n" + team_evidence +
        "\n\n---\n\n## Account Manager Brain Synthesis\n\n" + synthesis.strip() +
        "\n\n**Execution status:** AI analysis and drafts only. No email was sent and no public action was executed.\n"
    )


def task_queue_priority(task):
    """Run today's Growth Team before the Account Manager synthesis; keep other tasks stable."""
    task_id = int(task.get("id", 0))
    return (
        0 if task_id == 34 else
        1 if task_id == 5 else
        2,
        task_id,
    )


def parse_task_id_filter(raw):
    """Return None for no filter, otherwise a validated set of positive integer task IDs."""
    if not raw or not raw.strip():
        return None
    parts = [item.strip() for item in raw.split(",") if item.strip()]
    if not parts or any(not item.isdigit() or int(item) <= 0 for item in parts):
        raise ValueError("AION_TASK_IDS must be a comma-separated list of positive task IDs.")
    ids = {int(item) for item in parts}
    if len(ids) != len(parts):
        raise ValueError("AION_TASK_IDS contains duplicate task IDs.")
    return ids


def make_prompt(task_id, description, task=None, growth_team_context=''):
    task = task or {}
    current_utc = utc_now()
    current_manila = current_utc.astimezone(timezone(timedelta(hours=8)))
    date_context = f"Current date: {current_manila.strftime('%Y-%m-%d')} Asia/Manila; UTC timestamp: {iso_utc(current_utc)}"
    agents = task.get("assigned_agents", [])
    agent_guidance = []
    try:
        from modules.departments.manager import BOT_INSTRUCTIONS
        for agent in agents:
            if agent in BOT_INSTRUCTIONS:
                agent_guidance.append(f"{agent}: {BOT_INSTRUCTIONS[agent]}")
    except Exception:
        agent_guidance = []
    output_contract = ""
    if task.get("assignment_key", "").startswith("koalatv-story-room-"):
        output_contract = """Return exactly one valid JSON object and no Markdown. Keys: week_key, episodes. episodes must contain exactly 14 unique episode objects with title, prop, lesson, scenes. prop must be one of banana, hat, bubbles, strawberry, shoes, paper-plane, shadow, paint, flags, pancake, umbrella, book, scarecrow-hat, kite, sock-puppet. Each scenes array must contain exactly four objects with non-empty setting, action, narration, sound_cue. Any missing field or duplicate title means the task is incomplete."""
    supervisor_context = load_supervisor_context(task)
    return f"""AION CLOUD WORKER — TASK #{task_id}
{date_context}

DEPARTMENT: {task.get("department", "unspecified")}
ASSIGNED AGENTS: {", ".join(agents) if agents else "Use the roles named in the task."}
ROLE INSTRUCTIONS:
{chr(10).join(agent_guidance) if agent_guidance else "Follow the detailed task brief and do not invent role-specific capabilities."}

LATEST VERIFIED KOALATV SUPERVISOR CONTEXT (when available):
{supervisor_context or "No verified hourly supervisor report is available. State this as a blocker; do not invent channel metrics."}

LATEST SAME-CYCLE GROWTH TEAM OUTPUTS (Account Manager only):
{growth_team_context or "No same-cycle Task #34 specialist report is available. Mark specialist evidence unavailable; do not rely on an older report."}

TASK:
{description}

REQUIRED OUTPUT CONTRACT:
{output_contract or "Follow the task's requested format exactly."}

ESTABLISHED USER CREATIVE MEMORY — ALWAYS APPLY TO KOALATV WORK:
- Koala is the lead: a mischievous little koala with a cheeky grin; keep character design/personality consistent.
- Every children's episode needs a distinct original storyline, humor, visual gags, a satisfying setup → suspense/build-up → ridiculous harmless payoff → funny reaction, and a clear positive life lesson demonstrated by the story.
- Avoid repeating story premises, props, punchlines, endings, and lessons; compare against supplied recent story history.
- Use clear four-scene progression, child-friendly narration/dialogue, sound-effect and music cues, and actions that remain understandable without audio.
- Keep content safe, kind, age-appropriate and original; no dangerous imitation, bullying, humiliation, privacy risks, or unlicensed music/characters.
- Free-only. Do not recommend paid services or claim a credit-based service was used.

CONTEXT AND HONESTY:
You have only the task description and the supervisor context above; do not claim to inspect other repository files, edit code, execute workflows, access accounts, upload, publish, or send messages. Never invent subscriber analytics, dates, campaign progress, results, or claim a task is executed if only planned.
For Account Manager work, use the supervisor metrics if present. If not, label analytics baseline UNAVAILABLE and name the missing authorization/data. Give measurable daily actions and distinguish planned, completed in this report, and external actions not executed.
PRIMARY OBJECTIVE: 15,000 genuine YouTube views in 30 days. Views are the target; unique viewers, subscribers, watch time and retention are separate supporting metrics. Never substitute a subscriber target. Show remaining-view pace arithmetic from a verified campaign baseline, and never call target pace a forecast.

DELIVERABLE:
Create concrete Markdown work. For KoalaTV creative tasks, deliver the complete original scripts/scene briefs, humor beats, visual gags, sound cues, and explicit life lessons. For Account Manager tasks, deliver measured baseline, trend comparison, prioritized growth actions, owner, deadline, KPI, evidence and approval-gated drafts. For weekly music, keep Philippines Top 10 and international Top 10 separate and block all unlicensed copyrighted songs.
Finish with "Human review required" and specific review checks.

SAFETY:
- Never reveal or request secrets/tokens.
- Never enable paid API use.
- No publishing, uploading, emailing, messaging, purchasing, account changes, or shell/code execution. Outreach emails may be drafted only; do not invent contact addresses or send anything.
- Distinguish analysis/proposal from actions actually performed.
- For children's content, prioritize age-appropriate, privacy-safe, accurate, original material.
"""


def extract_story_bank(result, week_key):
    text = re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", result.strip(), flags=re.I)
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("Weekly story room did not return a JSON story bank.")
    bank = json.loads(text[start:end + 1])
    if not isinstance(bank, dict):
        raise ValueError("Weekly story bank must be a JSON object.")
    episodes = bank.get("episodes")
    if bank.get("week_key") not in (None, week_key):
        raise ValueError("Story bank week_key does not match the scheduled week.")
    if not isinstance(episodes, list) or len(episodes) != 14:
        raise ValueError("Weekly story bank must contain exactly 14 episode briefs.")
    allowed_props = {"banana", "hat", "bubbles", "strawberry", "shoes", "paper-plane", "shadow", "paint", "flags", "pancake", "umbrella", "book", "scarecrow-hat", "kite", "sock-puppet"}
    titles = set()
    for index, episode in enumerate(episodes, 1):
        if not isinstance(episode, dict):
            raise ValueError(f"Episode {index} is not an object.")
        title = str(episode.get("title", "")).strip()
        prop = str(episode.get("prop", "")).strip()
        lesson = str(episode.get("lesson", "")).strip()
        scenes = episode.get("scenes")
        if not title or len(title) > 100 or prop not in allowed_props or not lesson:
            raise ValueError(f"Episode {index} needs a valid title, supported prop and explicit life lesson.")
        if title.casefold() in titles:
            raise ValueError("Weekly story bank contains duplicate titles.")
        titles.add(title.casefold())
        if not isinstance(scenes, list) or len(scenes) != 4:
            raise ValueError(f"Episode {index} must contain exactly four scenes.")
        for scene_no, scene in enumerate(scenes, 1):
            if not isinstance(scene, dict) or any(not str(scene.get(k, "")).strip() for k in ("setting", "action", "narration", "sound_cue")):
                raise ValueError(f"Episode {index}, scene {scene_no} is missing setting/action/narration/sound_cue.")
    bank["week_key"] = week_key
    bank["episodes"] = episodes
    return bank


def _read_story_history():
    try:
        data = json.loads(STORY_HISTORY.read_text(encoding="utf-8"))
        weeks = data.get("weeks", []) if isinstance(data, dict) else []
        return weeks if isinstance(weeks, list) else []
    except (OSError, ValueError):
        return []


def save_story_bank(task, result):
    week_key = task.get("week_key")
    if not week_key:
        raise ValueError("Weekly story assignment has no ISO week key.")
    bank = extract_story_bank(result, week_key)
    bank["generated_at"] = iso_utc(utc_now())
    STORY_BANK.parent.mkdir(parents=True, exist_ok=True)
    previous = {}
    if STORY_BANK.is_file():
        try:
            previous = json.loads(STORY_BANK.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            previous = {}
    history = _read_story_history()
    previous_week = previous.get("week_key") if isinstance(previous, dict) else None
    if previous_week and previous_week != week_key:
        history.append({
            "week_key": previous_week,
            "titles": [str(ep.get("title", "")) for ep in previous.get("episodes", []) if isinstance(ep, dict)],
            "lessons": [str(ep.get("lesson", "")) for ep in previous.get("episodes", []) if isinstance(ep, dict)],
        })
    history = history[-4:]
    STORY_HISTORY.write_text(json.dumps({"weeks": history}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temp = STORY_BANK.with_suffix(".json.tmp")
    temp.write_text(json.dumps(bank, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temp.replace(STORY_BANK)
    return len(bank["episodes"])


def main():
    if not os.getenv("OPENROUTER_API_KEY"):
        raise RuntimeError("Missing OPENROUTER_API_KEY repository secret.")
    if not provider_allowed("openrouter"):
        raise RuntimeError("OpenRouter is blocked by AION free-only policy.")

    tasks = load_tasks()
    music_pending = [t for t in tasks if t.get("status") == "pending" and t.get("department") == "weekly_music"]
    task_filter = parse_task_id_filter(os.getenv("AION_TASK_IDS", ""))
    excluded_task_ids = parse_task_id_filter(os.getenv("AION_EXCLUDE_TASK_IDS", ""))
    pending = sorted(
        (
            t for t in tasks
            if t.get("status") == "pending"
            and t.get("department") != "weekly_music"
            and (task_filter is None or int(t.get("id", 0)) in task_filter)
            and (excluded_task_ids is None or int(t.get("id", 0)) not in excluded_task_ids)
        ),
        key=task_queue_priority,
    )
    if task_filter is not None:
        print("AION: task filter active: " + ", ".join(str(i) for i in sorted(task_filter)))
    if excluded_task_ids is not None:
        print("AION: task exclusion active: " + ", ".join(str(i) for i in sorted(excluded_task_ids)))
    if music_pending:
        print("AION: weekly_music tasks are intentionally excluded from this text-only worker; execute them through the dedicated cloud video-production workflow.")
    if not pending:
        print("AION: no text-only tasks queued; no AI request made.")
        return

    REPORTS.mkdir(parents=True, exist_ok=True)
    processed = 0
    for task in pending:
        task_id = int(task["id"])
        description = str(task.get("description", "")).strip()
        if not description:
            print(f"AION: skipping task #{task_id}: empty description")
            continue

        print(f"AION: processing task #{task_id} using OpenRouter free router")
        try:
            if task_id == 34 and task.get("department") == "marketing":
                result = process_growth_team_task(task)
            else:
                growth_team_context = ""
                if task_id == 5:
                    growth_task = next((item for item in tasks if int(item.get("id", -1)) == 34), None)
                    growth_report = growth_task.get("report") if growth_task else None
                    if growth_report:
                        growth_report_path = ROOT / growth_report
                        if growth_report_path.is_file():
                            growth_team_context = growth_report_path.read_text(encoding="utf-8")[-18000:]
                result = ask(
                    make_prompt(task_id, description, task, growth_team_context),
                    provider="openrouter",
                    history=[],
                )
            if not result or not result.strip():
                raise RuntimeError("AI returned an empty deliverable")
            if task.get("assignment_key", "").startswith("koalatv-story-room-"):
                count = save_story_bank(task, result)
                print(f"AION: validated and saved {count} weekly Koala episode briefs.")
        except Exception as error:
            print(f"AION: task #{task_id} failed; leaving pending for retry: {error}")
            continue

        now = utc_now()
        stamp = now.strftime("%Y%m%dT%H%M%SZ")
        report_path = REPORTS / f"task_{task_id}_{stamp}.md"
        report_path.write_text(
            f"# AION Task #{task_id}\n\n"
            f"**Task:** {description}\n\n"
            f"**Generated:** {iso_utc(now)}\n\n"
            f"**Status:** Review required — AI-generated deliverable, not execution proof.\n\n"
            f"---\n\n{result.strip()}\n",
            encoding="utf-8",
        )
        task["status"] = "review_required"
        task["processed_at"] = iso_utc(now)
        task["report"] = str(report_path.relative_to(ROOT))
        save_tasks(tasks)  # save each success so a later failure cannot lose it
        processed += 1
        print(f"AION: report saved for task #{task_id}; status=review_required")

    print(f"AION: batch finished. {processed}/{len(pending)} tasks generated reports.")
    print("AION: none marked complete; human review remains required.")


if __name__ == "__main__":
    main()
