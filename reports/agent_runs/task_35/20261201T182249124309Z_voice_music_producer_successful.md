# Agent execution: voice_music_producer

- Task: 35
- Status: SUCCESSFUL
- Timestamp: 2026-12-01T18:22:49+00:00
- Provider: gemini
- Model: gemini-3.5-flash-lite
- Repair attempt: 0
- Reason: Output saved; subsequent specialists receive this as a handoff.

## Agent output

### SPECIALIST EXECUTION REPORT
**TASK ID:** 35  
**DEPARTMENT:** production_quality  
**SPECIALIST:** voice_music_producer  
**TIMESTAMP:** 2026-12-02T03:00:00+08:00  

---

### 1. Review of Prior Handoffs & Audit Findings
- **Accepted:** The audit finding from `task_completion_auditor` stating *"No QC enforcement logs or validation artifacts found"* is accepted as accurate for the prior state. 
- **Required Action:** Under Task #35 and the canonical `KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`, the `voice_music_producer` must establish the audio narration, voice direction, timed dialogue, sound-effect cues, and music requirements, as well as the audio synchronization and mixing specification required for the shared audio mixer/QC module.

---

### 2. Audio & Voice Direction Specification (Task #35)

#### A. Voice & Narration Standards
- **Sample Rate & Bit Depth:** 48 kHz, 24-bit uncompressed WAV masters prior to final AAC encode.
- **Stem Separation:** Three discrete stems are mandatory for all productions:
  1. **Stem 1 (Dialogue/Narration):** Center-panned, speech-optimized EQ, target loudness -20 LUFS ±1 LU pre-ducking.
  2. **Stem 2 (Music):** Stereo mix, sidechain-ducked by -3 dB to -6 dB under active dialogue/narration, target integrated loudness -23 LUFS.
  3. **Stem 3 (SFX):** Spot effects and ambient beds, ducked dynamically to prevent masking of consonant speech frequencies (2 kHz – 4 kHz).

#### B. Loudness & True-Peak Compliance
- **Target Integrated Loudness:** 
  - Stereo Final Mix: **-16 LUFS** (±1 LU).
  - Mono Final Mix (Shorts/Mobile fallback): **-19 LUFS** (±1 LU).
- **True-Peak Ceiling:** **<= -1.5 dBTP** (Strictly enforced to prevent inter-sample clipping during AAC/MP4 transcoding).
- **Dynamic Range:** Minimum 10 dB true peak-to-Loudness Range (LRA) for cinematic long-form; minimum 6 dB LRA for fast-paced Shorts.

#### C. Synchronization & Cue Sheet Template
Every production asset must adhere to the following cue sheet structure before final muxing:

| Scene / Visual Action | Timecode In | Timecode Out | Audio Element | Stem Assignment | Voice Direction / EQ / FX Notes | Sync Check Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Scene 1 (Intro Hook)** | 00:00:00.00 | 00:00:03.50 | Host Narration ("Welcome to KoalaTV...") | Stem 1 (Dialogue) | Warm tone, upbeat; high-pass filter at 80 Hz. | [Pending Render] |
| **Scene 1 (Transition)** | 00:00:03.00 | 00:00:04.20 | Whoosh SFX + Synth Stinger | Stem 3 (SFX) / Stem 2 (Music) | Sidechain ducked under speech tail. | [Pending Render] |
| **Scene 2 (Core Action)** | 00:00:04.20 | 00:00:15.00 | BGM Loop + Character Voiceover | Stem 2 (Music) / Stem 1 (Dialogue) | Dialogue ducking active (-4dB reduction on BGM). | [Pending Render] |

---

### 3. Audio/Video Synchronization & QC Checklist

To satisfy the final validation requirements of `KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`, the following checklist must be programmatically verified via `ffprobe` / post-encode inspection and signed off by human review:

1. **A/V Start/Duration Mismatch Check:**
   - [ ] Verify that audio and video streams start simultaneously (timestamp offset = 0.00s) and that total duration variance between video stream and audio stream is **<= 0.20s**.
2. **Clipping & Distortion Audit:**
   - [ ] Run `ebur128` pass to confirm integrated loudness, max true peak <= -1.5 dBTP, and zero clipped samples (`max_sample` count = 0).
3. **Silence & Dropout Verification:**
   - [ ] Confirm absence of unintended audio dropouts, digital pops, crackle, or dead digital silence > 0.5s mid-scene (unless dramatically scripted).
4. **Encoding Parameters:**
   - [ ] Audio codec: AAC-LC, bitrate: **192 kb/s**, sample rate: **48 kHz**, stereo layout.
5. **Human Playback Attestation:**
   - [ ] **Mandatory:** Story Editor and Child Safety Reviewer must perform full linear playback inspection. (Automated metrics alone cannot replace human sensory sign-off).

---

### 4. Status, Evidence & Next Action

- **Status:** `in_progress` (Voice/Music specifications and sync checklist established; awaiting pipeline execution and rendered artifact generation).
- **Evidence:** Produced audio specification matrix and sync checklist in this report. Actual rendered MP4 validation artifacts are currently UNAVAILABLE until the shared audio mixer/QC execution step is triggered by the pipeline controller.
- **Responsible Agent:** `voice_music_producer` (completed role-specific contribution); handoff ready for downstream pipeline execution and peer review.
- **Next Action:** Hand off audio specs and sync requirements to the core encoding/mixing module and request execution of the real sample render and validation suite.
