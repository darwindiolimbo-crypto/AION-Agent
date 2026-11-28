"""Generate two KoalaTV four-part episode production packs per day.

This is a text-production pipeline only. It does not render video, upload, or
publish. Those steps require an available video generator/editor and approval.
"""
import os
import json
from datetime import timedelta
from pathlib import Path

from modules.brain.router import ask, provider_allowed
from modules.time_config import local_now, next_production_date

ROOT = Path(__file__).resolve().parent
OUTPUT_DIR = ROOT / "production" / "daily"
CHARACTER_MEMORY_FILE = ROOT / "memory" / "KOALA_CHARACTER.md"


def load_character_memory():
    if not CHARACTER_MEMORY_FILE.exists():
        raise RuntimeError(f"Missing required Koala character memory: {CHARACTER_MEMORY_FILE}")
    return CHARACTER_MEMORY_FILE.read_text(encoding="utf-8").strip()
EPISODES_PER_DAY = 2
PARTS_PER_EPISODE = 4


def run_role(role, instructions):
    character_memory = load_character_memory()
    prompt = f"""AION / KOALATV SPECIALIST: {role}

PERSISTENT CHARACTER MEMORY — FOLLOW AS CANON:
{character_memory}

PROJECT RULES:
- Lead character: Koala, a mischievous little koala.
- Audience: children ages 3–8; warm, funny, gentle, age-appropriate.
- Original stories and characters only; do not imitate copyrighted franchises.
- No dangerous imitation, frightening violence, bullying, or unsafe challenges.
- Deliver concrete production-ready text, not vague advice.

ASSIGNMENT:
{instructions}

Return clear Markdown. Do not claim to render or upload any video.
"""
    result = ask(prompt, provider="openrouter", history=[])
    if not result or not result.strip():
        raise RuntimeError(f"{role} returned an empty result")
    return result.strip()


