"""AION scheduled cloud worker: handles the pending queue using Gemini primary with configured free fallbacks.
Writes reviewable reports only; never executes commands or edits source files.
"""
import json
import os
import re
from pathlib import Path
from datetime import timezone, timedelta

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


def make_prompt(task_id, description, task=None):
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
    supervisor_context = ""
    if task.get("department") in {"youtube", "children_animation"}:
        report = REPORTS / "koalatv_hourly_supervisor_latest.md"
        if report.exists():
            supervisor_context = report.read_text(encoding="utf-8")[-7000:]
    return f"""AION CLOUD WORKER — TASK #{task_id}
{date_context}

DEPARTMENT: {task.get("department", "unspecified")}
ASSIGNED AGENTS: {", ".join(agents) if agents else "Use the roles named in the task."}
ROLE INSTRUCTIONS:
{chr(10).join(agent_guidance) if agent_guidance else "Follow the detailed task brief and do not invent role-specific capabilities."}

LATEST VERIFIED KOALATV SUPERVISOR CONTEXT (when available):
{supervisor_context or "No verified hourly supervisor report is available. State this as a blocker; do not invent channel metrics."}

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
The 10,000–15,000 net subscriber goal over 30 days is ambitious, not guaranteed. Show target pace arithmetic, never call it a forecast.

DELIVERABLE:
Create concrete Markdown work. For KoalaTV creative tasks, deliver the complete original scripts/scene briefs, humor beats, visual gags, sound cues, and explicit life lessons. For Account Manager tasks, deliver measured baseline, trend comparison, prioritized growth actions, owner, deadline, KPI, evidence and approval-gated drafts. For weekly music, keep Philippines Top 10 and international Top 10 separate and block all unlicensed copyrighted songs.
Finish with "Human review required" and specific review checks.

SAFETY:
- Never reveal or request secrets/tokens.
- Never enable paid API use.
- No publishing, uploading, messaging, purchasing, account changes, or shell/code execution.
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



def load_episode2_brain_context():
    """Read canonical project memory from the checked-out repository before any Episode 2 prompt."""
    required = [
        ROOT / "memory" / "KOALATV_AUTONOMOUS_OPERATING_POLICY.md",
        ROOT / "memory" / "AION_AUTONOMOUS_OPERATING_STANDARD.md",
    ]
    sections = []
    for path in required:
        if not path.is_file():
            raise RuntimeError(f"MANDATORY BRAIN FILE MISSING; no prompt may be generated: {path.relative_to(ROOT)}")
        content = path.read_text(encoding="utf-8").strip()
        if not content:
            raise RuntimeError(f"MANDATORY BRAIN FILE EMPTY; no prompt may be generated: {path.relative_to(ROOT)}")
        sections.append(f"\n===== CANONICAL MEMORY: {path.relative_to(ROOT)} =====\n{content}")

    optional = [
        ROOT / "production" / "koalatv" / "story_bank.json",
        ROOT / "production" / "koalatv" / "story_history.json",
        REPORTS / "task_2_20261129T011525Z.md",
    ]
    for path in optional:
        if path.is_file():
            sections.append(f"\n===== PROJECT HISTORY: {path.relative_to(ROOT)} =====\n{path.read_text(encoding='utf-8').strip()}")
    return "\n".join(sections)


def run_independent_specialists(task_id, description, task):
    """Invoke each assigned specialist in a separate provider request and preserve every response."""
    from modules.departments.manager import BOT_INSTRUCTIONS
    assigned = task.get("assigned_agents", [])
    if not assigned:
        raise RuntimeError("Independent-agent task has no assigned_agents list.")
    # Brain retrieval is a hard prerequisite, not a generic prompt summary.
    brain_context = load_episode2_brain_context()
    innovation_directive = """INNOVATION AND CREATIVE OWNERSHIP:
Do not wait for the owner to invent the story, moral, joke, prop or camera plan.
Think independently, compare multiple genuinely different concepts internally,
and choose the strongest original idea using child comprehension, comedic
surprise, visual clarity, emotional warmth, production feasibility and replay
value. Do not imitate Episode 3's honey theft/chase, bees, hive, or its punchline.
Use Episode 3 only as a cinematography-quality reference (dynamic framing,
precise timing, coherent multi-shot action). Make Episode 2 recognizably part
of KoalaTV through the canonical koala character and series identity, while
making its premise, comedic mechanism, prop, escalation and payoff distinct.
Challenge weak ideas; explain why the selected approach is stronger. Build
humor from character behavior and visual cause-and-effect, not random chaos.
The lesson must be demonstrated by the koala's choice and consequence, never
tacked on as a lecture. Deliver generator-ready detail, not vague advice."""
    outputs = []
    for role in assigned:
        guidance = BOT_INSTRUCTIONS.get(role)
        if not guidance:
            print(f"AION: skipping specialist without canonical instruction: {role}")
            continue
        prompt = f"""AION INDEPENDENT SPECIALIST — {role}
