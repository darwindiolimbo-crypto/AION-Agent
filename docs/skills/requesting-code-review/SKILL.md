---
name: requesting-code-review
description: Use before integrating substantial AION code changes or security-sensitive workflow edits.
---
# AION Requesting Code Review

Provide an independent reviewer the exact base and head commits, diff, intended behavior, constraints and relevant verification evidence. Ask for findings ranked by severity, with file/line references and concrete failure scenarios. Review correctness, permissions, secrets, concurrency, persistence, compatibility and misleading status claims.

AION uses `main` only; do not create a review branch or pull request. Review can be recorded as an internal handoff. Do not claim review occurred unless a real reviewer result is persisted.
