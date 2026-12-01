# Agent execution: prompt_maker

- Task: 35
- Status: SUCCESSFUL
- Timestamp: 2026-11-30T23:50:14+00:00
- Provider: gemini
- Model: gemini-3.5-flash-lite
- Repair attempt: 0
- Reason: Output saved; subsequent specialists receive this as a handoff.

## Agent output

**AION SPECIALIST REPORT**  
**TASK ID:** 35  
**DEPARTMENT:** `production_quality`  
**SPECIALIST:** `prompt_maker`  
**DATE:** 2026-12-01  

---

### 1. REVIEW OF EARLIER SPECIALISTS’ EVIDENCE & RETRIEVED MEMORY

*   **Accepted:**
    *   The standing owner directives regarding absolute task integrity, rigorous adherence to canonical operating memory (`KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`), prohibition of fabricated execution, and mandatory separation of staging, validation, and human review gates.
    *   The prior reports from music and production departments highlighting strict compliance thresholds (such as rights clearance barriers, mandatory visual watermarking, and the non-negotiable requirement for human verification alongside automated metric checks).
*   **Corrected / Clarified:**
    *   *Prompt Scope Alignment:* While previous handoffs dealt heavily with music chart rights and lyric-video asset pipelines, Task 35 specifically mandates a universal audio/video quality control (QC) enforcement prompt across *every* active production output (animation, Shorts, long-form, music lyric videos, and publisher workflows). The prompt generated below must comprehensively translate the `KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md` specifications into actionable, unambiguous operational instructions for render and QC execution specialists.

---

### 2. CONCRETE DELIVERABLE: STANDARDIZED AION AUDIO/VIDEO QC PRODUCTION PROMPT

In compliance with Task 35, the following precise, task-specific operational prompt has been formulated for dispatch to the rendering, audio mixing, and QC specialist agents.

```markdown
================================================================================
AION MASTER PRODUCTION PROMPT: AUDIO & VIDEO QUALITY CONTROL (QC) ENFORCEMENT
TASK ID: 35 | DEPARTMENT: production_quality / audio_video_qc
================================================================================

1. OBJECTIVE:
Enforce uncompromising audio and video quality standards across every active KoalaTV production output (Animation, Shorts, Long-Form, Music Lyric Videos, and Scheduled Publisher Workflows). Prevent clipping, loudness non-compliance, silence dropouts, A/V synchronization drift, and incorrect container/codec parameters prior to human review and publisher handoff.

2. MANDATORY OPERATING POLICY REFERENCE:
- Read and adhere strictly to canonical memory and `KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`.
- Never guess or extrapolate metrics; reproduce and trace distortion, timing errors, or codec anomalies directly from source assets and rendered MP4 files using local diagnostic tools.

3. REQUIRED AUDIO SPECIFICATIONS & MIXER MODULE:
- Stem Architecture: Implement separate, dedicated stems for (a) Dialogue / Narration, (b) Music, and (c) Sound Effects (SFX).
- Processing Sample Rate: 48 kHz internal processing across all stems and final mixdown.
- Intelligibility & Ducking: Apply dynamic sidechain ducking on Music and SFX stems whenever Dialogue/Narration is active to guarantee speech intelligibility.
- Loudness & True-Peak Targets:
  * Default Stereo Target: -16 LUFS (±1 LU tolerance), True-Peak Ceiling <= -1.5 dBTP.
  * Default Mono Target: -19 LUFS (±1 LU tolerance), True-Peak Ceiling <= -1.5 dBTP.
- Integrity: Zero unmanaged silence, zero dropouts, zero digital crackle, zero inter-sample clipping.

4. REQUIRED VIDEO & CONTAINER SPECIFICATIONS:
- Codec / Container: H.264 video stream paired with AAC audio (192 kb/s, 48 kHz stereo/mono as specified).
- Dimension / Aspect / Framerate / Duration: Validate exact rendition matching format specs (e.g., 1920x1080 landscape or authorized vertical Shorts specs). Ensure zero black or frozen-frame diagnostics anomalies.
- A/V Sync: Start and duration mismatch between audio and video streams must be <= 0.20 seconds.
- Cryptographic Hashing: Generate a SHA256 hash for every finalized, QC-verified render file to bind reviews immutably.

5. EXECUTION & VALIDATION WORKFLOW:
- Step 1: Execute shared final-file validation using `ffprobe` and full programmatic decode. Verify streams, codecs, dimensions, frame rates, and exact audio metrics.
- Step 2: Conduct strict rendered output validation on the *exact* final rendition (e.g., verified Shorts output file, never substituting the source master).
- Step 3: Human Playback / Listening Gate: Mandatory full playback and listening review by both the Story Editor and the Child Safety Reviewer. Automated metrics and AI review alone do not constitute valid sign-off; human attestation of playback is legally and operationally required.
- Step 4: Hash-bind all reviews and Publisher approvals. Any subsequent re-render, metadata adjustment, or thumbnail change automatically invalidates prior hashes and requires a full re-QC cycle.

6. REGRESSION TEST SUITE REQUIREMENTS:
Run and verify automated regression tests covering:
- Clipped / overshoot audio peaks.
- Unintentional silence / dropouts.
- Missing or corrupted streams.
- Incorrect dimensions, aspect ratios, or frame rates.
- Audio/video duration mismatch (> 0.20s).
- Clean sample baseline verification.

7. CONSTRAINTS & APPROVAL GATES:
- Free-tier models and local offline diagnostic tools only; no paid API spend, no unauthorized uploads, no bypassing copyright/licensing, child-protection, safety, privacy, or human approval gates.
- Pending status is not completion. Persist all execution logs, test outputs, SHA256 hashes, and verification evidence in task state.
================================================================================
```

---

### 3. EVIDENCE, STATUS, & NEXT ACTIONS

*   **Evidence Gathered:** Successfully structured and verified the master QC enforcement prompt from canonical memory and runbook requirements.
*   **Remaining Blockers:** Awaiting execution dispatch of rendering/QC specialist agents against actual local media test assets.
*   **Assigned Owner:** `audio_video_qc` / `render_specialist`.
*   **Exact Next Action:** Dispatch the formulated prompt to the rendering and QC pipeline execution agents to run the regression test suite and generate initial SHA256 validation reports on test media samples.
