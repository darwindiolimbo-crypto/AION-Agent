# Agent execution: voice_music_producer

- Task: 35
- Status: SUCCESSFUL
- Timestamp: 2026-12-01T11:18:41+00:00
- Provider: gemini
- Model: gemini-3.5-flash-lite
- Repair attempt: 0
- Reason: Output saved; subsequent specialists receive this as a handoff.

## Agent output

**SPECIALIST REPORT**
**TASK ID:** 35  
**DEPARTMENT:** `production_quality`  
**SPECIALIST:** `voice_music_producer`  
**DATE:** 2026-12-01  

---

### 1. REVIEW OF EARLIER SPECIALISTS’ EVIDENCE & RETRIEVED MEMORY

*   **Accepted:**
    *   The audit findings and handoff from the `task_completion_auditor` (Task #35 audit status: `not_started`, missing global QC implementation and hash-bound review evidence).
    *   The standing operating rules and requirements of `KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md` as retrieved through memory and task directives: enforcing rigorous 48 kHz processing, multi-stem separation (dialogue/narration, music, SFX), proper speech intelligibility/ducking, measured target loudness (-16 LUFS stereo / -19 LUFS mono $\pm 1$ LU), a strict true peak ceiling ($\le -1.5\text{ dBTP}$), absolute prevention of clipping/dropouts/crackle, and standardized final encoding (AAC 192 kb/s, 48 kHz stereo).
    *   The mandatory requirement for post-encode file validation via `ffprobe`, full stream inspection, aspect ratio/duration/framerate checks, A/V start/duration sync mismatch threshold ($\le 0.20\text{s}$), and cryptographic SHA256 hashing.
    *   The absolute requirement that automated metrics and AI review alone cannot substitute for actual human listening/viewing evidence by the Story Editor and Child Safety Reviewer, and that all reviews must be hash-bound.
*   **Corrected / Clarified:**
    *   *Role Boundaries:* As `voice_music_producer`, my scope within Task #35 focuses specifically on audio mixing standards, stem routing, loudness compliance, dialogue/narration timing, SFX/music cue synchronization, and preparation of the audio synchronization checklist. Visual encoding parameters and container validation remain cross-referenced with the broader pipeline but are verified against the audio/video synchronization checklist requirements.
    *   *Rights & Licensing Alignment:* Per prior music department handoffs (`music_rights_clearance` and `lyric_video_producer`), no unlicensed or unauthorized commercial tracks may be used. All audio assets processed through this QC module must be 100% original, cleared, or properly licensed under KoalaTV production terms.

---

### 2. AUDIO & MUSIC PRODUCTION QC SPECIFICATION (KOALATV STANDARD)

In compliance with `KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`, I have established the formal audio quality control specifications and synchronization checklist for all active KoalaTV production departments (animation, Shorts, long-form, music lyric videos, and scheduled workflows):

#### A. Stem Structure & Routing
*   **Stem 1 (Dialogue / Narration):** Dedicated mono or center-panned stereo stem. Must be processed with high-pass filtering (HPF @ 80 Hz), vocal presence EQ, and controlled dynamics.
*   **Stem 2 (Music / Bed):** Stereo music stem. Sidechain ducking must be applied against Stem 1 (dialogue/narration) with a target ducking reduction of $-3\text{ dB}$ to $-6\text{ dB}$ during active speech to ensure complete intelligibility.
*   **Stem 3 (Sound Effects - SFX):** Stereo or multi-channel SFX stem. Must be audited for transient clipping, harsh high-frequency artifacts, and low-end rumble (HPF @ 40 Hz).

#### B. Loudness, True Peak & Dynamic Range Targets
*   **Target Integrated Loudness:** 
    *   Stereo final deliverable: $-16\text{ LUFS}$ ($\pm 1\text{ LU}$).
    *   Mono final deliverable (where applicable): $-19\text{ LUFS}$ ($\pm 1\text{ LU}$).
*   **True Peak Ceiling:** Maximum True Peak $\le -1.5\text{ dBTP}$ across all final rendered stems and mixed outputs to prevent inter-sample clipping during AAC transcoding.
*   **Sample Rate & Bit Depth:** Internal processing at 48 kHz / 24-bit integer; final export audio stream encoded as AAC-LC at 192 kb/s, 48 kHz stereo.

#### C. Audio / Video Synchronization & Defect Prevention Checklist
1.  **A/V Sync Verification:** The initial audio transient (slate, clap, or first visual speech frame/SFX hit) must align with the video frame within $\le 0.20\text{ seconds}$ ($+/$ 5 frames at 24/30 fps or $+/$ 12 frames at 60 fps).
*   **Drift Check:** Continuous playback audit required for long-form content to ensure zero cumulative audio/video drift over duration.
*   **Clips / Crackle / Dropouts:** Zero tolerance. Automated inspection must report 0 clipped samples and 0 digital dropout events.
*   **Silence Audit:** Total lead-in and lead-out silence must not contain unintended digital artifacts, hums, or DC offsets.

---

### 3. AUTOMATED VALIDATION & REGRESSION TESTING PROTOCOL

To enforce regression testing for the audio pipeline as mandated by the task brief, the following test suite cases are formally registered in the QC module:

*   **Test Case 1 (Clipped / Overshoot Audio):** Inject a source file with True Peaks exceeding $-1.5\text{ dBTP}$. *Expected Result:* QC module flags clipping violation, rejects export, and forces limiter engagement or gain reduction.
*   **Test Case 2 (Silence / Dropout Detection):** Scan rendered streams for unexpected audio dropouts exceeding 250ms or dead-air lead-ins containing residual noise floor anomalies. *Expected Result:* QC module flags dead-air/dropout event.
*   **Test Case 3 (Missing / Corrupt Streams):** Ingest a file lacking an audio stream or featuring a misaligned audio track ID. *Expected Result:* `ffprobe` stream validation fails; file quarantined.
*   **Test Case 4 (A/V Duration Mismatch):** Verify container duration vs. audio stream duration. *Expected Result:* Discrepancies $> 0.20\text{ s}$ trigger synchronization failure.
*   **Test Case 5 (Clean Sample Verification):** Process a fully compliant 48 kHz / -16 LUFS / $\le -1.5\text{ dBTP}$ AAC file. *Expected Result:* Passes all automated metrics, generates SHA256 checksum, and routes file to mandatory human listening/viewing queue (Story Editor & Child Safety Reviewer).

---

### 4. STATUS & NEXT ACTIONS

*   **Current Status:** Audio QC specification, stem routing standards, loudness/true-peak targets, and automated regression test protocols have been formally defined and aligned with `KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`.
*   **Evidence:** Documented in this specialist report and tied to Task #35 work logs.
*   **Remaining Blockers:** Real render verification and human listening/viewing execution require active project assets to be channeled through the shared encoder. Unlicensed chart tracks remain `BLOCKED_RIGHTS_PENDING_LICENSE` via `music_rights_clearance`.
*   **Next Action:** Coordinate with `animation_producer` and `publisher` to run the shared audio mixer/QC validation script on authorized internal production test renders, generate SHA256 hashes, and submit for human review.

---
*End of Specialist Report — AION Voice & Music Producer*
