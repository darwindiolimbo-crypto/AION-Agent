---
name: subagent-driven-development
description: Use when AION can delegate bounded independent work to named specialist agents.
---
# AION Specialist-Driven Development

- Dispatch one specialist per independent domain with task ID, role, exact scope, inputs, constraints, expected output and evidence requirements.
- A specialist receives only the context it needs, including approved memory and relevant prior handoffs.
- Ask specialists to report findings, actions actually performed, artifacts, evidence, blockers and one next owner.
- Review each handoff against the task brief and source evidence before integrating it.
- Do not claim a specialist ran without a persisted execution receipt.
- Do not parallelize shared-file writes, production queue mutations or dependent steps. Serialize those operations.
- If AION lacks a real subagent execution tool for a role, report that limitation; a role prompt alone is not proof of independent execution.