def build_episode(date_label, episode_number):
    load_character_memory()  # Fail closed if the persistent character canon is missing.
    header = (
        f"# KoalaTV Daily Production — {date_label} — Episode {episode_number}\n\n"
        f"**Target structure:** exactly {PARTS_PER_EPISODE} parts/scenes\n"
        "**Lead character:** mischievous little Koala; funny, harmless troublemaker\n"
        "**Pipeline status:** text production pack; video not rendered\n"
    )

    script = run_role(
        "Children's Scriptwriter",
        f"Create Episode {episode_number} for {date_label}. Invent a fresh, funny "
        "Koala adventure. Write a complete short episode with a title, one-sentence "
        "premise, and exactly four numbered parts. For every part include action, "
        "dialogue/narration, and a clear transition. Make the ending satisfying."
    )

    storyboard = run_role(
        "Storyboard and Scene Producer",
        "Convert this approved-draft script into exactly four production parts. "
        "For each part give: scene purpose, setting, character blocking, camera "
        "framing/movement, visual-generation prompt, motion prompt, narration/dialogue, "
        "sound effects, and continuity notes. Keep Koala's design consistent.\n\n"
        "SCRIPT:\n" + script
    )

    editor = run_role(
        "Video Editor",
        "Create a practical four-part edit plan from this script and storyboard. "
        "Include suggested duration per part, transitions, narration placement, "
        "music/sound cues, subtitle notes, and export checklist. Do not invent "
        "existing media assets.\n\nSCRIPT:\n" + script +
        "\n\nSTORYBOARD:\n" + storyboard
    )

    safety = run_role(
        "Child Safety and Quality Reviewer",
        "Audit the script, storyboard, and edit plan for age suitability, physical "
        "safety, emotional tone, factual claims, privacy, originality, and copyright. "
        "List pass/fail findings and exact corrections. Finish with DECISION: APPROVED "
        "only if all checks pass; otherwise finish with DECISION: REVISIONS REQUIRED. "
        "Never falsely mark unverified items as passed.\n\n"
        "SCRIPT:\n" + script + "\n\nSTORYBOARD:\n" + storyboard +
        "\n\nEDIT PLAN:\n" + editor
    )

    metadata = run_role(
        "SEO Specialist",
        "Prepare a complete proposed YouTube metadata package based on the actual "
        "script and four-part storyboard: title (1-100 characters), accurate "
        "description, relevant comma-separated tags, numeric YouTube category ID, "
        "and a detailed thumbnail brief. Do not claim a thumbnail image exists; "
        "provide a production brief. Finish with DECISION: APPROVED or "
        "DECISION: REVISIONS REQUIRED.\n\nSCRIPT:\n" + script +
        "\n\nSTORYBOARD:\n" + storyboard
    )

    story_review = run_role(
        "Story and Continuity Editor",
        "Independently compare the proposed metadata against the actual script and "
        "four-part storyboard. Check title/description accuracy, tag relevance, "
        "category ID validity as a numeric ID, and thumbnail truthfulness. Finish "
        "with DECISION: APPROVED or DECISION: REVISIONS REQUIRED.\n\nMETADATA:\n" +
        metadata + "\n\nSCRIPT:\n" + script + "\n\nSTORYBOARD:\n" + storyboard
    )

    growth_review = run_role(
        "Audience Growth Agent",
        "Independently review the proposed title, description, tags and thumbnail "
        "brief for audience relevance, clarity, discoverability and honesty. Do not "
        "recommend misleading clickbait or keyword stuffing. Finish with DECISION: "
        "APPROVED or DECISION: REVISIONS REQUIRED.\n\nMETADATA:\n" + metadata
    )

    approvals = {
        "child_safety_reviewer": "approved" if "DECISION: APPROVED" in safety.upper()
            else "revisions_required",
        "seo_specialist": "approved" if "DECISION: APPROVED" in metadata.upper()
            else "revisions_required",
        "story_editor": "approved" if "DECISION: APPROVED" in story_review.upper()
            else "revisions_required",
        "audience_growth_agent": "approved" if "DECISION: APPROVED" in growth_review.upper()
            else "revisions_required",
    }
    metadata_gate = (
        "AGENT REVIEWS PASSED" if all(value == "approved" for value in approvals.values())
        else "REVISIONS REQUIRED"
    )

    return (
        header + "\n## 1. Scriptwriter Output\n\n" + script +
        "\n\n## 2. Storyboard / Scene Producer Output\n\n" + storyboard +
        "\n\n## 3. Video Editor Output\n\n" + editor +
        "\n\n## 4. Child Safety / Quality Review\n\n" + safety +
        "\n\n## 5. SEO Metadata Package\n\n" + metadata +
        "\n\n## 6. Story / Metadata Review\n\n" + story_review +
        "\n\n## 7. Audience Growth Metadata Review\n\n" + growth_review +
        "\n\n## Agent Review Gate: " + metadata_gate + "\n\n" +
        json.dumps(approvals, indent=2) +
        "\n\n## Final Gate\n\n"
        "- This pack contains four planned parts, not rendered video files.\n"
        "- Agent metadata reviews are recorded above; the final upload approval record must be bound to the exact rendered MP4 and exact metadata hashes.\n"
        "- No upload is allowed if any required specialist review is missing or rejected.\n"
    )


def main():
    if not os.getenv("OPENROUTER_API_KEY"):
        raise RuntimeError("Missing OPENROUTER_API_KEY repository secret.")
    if not provider_allowed("openrouter"):
        raise RuntimeError("OpenRouter is blocked by AION free-only policy.")

    # Evening run prepares tomorrow's episodes before the 08:00/09:00 releases.
    date_label = next_production_date().strftime("%Y-%m-%d")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output = OUTPUT_DIR / f"koalatv_{date_label}.md"

    if output.exists():
        print(f"AION: daily production pack already exists: {output}")
        return

    sections = [
        f"# KoalaTV — Daily Production Pack — {date_label}",
        "",
        f"Target: {EPISODES_PER_DAY} episodes × {PARTS_PER_EPISODE} parts each.",
        "Provider: OpenRouter free router only.",
        "This workflow creates scripts and production instructions, not video files.",
        "",
    ]
    for episode_number in range(1, EPISODES_PER_DAY + 1):
        print(f"AION: sequential specialist pipeline for episode {episode_number}")
        sections.append(build_episode(date_label, episode_number))

    output.write_text("\n\n---\n\n".join(sections) + "\n", encoding="utf-8")
    print(f"AION: saved daily production pack: {output}")
    print("AION: human review required; no video rendered or published.")


if __name__ == "__main__":
    main()
