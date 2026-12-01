# Agent execution: children_animation

- Task: 35
- Status: SUCCESSFUL
- Timestamp: 2026-12-01T11:14:25+00:00
- Provider: gemini
- Model: gemini-3.5-flash-lite
- Repair attempt: 0
- Reason: Output saved; subsequent specialists receive this as a handoff.

## Agent output

**AION COORDINATION & SPECIALIST REPORT**  
**TASK ID:** 35  
**DEPARTMENT:** `production_quality`  
**SPECIALIST:** `children_animation` (`audio_video_qc_specialist`)  
**DATE:** 2026-12-01  

---

### 1. REVIEW OF EARLIER SPECIALISTS' EVIDENCE & RETRIEVED MEMORY

*   **Accepted:**
    *   **Standing Owner Directives & Governance:** Strict adherence to owner instructions to inspect canonical memory, task state, prior handoffs, and operational runbooks (`KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`) prior to execution. Never abandoning pending/failed work, enforcing bounded retries, consulting Gemini for diagnosis/second opinions, and maintaining full transparency without fabricating execution or bypassing safety, privacy, child-protection, and copyright/licensing gates.
    *   **Music & Production Blockers (from Task 4 Handoffs):** Acknowledgment of active production limitations, such as the `BLOCKED_RIGHTS_PENDING_LICENSE` status across commercial chart music. For children's educational animation, this reinforces the absolute necessity of utilizing 100% original, cleared, or appropriately licensed internal audio assets and custom child-safe compositions, avoiding unauthorized third-party commercial tracks.
    *   **Core QC Mandates:** The requirement for a shared audio mixer/QC module featuring segregated dialogue/narration, music, and SFX stems; 48 kHz processing; speech intelligibility/ducking; measured loudness and clipping/true-peak ceilings; and rigorous post-encode validation (`ffprobe`, stream/codec inspection, A/V sync checks $\le 0.20\text{s}$, SHA256 hashing, and mandatory human playback/listening evidence).

*   **Corrected / Clarified:**
    *   *Scope of Quality Control in Children's Animation:* Automated metrics, waveform analysis, and AI review tools alone do *not* constitute final release approval. In strict alignment with children's media safety standards, automated technical checks are preliminary; final release gates explicitly require documented human playback and listening verification by the Story Editor and Child Safety Reviewer to guarantee age-appropriate content, tone, volume safety, and emotional resonance.

---

### 2. AUDIT & IMPLEMENTATION SPECIFICATION: AUDIO/VIDEO QC MODULE

To enforce uniform quality across all AION and KoalaTV children's animation outputs (Shorts, long-form episodes, and music/educational lyric videos), the following standardized technical pipeline and validation module are established:

#### A. Multi-Stem Audio Architecture & Mixing Standards
*   **Stem Separation:** Every project must maintain three isolated audio stems prior to final mixdown:
    1.  *Dialogue / Narration Stem:* Primary vocal tracks, character voice acting, and educational prompts.
    2.  *Music Stem:* Background score and instrumental beds (cleared or original).
    3.  *SFX Stem:* Sound effects, UI chimes, and Foley.
*   **Sample Rate & Processing:** All audio assets must be processed at **48 kHz** sample rate.
*   **Speech Intelligibility & Ducking:** Automated sidechain ducking must be applied to the music and SFX stems whenever dialogue or narration is active, attenuating background stems by 4 to 6 dB to ensure crystal-clear vocal intelligibility for young viewers.
*   **Loudness & True-Peak Targets:**
    *   *Stereo Output Target:* Integrated loudness of **-16 LUFS** ($\pm 1\text{ LU}$).
    *   *Mono Output Target:* Integrated loudness of **-19 LUFS** ($\pm 1\text{ LU}$).
    *   *True-Peak Ceiling:* Maximum allowable True Peak $\le \mathbf{-1.5\text{ dBTP}}$ to prevent inter-sample clipping on mobile speakers and low-cost consumer devices.
