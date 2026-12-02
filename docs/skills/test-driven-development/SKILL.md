---
name: test-driven-development
description: Use when implementing or fixing AION code and focused automated tests are authorized.
---
# AION Test-Driven Development

When the owner authorizes tests, prefer a focused regression test that captures the defect, implement the smallest fix, then run the focused test and any required related suite. Do not claim a test passed without fresh execution evidence.

AION owner constraints override upstream defaults:
- Never run smoke tests.
- Do not run tests merely because this skill exists; run only tests the owner authorized.
- Do not create test media, upload test videos or mutate production queues as a test.
- Preserve runtime files and credentials.
- If tests are not authorized, use static inspection and report that runtime behavior remains unverified.
