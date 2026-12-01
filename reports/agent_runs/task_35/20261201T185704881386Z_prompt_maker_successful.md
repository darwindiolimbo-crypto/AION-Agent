# Agent execution: prompt_maker

- Task: 35
- Status: SUCCESSFUL
- Timestamp: 2026-12-01T18:57:04+00:00
- Provider: gemini
- Model: gemini-3.5-flash-lite
- Repair attempt: 0
- Reason: Output saved; subsequent specialists receive this as a handoff.

## Agent output

### Specialist Role & Scope
- **Department:** `production_quality`
- **Specialist:** `prompt_maker`
- **Task ID:** `35`
- **Status:** Active Execution (Free-Tier Reasoning Only)

---

### 1. Inspection & Review of Prior Handoffs & Memory
- **Canonical Runbook Referenced:** `KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`
- **Prior Handoff Reviewed:** `reports/agent_runs/task_35/20261201T185654018023Z_task_completion_auditor_successful.md`
- **Auditor Finding Analysis:** 
  - *Accepted:* The auditor correctly identified that no shared audio mixer/QC module or formal automated/human review pipeline was fully integrated into the codebase yet.
  - *Corrected/Nuanced:* While prior scripts may exist in scattered workflow directories, Task #35 requires an explicit, unified, robust prompt and prompt-generation framework for audio/video QC, stem mixing, loudness compliance, and validation gates across animation, Shorts, long-form, and music lyric videos.
  - *Missing Evidence:* Actual programmatic module implementation (handled by engineering/QA specialists) and human playback confirmation.
- **Role Boundary Check:** As `prompt_maker`, my responsibility is to construct precise, authoritative, task-specific prompts and structured prompt templates incorporating all compliance, technical constraints, safety gates, and validation requirements for the engineering, audio, and QC specialist agents to execute.

---

### 2. Crafting the Task-Specific Prompt Package (Deliverable)

Below is the precise, comprehensive prompt package generated for Task #35 (`production_quality`). This prompt must be used by the implementation and QA specialists to build, test, and enforce the audio/video quality control pipeline.

```markdown
================================================================================
AION SPECIALIST EXECUTION PROMPT: TASK #35
DEPARTMENT: production_quality / audio_video_qc
TARGET: Shared Audio Mixer, Final QC Validation Module, and Regression Test Suite
================================================================================

[OBJECTIVE]
Implement and enforce strict, automated and human-verified audio/video quality control across every active KoalaTV production output (Animation, Shorts, Long-form, Music Lyric Videos, and Scheduled Publisher workflows). Ensure zero distortion, correct loudness standards, proper ducking, and rigorous post-encode validation before any release gate.

[REQUIRED OUTPUTS]
1. A shared Python/FFmpeg audio mixer and QC module (`koalatv_qc_mixer.py`) supporting:
   - Separate dialogue/narration, music, and SFX stems.
   - 48 kHz processing, speech intelligibility / sidechain ducking.
   - Measured loudness normalization (Target stereo: -16 LUFS; mono: -19 LUFS ±1 LU; True Peak <= -1.5 dBTP).
   - Zero silence dropouts, zero crackle/clipping/distortion.
   - AAC audio encoding at 192 kb/s, 48 kHz.
2. A shared post-encode validation script (`koalatv_validator.py`) executing:
   - ffprobe stream inspection (codecs, dimensions, aspect ratio, exact fps, duration).
   - Full decode stream check for corruption, dropped frames, black/frozen frames.
   - Audio metrics verification (clipping, true peak, LUFS, silence checks).
   - A/V start/duration mismatch <= 0.20 seconds.
   - SHA256 cryptographic hash-binding of the final `.mp4` output and its review metadata.
3. Automated regression tests (`tests/test_audio_video_qc.py`) covering:
   - Clipped/overshoot audio detection and correction.
   - Unintended audio silence and missing audio/video streams.
   - Corrupt video headers/streams and incorrect dimensions/aspect ratios.
   - A/V duration mismatch failures and clean sample verification.
4. Human-in-the-loop review attestation logs signed off by Story Editor and Child Safety Reviewer.

[CONSTRAINTS & RULES]
- Never bypass safety, copyright, licensing, child-protection, or release approval gates.
- Always validate the *exact final rendition* (including actual Shorts MP4 outputs), never the source master alone.
- Automated metrics alone cannot attest to creative/safety quality; formal human listening and viewing sign-off is mandatory and must be hash-bound.
- Free-tier tools and local execution only; no paid APIs or unauthorized external publishing.

[EVIDENCE REQUIREMENTS]
- Exact console output logs of the validator and regression test suite (`pytest`).
- SHA256 hashes of tested output files.
- Signed human review attestation logs.
================================================================================
```

---

### 3. Execution Status & Next Actions
- **Deliverable Status:** Complete (Prompt package formulated and aligned with canonical runbook).
- **Remaining Blockers:** None at the prompt-making level.
- **Assigned Next Agent:** `audio_engineer` / `qa_engineer` to consume this prompt and implement `koalatv_qc_mixer.py` and `koalatv_validator.py`.
- **Handoff Persistence:** Saved to `reports/agent_runs/task_35/` and canonical task state.
