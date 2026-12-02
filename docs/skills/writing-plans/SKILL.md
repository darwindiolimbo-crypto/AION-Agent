---
name: writing-plans
description: Use for multi-step AION changes, migrations, pipelines and coordinated agent work.
---
# AION Writing Plans

Create a concise ordered plan with:
- Goal, architecture, constraints and non-goals.
- Exact repository paths and public interfaces to change.
- One accountable owner per step; dependencies and safe parallel boundaries.
- Concrete outputs and acceptance criteria, including required evidence.
- Failure modes, rollback/recovery approach that preserves runtime data.
- Verification that is permitted by owner policy.

Keep each step independently reviewable. Include tests only when authorized; never prescribe smoke tests. Do not use feature branches, pull requests or worktrees: repository work stays on `main`. Save substantial plans under `docs/superpowers/plans/`. A plan is not proof of execution.
