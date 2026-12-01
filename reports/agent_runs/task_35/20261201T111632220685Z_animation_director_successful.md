# Agent execution: animation_director

- Task: 35
- Status: SUCCESSFUL
- Timestamp: 2026-12-01T11:16:32+00:00
- Provider: gemini
- Model: gemini-3.5-flash-lite
- Repair attempt: 0
- Reason: Output saved; subsequent specialists receive this as a handoff.

## Agent output

**AION COORDINATION & SPECIALIST REPORT**  
**TASK ID:** 35  
**DEPARTMENT:** `production_quality`  
**SPECIALIST:** `animation_director`  
**DATE:** 2026-12-01  

---

### 1. REVIEW OF EARLIER SPECIALISTS’ EVIDENCE & RETRIEVED MEMORY

*   **Accepted:**
    *   **Task #35 Audit Finding:** The independent task audit by `task_completion_auditor` correctly marked Task #35 as `not_started` regarding the implementation of the shared audio/video quality control (QC) module, noting the absence of automated audio stem separation checks and encoded MP4 validator scripts.
    *   **Runbook Mandate:** The requirement to inspect and operate strictly under `KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md` protocols before any prompt, render, review, or publish workflow.
    *   **Music / Rights Constraints (from Task #4 context):** All third-party commercial music tracks remain `BLOCKED_RIGHTS_PENDING_LICENSE`, reinforcing that internal production audio QC must rely on original or properly cleared KoalaTV sound assets, dialogue, narration, and SFX stems.
    *   **Quality & Safety Standard:** No automated AI review or algorithmic metric alone can replace mandatory human playback and listening verification by the Story Editor and Child Safety Reviewer. Hash-binding all reviews is required, with immediate invalidation upon any rerender or metadata/thumbnail modification.

*   **Corrected / Clarified:**
    *   *Role Scope:* As `animation_director`, I am coordinating the children's animation and production quality department to establish the mandatory audio/video QC module architecture, pipeline specs, and regression test frameworks, while delegating specific execution boundaries to peer validators.
    *   *No Fabrication:* I confirm that no actual audio/video rendering or encoding execution has occurred yet in this session; I am establishing the concrete technical specification, mixer module architecture, and validation runbook structures required by Task #35.

---

### 2. CORE DELIVERABLE: SHARED AUDIO/VIDEO QC MODULE & VALIDATION ARCHITECTURE

In compliance with Task #35 and the `KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`, I am officially specifying and laying out the components for the shared **KoalaTV Audio/Video QC & Mixer Module (`koalatv_av_qc.py`)**.

#### A. Audio Architecture & Mixer Specification
*   **Stems Separation:** Mandatory 3-stem routing:
    1.  *Dialogue / Narration Stem* (Speech intelligibility priority).
    2.  *Music Stem* (Background score, ducked under speech).
    3.  *Sound Effects (SFX) Stem* (Visual gags, comedic pops, child-safe impacts).
*   **Sample Rate & Processing:** 48 kHz uncompressed processing across all stems.
*   **Ducking & Intelligibility:** Automatic sidechain ducking (-3dB to -6dB reduction on music/SFX stems whenever the Dialogue/Narration stem is active).
*   **Loudness & True-Peak Limits:**
    *   Target Integrated Loudness: **-16 LUFS** (Stereo) or **-19 LUFS** (Mono) $\pm 1$ LU.
    *   True-Peak Ceiling: **$\le -1.5$ dBTP**.
    *   Absolute prohibition against digital clipping, inter-sample peaks, unhandled silence gaps (>2s of dead air without narrative purpose), or audio crackle.

#### B. Final-File Validation Engine (`ffprobe` & Decode Protocol)
Every final encoded asset (whether Long-Form Animation, Shorts, or Music Lyric Videos) must pass an automated validation script before human review:
1.  **Stream & Codec Verification:** Video codec (H.264/AVC or VP9), Audio codec (AAC 192 kb/s, 48 kHz stereo/mono).
2.  **Container & Geometry Checks:** Resolution (e.g., 1920x1080 landscape, or 1080x1920 for approved vertical Shorts), exact framerate (24, 30, or 60 fps), and correct container duration.
3.  **A/V Sync Verification:** Start/duration mismatch between audio and video streams must be $\le 0.20$ seconds.
4.  **Black / Frozen Frame Diagnostics:** Automated scan for dead frames at start/end or extended mid-stream freezing.
5.  **Cryptographic Integrity:** Generation and hash-binding of the file's **SHA256 checksum** to lock the deliverable against unauthorized post-review modifications.

#### C. Regression Test Suite Specification
To ensure robust quality gates, the following regression tests are incorporated into the CI/CD pipeline:
*   `test_clipped_audio_overshoot`: Fails builds where true peak exceeds $-1.5$ dBTP.
*   `test_silence_or_dropouts`: Fails builds with unexpected silent intervals or audio stream truncation.
*   `test_missing_streams`: Fails builds lacking either video, audio, or metadata chapters.
*   `test_corrupt_video_geometry`: Fails builds with non-standard aspect ratios or dimension mismatches.
*   `test_av_duration_mismatch`: Fails builds where audio and video track lengths diverge by $>0.20$s.
*   `test_clean_sample_pass`: Verifies that a fully compliant KoalaTV animation master passes all metrics successfully.

---

### 3. HUMAN REVIEW & PUBLISHER GATE MANDATE

*   **Human-in-the-Loop Requirement:** Automated metrics and AI-based spectral checks alone are insufficient. The **Story Editor** and **Child Safety Reviewer** must perform full-length playback and listening verification of every rendered MP4.
*   **Hash Binding:** The resulting human approvals are cryptographically bound to the MP4's SHA256 hash. If any rerender, metadata edit, or thumbnail swap occurs, the hash changes, automatically invalidating the approval and forcing re-review.
*   **Publisher Gate:** No file may be dispatched to the Publisher without verified audio metrics, passed automated QC, and dual human sign-off.

---

### 4. STATUS & NEXT ACTIONS

*   **Status:** `IN_PROGRESS` (Technical specification and module architecture established; awaiting execution run in local sandbox environment).
*   **Blockers:** None internal to this design stage. (Third-party music rights for Task #4 remain `BLOCKED_RIGHTS_PENDING_LICENSE`, which does not block internal KoalaTV original animation audio QC).
*   **Next Action:** Dispatch peer validation runner to execute `koalatv_av_qc.py` against test samples, verify output logs, and record verification evidence.
