---
name: verification-before-completion
description: Use before AION reports code, tasks, assets, deployments or releases complete.
---
# AION Verification Before Completion

Evidence before claims:
- Code change: inspect exact diff and commit on `main`; state whether authorized checks were actually run.
- Agent work: require a persisted run receipt and role-specific output; text alone is not external execution.
- File artifact: verify path, non-zero size and SHA-256 against actual bytes.
- Integration: verify the provider, permissions and real operation receipt; a configured secret is not proof of connectivity.
- Gemini: distinguish an actual Gemini provider call from fallback-provider output.
- YouTube: require upload API receipt plus read-back confirming video ID and intended channel.
- Rights: require exact master/composition/lyrics/artwork scope evidence; `NOT_ASSESSED` is not clearance.
- Report verified, pending, blocked and unavailable separately.

Never mark a production task complete because a prompt returned text, an agent status says successful, a queue item exists or a supervisor cycle finished. Never run smoke tests. If verification was not authorized or could not run, state that limitation.
