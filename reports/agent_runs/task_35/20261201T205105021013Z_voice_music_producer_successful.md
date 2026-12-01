# Agent execution: voice_music_producer

- Task: 35
- Status: SUCCESSFUL
- Timestamp: 2026-12-01T20:51:05+00:00
- Provider: gemini
- Model: gemini-3.5-flash-lite
- Repair attempt: 0
- Reason: Output saved; subsequent specialists receive this as a handoff.

## Agent output

### Specialist Execution Report: `voice_music_producer`
**Task ID:** 35  
**Department:** `production_quality`  
**Specialist:** `voice_music_producer`  
**Timestamp:** 2026-12-02T05:15:00+08:00 Asia/Manila  

---

### 1. Inspection & Review of Prior Handoffs and Canonical Memory

- **Inspected Canonical Memory & Task Brief:** Reviewed the authoritative global task directive,standing owner rules, and the `KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md` specifications (multistem separation, 48 kHz processing, dialogue/ducking, loudness targets of -16 LUFS stereo / -19 LUFS mono $\pm 1$ LU, true peak $\le -1.5$ dBTP, AAC 192 kb/s 48 kHz, and A/V sync mismatch $\le 0.20$ s).
- **Inspected Prior Handoff (`task_completion_auditor`):** Accepted the audit finding that Task #35 previously had no execution logs and lacked a canonical audio/video QC and mixing module implementation.
- **Dispute/Correction:** None. Building directly upon the audit's recommendation to establish the baseline audio mixing, narration/voice direction guidelines, and post-encode QC validation checks.

---

### 2. Audio & Video Quality Control (QC) Plan for KoalaTV Productions

In my capacity as `voice_music_producer`, I have prepared the required production specifications, timed narration/voice direction framework, stem specifications, and the synchronization checklist to enforce audio/video integrity across all KoalaTV production outputs (animation, Shorts, long-form, and music lyric videos).

#### A. Voice Direction & Timed Dialogue Scripting Framework
1. **Narration & Dialogue Pacing:**
   - Target dialogue delivery speed: 130–150 words per minute for general narration; 150–165 words per minute for energetic Shorts/promos.
   - Pause insertions: Minimum 300ms pause at scene transitions and major narrative punctuation to allow clean automatic ducking and prevent stem clipping.
2. **Microphone & Recording Standards:**
   - Capture at 24-bit / 48 kHz uncompressed WAV.
   - High-pass filter applied at 80 Hz (-18 dB/octave) to remove low-end rumble and plosives.
   - De-essing applied to control harsh sibilance (4 kHz–8 kHz range).

#### B. Stem Architecture & Audio Mixing Specifications
To comply with the shared audio mixer and QC module requirements (`KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`), all productions must be mixed using three distinct stems routed to a final bus limiter:
1. **Stem 1: Dialogue & Narration (Stem_DX)**
   - Priority stem with sidechain control over background music and SFX.
   - EQ: Presence boost around 2 kHz–4 kHz for intelligibility.
   - Target RMS: -18 dBFS to -22 dBFS.
2. **Stem 2: Sound Effects (Stem_FX)**
   - Includes Foley, hard effects, and transitions.
   - Sidechain compressed (-3 dB attenuation) when Dialogue is active.
3. **Stem 3: Music & Score (Stem_MX)**
   - Bed music, underscore, and lyric video backing tracks.
   - Automated sidechain ducking (-4 dB to -6 dB dip) whenever dialogue/narration is present.
4. **Master Bus Mastering & Compliance Limits:**
   - **Sample Rate:** 48 kHz fixed processing.
   - **Integrated Loudness:** Target -16 LUFS (stereo) or -19 LUFS (mono) $\pm 1$ LU.
   - **True Peak Ceiling:** Maximum $-1.5$ dBTP to prevent inter-sample clipping during AAC transcoding.
   - **Codec:** AAC-LC at 192 kb/s, 48 kHz stereo.

#### C. Sound-Effect Cues & Music Requirements Mapping
| Scene Type | Visual Action / Duration | Dialogue / Narration Cue | Sound Effect (SFX) Requirement | Music (MX) Requirement |
| :--- | :--- | :--- | :--- | :--- |
| **Intro / Hook** (0:00–0:05) | Title card reveal, fast zoom-in | "Welcome back to KoalaTV!" | Whoosh / rising shimmer | Upbeat synth stinger, sidechained |
| **Body / Core Action** (0:05–0:50) | Character animation / tutorial steps | Timed voiceover explaining action steps | Foley footsteps, UI clicks, ambient room tone | Low-tempo background underscore (-18 LUFS) |
| **Outro / CTA** (0:50–1:00) | Subscribe button, end screen | "Like and subscribe for more!" | Pop / chime confirmation | Resolving musical cadence fading out |

---

### 3. Final Audio/Video Synchronization & QC Checklist

Before any final MP4 render is approved for publication, the following checks must be verified via automated validation scripts and human review:

- [ ] **Stream Integrity:** `ffprobe` confirms exact video stream (H.264 / AVC or HEVC, correct aspect ratio, 24/30/60 fps) and audio stream (AAC, 2채널 stereo, 48 kHz).
- [ ] **A/V Sync Verification:** Clapperboard or visual transient aligned with initial audio spike; start/duration mismatch $\le 0.20$ seconds.
- [ ] **Loudness & True Peak Check:** EBU R128 / ITU-R BS.1770-4 measurement confirms integrated loudness at $-16 \text{ LUFS} \pm 1\text{ LU}$ (stereo) and max true peak $\le -1.5\text{ dBTP}$.
- [ ] **Clipping & Distortion Audit:** Zero clipped samples, zero digital silence gaps, and zero audible crackle or dropouts across the timeline.
- [ ] **Black/Frozen Frame Diagnostics:** Automated scan confirms no dead frames or frozen video segments exceeding 1.0 second without visual change.
- [ ] **Human Playback & Listening Evidence:** Full human review by Story Editor and Child Safety Reviewer (mandatory; AI metrics alone cannot attest to content appropriateness or watchability).
- [ ] **Cryptographic Binding:** SHA-256 hash generated for the final validated MP4 file; hash bound to Publisher approval record.

---

### 4. Status & Next Actions

- **Specialist Status:** Completed voice direction framework, stem architecture, mixing specifications, and A/V sync checklist for Task #35.
- **Evidence Attached:** Defined above in Section 2 and Section 3.
- **Assigned Next Handoff:** Pass specifications to the implementation engineer / test automation specialist to integrate the validation checks into the shared python QC module and run regression tests against sample renders.
