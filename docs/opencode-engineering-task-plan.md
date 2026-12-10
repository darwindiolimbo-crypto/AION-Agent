# OpenCode Engineering Department — Capability Plan

## Purpose

OpenCode becomes AION's five-role software engineering team. Gemini remains AION's only reasoning/model provider and remains responsible for task interpretation, specialist coordination, and production decisions. OpenCode is a coding execution system, not a replacement brain and not a video generator.

## Five capabilities and boundaries

1. **Architect — `aion-architect`**
   - Read-only system mapping.
   - Trace the current workflow, dependencies, data contracts, failure paths, and ownership.
   - Produce a minimal design and implementation sequence before code changes.
   - No file edits, shell, tests, API calls, deployments, or media generation.

2. **Developer — `aion-developer`**
   - Implement the approved smallest coherent source change.
   - Work only in approved source paths.
   - Preserve existing interfaces and historical data.
   - No secrets, runtime data, production assets, task-state edits, shell, tests, builds, or external side effects.

3. **Debugger — `aion-debugger`**
   - Trace failures from code, logs/reports already present in the repository, and reproducible evidence supplied in the task.
   - Identify root cause, distinguish symptoms from causes, and propose a targeted correction.
   - Read-only; no command execution, live provider calls, or mutation.

4. **Code Reviewer — `aion-code-reviewer`**
   - Independently inspect the proposed diff for correctness, regressions, security, scope creep, unsafe assumptions, and missing evidence.
   - Return findings with severity, file/line, impact, and a concrete correction.
   - Read-only; no tests or edits.

5. **Integrator — `aion-integrator`**
   - Reconcile architect, debugger, developer, and reviewer outputs.
   - Resolve conflicting recommendations, ensure the patch fits AION's existing interfaces and active Roblox scope, and prepare the final change/evidence summary.
   - May edit only approved source/docs/workflow files; cannot stage, commit, push, deploy, publish, or trigger media generation.

## Required orchestration sequence

For each authorized engineering task, the primary `aion-repair` orchestrator must:

1. Read the canonical task description, active scope, relevant source, existing reports, and current workflow definitions.
2. Ask Architect for a read-only map and minimal design.
3. Ask Debugger for independent root-cause analysis using existing evidence.
4. Compare both reports. If the task is not a genuine source-code defect, stop and report the correct owner/tool instead of forcing a code patch.
5. Delegate the bounded implementation to Developer.
6. Ask Code Reviewer to inspect the actual resulting diff independently.
7. Ask Integrator to reconcile findings and make only approved corrections.
8. Re-read the final diff and provide a structured handoff: ROOT_CAUSE, DESIGN, FILES_CHANGED, FIX, REVIEW_FINDINGS, VERIFICATION_NOT_RUN, REMAINING_BLOCKER, NEXT_ACTION.

All five roles use the Gemini model selected by the parent run. No alternate provider or paid model fallback is allowed.

## First proposed engineering task for owner review

**Task title:** Complete the Roblox episode video-production pipeline — from approved episode plan to verified final MP4.

**Objective:** Audit and repair AION's software pipeline so an episode task can produce a real, complete, playable Roblox story-game video rather than stopping at scripts, prompts, storyboards, or placeholder status.

**Current known gap:** The daily scheduler and agent dispatch exist, but scheduled orchestration does not itself prove that actual scene footage was captured, that a complete episode was rendered, or that a playable final MP4 was produced. The NVIDIA scene-generation workflow has previously been separate from full episode assembly.

**Work packages:**
- Map Task #42, episode child-task creation, dispatch, handoffs, production manifests, NVIDIA integration, scene capture, audio, editing/rendering, QA, and publisher handoff.
- Identify the exact point where the workflow stops producing real footage/video; cite concrete code paths and existing evidence.
- Verify NVIDIA endpoint/model/request/response handling from repository code and official API documentation references already supplied or available as documentation. Do not call the NVIDIA API.
- Design a single episode asset contract with explicit file paths, formats, durations, hashes, and per-stage status; do not overwrite or delete historical assets.
- Implement missing software orchestration/adapters and failure reporting so real scene footage can flow into the editor/renderer and produce a final MP4.
- Ensure the final artifact is checked for existence, nonzero size, expected duration, and successful media decode using the project's existing verification mechanism. Do not invent successful verification.
- Ensure the YouTube publisher receives only the final complete artifact and still requires the existing exact owner authorization. Do not upload or publish during this engineering task.
- Record precise blockers where NVIDIA entitlement, credentials, external services, or owner action are required. Never expose or print credentials.

**Out of scope:** Running paid NVIDIA generation, invoking Gemini for production content, creating episode media, uploading to YouTube, publishing, changing account settings, deleting test/history assets, changing the two-per-day schedule, or changing copyright policy.

**Acceptance criteria:**
- A traceable code path connects an episode task to actual scene-footage inputs, audio, assembly, final MP4, QA evidence, and publisher handoff.
- Missing inputs or unavailable services create explicit failed/blocked evidence with an exact owner/agent next action; no placeholder can be marked complete.
- Final MP4 completion is based on actual file and media-verification evidence, not agent prose.
- Existing Task #42 scope, two daily slots (09:00 and 18:00 Asia/Manila), Gemini-only reasoning, main-only Git policy, and no-test/no-smoke-test owner instruction are preserved.
- No live generation, paid API calls, uploads, publishing, deployments, tests, or smoke tests are performed during this code task.

## Execution status

This is a proposal for owner study only. It has not been dispatched to OpenCode. No production or external API action is authorized by this plan.
