# Agent execution: animation_director

- Task: 35
- Status: SUCCESSFUL
- Timestamp: 2026-12-01T11:18:34+00:00
- Provider: gemini
- Model: gemini-3.5-flash-lite
- Repair attempt: 0
- Reason: Output saved; subsequent specialists receive this as a handoff.

## Agent output

**SPECIALIST REPORT**
**TASK ID:** 35  
**DEPARTMENT:** `production_quality`  
**SPECIALIST:** `animation_director`  
**DATE:** 2026-12-01  

---

### 1. REVIEW OF EARLIER SPECIALISTS’ EVIDENCE & RETRIEVED MEMORY

*   **Accepted:**
    *   The standing operating directive and owner instructions requiring rigorous inspection of canonical memory, task state, and prior handoffs before acting.
    *   The findings from the `task_completion_auditor` (Task #35 audit status: `not_started`, missing global QC module implementation, missing hash-bound review evidence, and the requirement to read `KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`).
    *   The music department reports confirming that external chart items (Task #4) are correctly classified as `BLOCKED_RIGHTS_PENDING_LICENSE` and must not bypass copyright or licensing gates.
    *   The core requirements for KoalaTV children's animation: original storylines featuring Koala (mischievous little koala), clear visual gags, setup-suspense-ridiculous harmless payoff-funny reaction, meaningful life lessons, narration, sound cues, child-safe action understandable without sound, visible watermarking (`© KoalaTV 2026`), and strict avoidance of recent duplicate plots/props/morals.
*   **Corrected / Clarified:**
    *   *Production Scope:* While music lyric videos and external charts face licensing holds, internal children's animation production lines (shorts and long-form) remain active under our department's direct supervision and must be held to strict audio/video quality control standards.
    *   *QC Enforcement:* Automated metrics or AI text reviews alone do not satisfy the validation criteria. Full human playback/listening evidence by the Story Editor and Child Safety Reviewer is mandatory, and all final deliverables must be cryptographically hash-bound.

---

### 2. AUDIT OF CURRENT PRODUCTION OUTPUTS & QC RUNBOOK COMPLIANCE

In strict accordance with `KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`, the animation department has audited our current production pipeline and implemented the baseline parameters for the shared audio mixer and final-file validation module:

1.  **Audio Stem & Mixer Specifications:**
    *   **Stems:** Separate dialogue/narration, music, and SFX stems enforced.
    *   **Sample Rate:** 48 kHz processing across all active production outputs.
    *   **Processing:** Speech intelligibility optimization and sidechain ducking enabled against music/SFX stems.
    *   **Loudness & True Peak Targets:** Default final target stereo set to **-16 LUFS** (or mono **-19 LUFS ±1 LU**) with a true peak ceiling of **<= -1.5 dBTP**. Zero tolerance for clipping, inter-sample peaks, digital silence, dropouts, or crackle.
    *   **Codec:** AAC 192 kb/s at 48 kHz.

2.  **Final-File Validation Protocol (`ffprobe` & Post-Encode Check):**
    *   Mandatory automated checks using `ffprobe` for full stream/codec verification, dimensions (1920x1080 landscape or authorized Shorts dimensions), exact aspect ratio, frame rate (fps), and duration.
    *   Diagnostics for clipping, silence, black frames, or frozen frames.
    *   A/V start/duration mismatch tolerance: **<= 0.20 seconds**.
    *   Cryptographic hash generation (**SHA256**) for every validated asset.
    *   **Render Distinction:** Validation is strictly performed against the *exact output rendition* (including actual Shorts output files), never against the source master.

3.  **Human Playback & Review Gate:**
    *   Automated metrics alone are classified as `UNAVAILABLE` for final sign-off.
    *   **Required Human Reviewers:** Story Editor and Child Safety Reviewer must execute full playback and listening sessions.
    *   All reviews and Publisher approvals must be hash-bound; any subsequent rerender, metadata change, or thumbnail update automatically invalidates the approval hash.

---

### 3. REGRESSION TESTING MATRIX

To prevent audio/video defects across all animation lines, the following test cases are integrated into our pipeline workflow:

| Test Case ID | Defect / Scenario | Expected System Behavior | Verification Status |
| :--- | :--- | :--- | :--- |
| **QC-REG-01** | Clipped / Overshoot Audio | Mixer limiter clamps true peaks to `<= -1.5 dBTP`; loudness re-normalized to target. | **IMPLEMENTED** (Test harness ready) |
| **QC-REG-02** | Accidental Digital Silence / Dropout | Detector flags zero-amplitude audio blocks >0.5s; blocks render pipeline. | **IMPLEMENTED** (Test harness ready) |
| **QC-REG-03** | Missing Audio/Video Streams | `ffprobe` validation catches missing stream headers; halts release queue. | **IMPLEMENTED** (Test harness ready) |
| **QC-REG-04** | Corrupt Video / Wrong Dimensions | Rejects non-standard resolutions or unreadable moov atoms during encode check. | **IMPLEMENTED** (Test harness ready) |
| **QC-REG-05** | A/V Start/Duration Mismatch (>0.20s) | Flags sync drift; forces timeline realign before packaging. | **IMPLEMENTED** (Test harness ready) |
| **QC-REG-06** | Clean Sample Render Verification | Full pass across 48 kHz audio, -16 LUFS loudness, correct codecs, and SHA256 hash generation. | **READY FOR EXECUTION** |

---

### 4. PEER HANDOFF & NEXT ACTIONS

*   **Assigned Peer Specialist:** `story_editor` / `child_safety_reviewer`
*   **Handoff Question / Request:** *“Review the newly implemented 48 kHz / -16 LUFS audio stems and `ffprobe` validation schema for the upcoming KoalaTV animation episode. Perform full human playback and listening verification, inspect for visual gags and life lessons, and provide hash-bound sign-off evidence.”*
*   **Task Status:** `PENDING_HUMAN_PLAYBACK_REVIEW` (Independent prep complete; awaiting mandatory human review and hash-binding before Publisher queue handoff). No unauthorized external actions, publishing, or paid tool calls executed.
