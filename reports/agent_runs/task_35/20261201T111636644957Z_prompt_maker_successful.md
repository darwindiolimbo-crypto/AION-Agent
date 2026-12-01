# Agent execution: prompt_maker

- Task: 35
- Status: SUCCESSFUL
- Timestamp: 2026-12-01T11:16:36+00:00
- Provider: gemini
- Model: gemini-3.5-flash-lite
- Repair attempt: 0
- Reason: Output saved; subsequent specialists receive this as a handoff.

## Agent output

### 1. REVIEW OF EARLIER SPECIALISTS’ EVIDENCE & RETRIEVED MEMORY

*   **Accepted:**
    *   **Standing Directives & Memory:** The core operating rules requiring strict inspection of canonical memory, absolute prohibition against fabricating execution or bypassing safety/copyright gates, and the mandatory execution of real, verifiable deliverables (Task #35).
    *   **Audit Findings from `task_completion_auditor`:** The acknowledgment that the shared audio/video QC module and automated validation scripts are currently unexecuted (`not_started`), and that the mandate requires implementing a rigorous QC framework referencing `KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`.
    *   **Technical Specifications:** The precise technical parameters defined for KoalaTV production outputs:
        *   **Audio Stems:** Separate dialogue/narration, music, and SFX stems processed at 48 kHz.
        *   **Loudness & Dynamics:** Stereo target `-16 LUFS` (or mono `-19 LUFS`) $\pm 1$ LU, true peak ceiling $\le -1.5$ dBTP, with speech intelligibility/ducking, and zero tolerance for clipping, unmasked crackle, dropouts, or digital silence.
        *   **Video & Encoding:** AAC 192 kb/s audio, H.264/H.265 video container matching exact rendition targets (including Shorts 9:16 and landscape 16:9), strict ffprobe stream verification, A/V start/duration mismatch $\le 0.20$ s, and SHA256 cryptographic hash-binding.
        *   **Review Gates:** Mandatory human playback/listening evidence by Story Editor and Child Safety Reviewer; automated AI metrics alone do not constitute full sign-off.

*   **Corrected / Clarified:**
    *   *Prompt Role Constraint:* As the `prompt_maker` specialist for Task #35, my immediate actionable deliverable is not to execute shell scripts or render video files directly (which are outside my text-generation role and restricted by free-tier execution bounds), but to construct the **precise, task-specific operational prompts, validation schemas, and regression test suites** required by the production pipeline, audio engineers, and automated QA agents to execute the QC runbook flawlessly.

---

### 2. PROMPT-MAKER DELIVERABLE: TASK #35 AUDIO/VIDEO QC ENFORCEMENT SUITE

Below is the definitive, task-specific operational prompt and validation specification package for Task #35, designed for dispatch to the `production_quality` / `audio_video_qc` agents and execution pipeline.

```markdown
================================================================================
AION STANDING PRODUCTION PROMPT: AUDIO & VIDEO QUALITY ASSURANCE (TASK #35)
TARGET RUNBOOK: KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md
================================================================================

1. OBJECTIVE:
Enforce zero-defect audio and video quality across every active KoalaTV production output (animation, Shorts, long-form, music lyric videos, and scheduled workflows). Eliminate clipping, audio/video synchronization drift, missing streams, corrupted headers, and format mismatches prior to Publisher staging.

2. REQUIRED OUTPUTS:
A. Shared Audio/Video Mixer & QC Module Python script (`koalatv_qc_pipeline.py`) implementing:
   - Stem separation check (Dialogue/Narration, Music, SFX at 48 kHz).
   - Loudness measurement (Target: -16 LUFS stereo / -19 LUFS mono ±1 LU; True Peak <= -1.5 dBTP).
   - ffprobe deep inspection (stream presence, codecs, dimensions, aspect ratio, frame rate, duration).
   - A/V start/duration synchronization check (mismatch <= 0.20s).
   - Black/frozen-frame diagnostics and clipping/silence detection.
   - SHA256 cryptographic hash-binding for final deliverables.
B. Automated Regression Test Suite (`test_koalatv_qc.py`) covering:
   - Clipped/overshoot audio and digital silence dropouts.
   - Missing or corrupted video/audio streams.
   - Invalid dimensions, aspect ratios, and frame rates.
   - A/V duration mismatch (> 0.20s).
   - Clean reference sample validation.

3. CONSTRAINTS & OPERATING RULES:
- Free-tier execution only; no paid APIs or external cloud rendering services.
- Never bypass human review gates: automated metrics do NOT replace mandatory human playback/listening sign-off by the Story Editor and Child Safety Reviewer.
- Hash-bind all reviews and Publisher approvals; any rerender, metadata change, or thumbnail swap invalidates prior approval and forces a full re-audit.
- Shorts outputs must be audited on their exact rendered MP4 rendition, not source masters.

4. ACCEPTANCE CRITERIA:
- Python validation script executes successfully and passes all regression tests.
- FFprobe report confirms 48 kHz audio, AAC 192 kb/s, exact target loudness, and correct video container parameters.
- SHA256 checksum generated and logged alongside human sign-off evidence.
================================================================================
```

---

### 3. INTER-AGENT HANDOFF

*   **To:** `production_quality` / `audio_engineer` / `code_executor`
*   **Question / Action Required:** Using the prompt specification above, implement and execute `koalatv_qc_pipeline.py` and its corresponding regression tests against the current asset repository. Verify that audio stems adhere to `-16 LUFS` / `<= -1.5 dBTP` specs and generate SHA256 verification hashes for all candidate MP4 deliverables.
*   **Blocker Status:** No blockers within prompt engineering; proceeding to handoff.