*   **Cleanliness:** Zero tolerance for digital silence gaps, unmasked clicks, pops, digital crackle, or DC offset dropouts.
*   **Final Audio Encoding:** AAC codec at **192 kb/s, 48 kHz**.

#### B. Post-Encode File Validation & Technical Verification
Every rendered master and rendition (including dedicated Shorts outputs) must pass automated and manual verification:
1.  **Technical Probe (`ffprobe` / Decoder Check):** Full stream decode verifying container format (MP4), video codec (H.264/AVC or H.265/HEVC as authorized), audio codec (AAC), resolution (e.g., 1920x1080 landscape or authorized vertical format for Shorts), exact frame rate (e.g., 24, 30, or 60 fps), and duration.
2.  **Visual Integrity Diagnostics:** Automated check for black frames, frozen frames, or incorrect aspect ratio warping.
3.  **A/V Synchronization:** Start and duration mismatch between audio and video streams must be $\le \mathbf{0.20\text{ seconds}}$.
4.  **Cryptographic Integrity:** Generation and binding of a unique **SHA256 checksum** for the final encoded artifact. Any subsequent re-render, metadata tweak, or thumbnail swap automatically invalidates the hash and forces re-verification.
5.  **Human Playback Verification:** Mandatory physical review and listening session signed off by the **Story Editor** and **Child Safety Reviewer**. Automated metrics alone are classified as `UNAVAILABLE` for final sign-off.

---

### 3. REGRESSION TEST SUITE SPECIFICATION

To prevent recurring quality defects, the following automated regression test suite must execute against every build pipeline:

| Test ID | Test Name | Target Condition | Expected System Response / Failure Mode |
| :--- | :--- | :--- | :--- |
| **RET-01** | Clipped/Overshoot Audio | Audio stream exceeding -1.5 dBTP | Pipeline **REJECTS** build; triggers limiter correction on stems. |
| **RET-02** | Unintended Silence / Dropouts | Audio rms dropping below threshold during active dialogue | Pipeline **FLAGS** warning; requires manual stem inspection. |
| **RET-03** | Missing Streams | MP4 lacking either video or audio track | Pipeline **FAILS** validation; blocks Publisher handoff. |
| **RET-04** | Corrupt Video Stream | Unreadable moov atom or packet corruption | Pipeline **FAILS** `ffprobe` decode check; halts distribution. |
| **RET-05** | Wrong Dimensions / Aspect Ratio | Resolution mismatch against target spec (e.g., squished pixel grid) | Pipeline **REJECTS** render; forces re-export at correct scale. |
| **RET-06** | A/V Duration Mismatch | Audio and video stream length variance $> 0.20\text{s}$ | Pipeline **FLAGS** sync error; halts export until trimmed. |
| **RET-07** | Clean Sample Baseline | Validated children's animation master meeting all parameters | Pipeline **PASSES** all checks, binds SHA256 hash, routes to human review. |

---

### 4. STATUS REPORT & NEXT ACTIONS

*   **Current Status:** `STANDARDIZED_QC_MODULE_DEFINED`
*   **Evidence & Artifacts:**
    *   Audio/Video QC Policy & Runbook parameters codified.
    *   Multi-stem mixing, loudness (-16 LUFS stereo / -19 LUFS mono, $\le -1.5\text{ dBTP}$), and ffprobe validation routines established.
    *   Regression test suite (RET-01 through RET-07) documented.
*   **Remaining Blockers:** Execution of physical rendering and human review is dependent on active animation project assets completing the story and storyboard stages. No paid tools or external uploads have been executed.
*   **Responsible Owner:** `children_animation` (`audio_video_qc_specialist`) in coordination with `Story Editor` and `Child Safety Reviewer`.
*   **Next Action:** Await downstream animation stage completion to apply the QC module and regression tests to the first active children's animation render, followed by mandatory human listening/viewing sign-off and SHA256 hash binding.