TASK #{task_id}: {description}

CANONICAL ROLE INSTRUCTION:
{guidance}

CANONICAL BRAIN — RETRIEVED FROM THE CHECKED-OUT REPOSITORY BEFORE THIS CALL:
{brain_context}

MANDATORY CREATIVE STANDARD:
{innovation_directive}

Episode 2 remediation: create a genuinely new coherent story, not an Episode 3
copy. Episode 3 reference style may inform cinematography only. Keep character,
setting, props, lighting and screen direction consistent. Give actionable
scene-level details, narration and sound cues. No unsafe imitation, copyrighted
characters/music, or unsupported claims about assets/rendering/review/upload.

Your assignment is ONLY your specialist responsibility. State assumptions,
specific deliverables, risks, and concrete recommendations. Do not impersonate
other agents or claim their work is complete.
"""
        answer = ask(prompt, provider="auto", history=[])
        if not answer or not answer.strip():
            raise RuntimeError(f"{role} returned an empty response.")
        outputs.append({"agent": role, "output": answer.strip()})
        print(f"AION: independent specialist completed: {role}", flush=True)

    synthesis_prompt = f"""AION STORY ROOM — INDEPENDENT SYNTHESIS
You must use the same canonical brain context retrieved before specialist
execution. Do not overwrite canon; record any proposed memory improvement
separately for later review. Make a creative decision, do not ask the owner
to choose between concepts.

CANONICAL BRAIN:
{brain_context}

INNOVATION STANDARD:
{innovation_directive}

Combine the actual specialist submissions below into one production-ready
Episode 2 remediation package. Resolve contradictions explicitly. Preserve
strong creative ideas; reject unsafe, incoherent, derivative or technically
unachievable suggestions. Do not invent approvals or claim a render exists.

Requirements: one Episode 2 only, exactly four connected scenes; consistent
mischievous baby koala; original child-safe funny plot with setup, suspense,
escalation, ridiculous harmless payoff, expressive reaction and meaningful
lesson demonstrated by action. Deliver a detailed video-generation master
prompt, scene-by-scene camera/action/continuity, narration/dialogue, sound
cues, negative prompt, long-form and separate 9:16 Shorts adaptation notes,
and a QC checklist. Episode 3's Honey Heist is only a reference for energetic
multi-shot cinematography, not a story to duplicate.

SPECIALIST SUBMISSIONS (verbatim):
{json.dumps(outputs, ensure_ascii=False)}
"""
    final = ask(synthesis_prompt, provider="auto", history=[])
    if not final or not final.strip():
        raise RuntimeError("Independent synthesis returned an empty final package.")
    return outputs, final.strip()

def main():
    if not os.getenv("GEMINI_API_KEY") and not os.getenv("OPENROUTER_API_KEY"):
        raise RuntimeError("Missing Gemini primary and OpenRouter fallback credentials.")
    if not provider_allowed("openrouter"):
        raise RuntimeError("OpenRouter is blocked by AION free-only policy.")

    tasks = load_tasks()
    music_pending = [t for t in tasks if t.get("status") == "pending" and t.get("department") == "weekly_music"]
    pending = sorted(
        (t for t in tasks
         if t.get("department") != "weekly_music"
         and (t.get("status") == "pending"
              or (t.get("status") == "failed_release" and t.get("priority") == "P0"
                  and t.get("id") == 2 and t.get("remediation_enabled") is True))),
        key=lambda t: (0 if t.get("status") == "failed_release" else 1, int(t.get("id", 0))),
    )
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

        print(f"AION: processing task #{task_id} using Gemini primary with configured free fallbacks")
        try:
            if task.get("status") == "failed_release" and task.get("remediation_enabled") is True:
                specialist_outputs, result = run_independent_specialists(task_id, description, task)
                stamp_agents = REPORTS / f"task_{task_id}_{utc_now().strftime('%Y%m%dT%H%M%SZ')}_agents.json"
                stamp_agents.write_text(json.dumps({
                    "task_id": task_id,
                    "generated_at": iso_utc(utc_now()),
                    "execution_mode": "independent_provider_calls",
                    "agents": specialist_outputs,
                    "agent_count": len(specialist_outputs),
                }, indent=2, ensure_ascii=False) + "\\n", encoding="utf-8")
            else:
                result = ask(make_prompt(task_id, description, task), provider="auto", history=[])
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
