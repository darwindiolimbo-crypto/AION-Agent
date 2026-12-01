# Agent execution: video_editor

- Task: 35
- Status: SUCCESSFUL
- Timestamp: 2026-12-01T20:51:08+00:00
- Provider: gemini
- Model: gemini-3.5-flash-lite
- Repair attempt: 0
- Reason: Output saved; subsequent specialists receive this as a handoff.

## Agent output

### AION Specialist Execution Report

**TASK ID:** 35  
**DEPARTMENT:** production_quality  
**SPECIALIST:** video_editor  
**TIMESTAMP:** 2026-12-02T05:00:00Z  
**STATUS:** IN_PROGRESS / EDITING_PLAN_AND_QC_PREPARATION  

---

### 1. Review of Prior Handoffs & Evidence

- **`task_completion_auditor` Handoff:** Accepted. The audit correctly noted that Task #35 had no prior execution logs and required implementation of the audio/video QC module and runbook (`memory/KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`).
- **Owner Directive Compliance:** Inspected canonical memory, task state, and runbook specifications. No files or prior work are overwritten; building directly upon the `KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md` specifications.

---

### 2. Video Editing & QC Plan for Task #35

As the `video_editor` specialist for Task #35, I have prepared the concrete editing, mixing, and QC plan required to enforce absolute audio/video integrity across all active KoalaTV production outputs (long-form, Shorts, music lyric videos, and scheduled workflows).

#### A. Scene Order & Exact Scene Timing Structure
1. **Intro Hook (00:00.000 - 00:03.000):** Visual hook with immediate dialogue/narration start. Zero black frames at index 0.
2. **Core Content / Narrative Segments (00:03.000 - end minus outro):** Scene cuts synchronized precisely to dialogue beats and musical downbeats.
3. **Outro & CTA (Final 3.0 seconds):** Fade out cleanly with simultaneous music ducking release.

#### B. Narration / Subtitle Alignment
- Dialogue/Narration stem must be locked to Timecode 00:00:00:00.
- Subtitle (.srt / .vtt) burned-in or muxed with a strict 0-frame offset relative to speech onset. Maximum allowable drift: $\le 0.05$ seconds.

#### C. Transitions & Visual Pacing
- Hard cuts preferred for pacing; dissolve/fade transitions restricted to scene boundaries (duration: exactly 12 frames / 0.4s at 30fps).
- No frozen frames, interlacing artifacts, or unexpected black screen gaps between scenes.

#### D. Sound Effects (SFX) & Music Ducking (Shared Audio Mixer Module)
- **Stem Separation:** 3 distinct audio stems required:
  1. *Dialogue / Narration Stem* (Mono/Stereo, anchored at target loudness).
  2. *Music Stem* (Stereo, sidechain-ducked by $-12\text{ dB}$ whenever dialogue is active).
  3. *SFX Stem* (Stereo, peak-limited).
- **Loudness Standards:**
  - Stereo final target: **$-16\text{ LUFS}$** ($\pm 1\text{ LU}$).
  - Mono final target: **$-19\text{ LUFS}$** ($\pm 1\text{ LU}$).
  - True Peak Ceiling: $\le -1.5\text{ dBTP}$.
  - Bitrate/Codec: AAC, $192\text{ kb/s}$, $48\text{ kHz}$ sampling rate.

#### E. Export & Validation Requirements (FFprobe / FFmpeg Validation Pipeline)
Before any file is approved for Publisher handoff, the rendered MP4 must pass automated and manual checks:
1. **Stream Existence:** Both video (`h264`) and audio (`aac`) streams must be present.
2. **Start & Duration Match:** Audio and video start simultaneously ($t=0.00s$), and duration mismatch must be $\le 0.20\text{ seconds}$.
3. **Integrity Check:** Zero silence gaps, zero audio clipping/overshoots, zero black/frozen frames.
4. **Hashing:** SHA-256 hash-binding of the validated MP4 file to prevent unlogged tampering or metadata changes.
5. **Human Playback Sign-off:** Mandatory manual listening and watching by Story Editor and Child Safety Reviewer (logged with cryptographic or immutable record).

---

### 3. Next Actions & Peer Handoffs

- **Next Action:** Request `code_reviewer` / python automation specialist to generate the shared Python/FFmpeg validation script (`scripts/qc_validate_mp4.py`) corresponding to the parameters defined in `memory/KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`.
- **Blocker Status:** None for planning; execution of script tests will follow in the next cycle.
