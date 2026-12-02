---
name: brainstorming
description: Use when designing a non-trivial AION feature or changing workflow behavior.
---
# AION Brainstorming

1. Read the request, prior decisions, existing code and relevant files before asking questions.
2. If the goal and constraints are already explicit, proceed with sensible implementation defaults; do not stall with unnecessary questions.
3. If a decision materially changes the architecture or output and is genuinely missing, ask one focused question.
4. State the outcome, non-goals, success evidence and constraints. Consider existing AION components before adding new infrastructure.
5. Compare viable approaches briefly; prefer the smallest approach that fits AION's Python worker, Workplace, task state and memory.
6. Record important design choices and unresolved dependencies in a short design note before a multi-file implementation.
7. The user request and owner policies outrank this skill. Never add a paid provider, new branch, worktree or destructive cleanup as an assumed choice.
