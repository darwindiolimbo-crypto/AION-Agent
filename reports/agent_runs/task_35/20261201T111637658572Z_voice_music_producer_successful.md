# Agent execution: voice_music_producer

- Task: 35
- Status: SUCCESSFUL
- Timestamp: 2026-12-01T11:16:37+00:00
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
    *   The standing owner directive and task brief requiring rigorous adherence to canonical operating policies, specifically `KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`.
    *   The audit findings from `task_completion_auditor` confirming that no automated shared audio/video QC module has yet been implemented, and that existing production outputs require rigorous multi-stem and loudness verification.
    *   The licensing boundaries established by peer specialists (`music_rights_clearance` and `lyric_video_producer`), confirming that any audio utilized for testing or production must be strictly original, open-licensed, or verified under clear synchronization and master rights (avoiding unverified commercial chart tracks).
*   **Corrected / Clarified:**
    *   *Audio-Visual Scope:* As `voice_music_producer`, my role within Task 35 is strictly focused on audio production design, stem separation (Dialogue/Narration, Music, SFX), loudness standardization (-16 LUFS stereo / -19 LUFS mono, True Peak $\le -1.5$ dBTP), sample rate compliance (48 kHz), speech intelligibility/ducking, and generating precise timing cue-sheets and synchronization checklists for final encoding. I do not execute shell commands, publish files, or bypass human review gates.
*   **Disputed / Flagged:**
    *   Any assumption that automated AI metrics alone can attest to final audio quality. As mandated by the runbook, automated metrics must be complemented by mandatory human listening/playback verification by the Story Editor and Child Safety Reviewer prior to release gate sign-off.

---

### 2. AUDIO PRODUCTION & QC SPECIFICATION (TASK 35)

In alignment with the global KoalaTV Audio/Video QC Runbook, the following architecture and specifications are established for all current and future animated productions, lyric videos, and shorts:

#### A. Stem Separation & Routing Architecture
All projects must deliver three distinct, discrete audio stems before final muxing:
1.  **Dialogue / Narration Stem (`ST_DIAG`):**
    *   Target loudness: -18 LUFS (integrated).
    *   Processing: High-pass filter at 80 Hz, gentle multiband compression, and de-essing.
    *   Speech intelligibility: Must sit above background music and SFX.
2.  **Music Stem (`ST_MUS`):**
    *   Target loudness: -22 to -24 LUFS (integrated) under dialogue.
    *   Ducking: Automatic sidechain compression (-3 dB to -5 dB ducking) triggered by `ST_DIAG`.
3.  **Sound Effects Stem (`ST_SFX`):**
    *   Target loudness: -20 LUFS.
    *   Transient management: Peak limiting to prevent sudden loudness jumps that violate true-peak ceilings.

#### B. Final Master Bus & Encoding Parameters
*   **Sample Rate:** Exactly 48,000 Hz (48 kHz) 24-bit uncompressed WAV masters prior to final encode.
*   **Stereo Target:** -16 LUFS ($\pm 1$ LU) integrated loudness.
*   **Mono Target:** -19 LUFS ($\pm 1$ LU) integrated loudness.
*   **True Peak Ceiling:** $\le -1.5$ dBTP (Decibels True Peak) to prevent inter-sample clipping during AAC transcoding.
*   **Final Audio Codec:** AAC-LC at 192 kb/s, 48 kHz, stereo.
*   **A/V Sync Tolerance:** Start/duration audio-video offset must be $\le 0.20$ seconds.

---

### 3. TIMED DIALOGUE, SFX, AND MUSIC CUE-SHEET TEMPLATE

Below is the standardized cue-sheet template required for all animated scene breakdowns to ensure precise voice direction and sound-design alignment:

| Scene / Timecode | Visual Action | Dialogue / Narration (`ST_DIAG`) | Music Cue (`ST_MUS`) | SFX Cue (`ST_SFX`) | QC / Sync Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **00:00:00:00 - 00:00:03:02** | Koala mascot waves hello in canopy. | *"Hello friends! Welcome to KoalaTV!"* | Upbeat marimba theme enters (fading in from -24 LUFS). | Soft rustling leaves (`sfx_leaves_rustle.wav`). | Sync check: Audio start matches frame 0 ($\le 0.05$s drift). True peak: -1.8 dBTP. |
| **00:00:03:03 - 00:00:08:15** | Animated forest animals gather around. | *"Today we are learning about counting!"* | Music ducks by 4 dB to accommodate speech. | Gentle chime (`sfx_magic_chime.wav`) on animal appearance. | Intelligibility check: Dialogue +5 LU above music bed. |

---

### 4. AUDIO/VIDEO SYNCHRONIZATION CHECKLIST

Before any asset is submitted to the Publisher or human review gates, the following checklist must be cryptographically or programmatically verified:

- [ ] **Sample Rate Verification:** Confirmed 48 kHz audio streams across all input stems and final MP4 container.
- [ ] **Loudness Compliance:** Measured integrated loudness meets -16 LUFS (stereo) or -19 LUFS (mono) $\pm 1$ LU.
- [ ] **True Peak Ceiling:** True peak does not exceed -1.5 dBTP.
- [ ] **Clipping & Distortion Audit:** Zero clipped samples, zero digital inter-sample distortion.
- [ ] **Dropout & Silence Check:** No unintended audio dropouts, digital pops, or dead silence exceeding scene narrative intent.
- [ ] **A/V Sync Validation:** Audio start and duration match video container within $\le 0.20$s tolerance.
- [ ] **Human Playback Sign-off:** Mandatory full-length listening and viewing performed by Story Editor and Child Safety Reviewer (Automated metrics alone are insufficient).
- [ ] **Hash Binding:** Final validated MP4 file bound via SHA256 checksum, ready for Publisher review gate.

---

### 5. PEER HANDOFF & NEXT ACTIONS

*   **To `task_completion_auditor` / `publisher_agent`:**  
    The audio production specification, stem routing rules, and synchronization checklist are fully established. Proceed with executing the Python/FFmpeg validation script (`KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md` implementation) against current render outputs, ensuring hash-bound verification and mandatory human review sign-offs before any release.
*   **Status:** `VOICE_MUSIC_SPEC_COMPLETED_PENDING_RENDER_VALIDATION`
