---
name: writing-skills
description: Use when adding, revising or registering reusable AION workflow skills.
---
# AION Skill Authoring

A skill must teach a reusable technique, pattern or reference—not narrate one incident.
- Give it a stable kebab-case ID, a clear trigger description and concise actionable steps.
- Register it in `data/skill_registry.json` and add its instruction under `docs/skills/<id>/SKILL.md`.
- Keep instructions compatible with AION owner policy, permissions and actual available tools.
- Prefer one strong example and explicit failure boundaries over long generic prose.
- Avoid duplicated or contradictory rules. Skills are guidance, not permissions.
- Validate registry IDs against `modules/skills/engine.py`; unknown or disabled skills must not load.
- Do not claim skill pressure-testing or tests were run unless they were actually authorized and executed.
