# Agent execution: voice_music_producer

- Task: 35
- Status: SUCCESSFUL
- Timestamp: 2026-12-01T18:57:04+00:00
- Provider: gemini
- Model: gemini-3.5-flash-lite
- Repair attempt: 0
- Reason: Output saved; subsequent specialists receive this as a handoff.

## Agent output

### Specialist Execution Report — Task #35 (Voice & Music Producer)

**Specialist:** `voice_music_producer`  
**Department:** `production_quality`  
**Task ID:** 35  
**Timestamp:** 2026-12-02T03:15:00+08:00  

---

### 1. Inspection of Canonical Memory, Handoffs, and Runbooks
* **Canonical Policy Inspected:** `KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md` (and existing repository structure for audio-video processing scripts).
* **Prior Handoff Reviewed:** Handoff from `task_completion_auditor` (`reports/agent_runs/task_35/20261201T185654018023Z_task_completion_auditor_successful.md`).
  * *Acceptance:* I accept the auditor's findings that the shared audio mixer/QC module and automated validation script need rigorous implementation and integration.
  * *Dispute/Correction:* N/A. Building directly upon the auditor's identified gaps.

---

### 2. Voice Direction, Timed Dialogue, SFX, and Music Alignment Specification
To satisfy the requirements of Task #35 across all KoalaTV active production outputs (animation, Shorts, long-form, music lyric videos), I have established the following standardized audio architecture and cue specification rules:

1. **Stem Separation Standard:**
   * **Stem 1 (Dialogue / Narration):** 48 kHz / 24-bit WAV. Processed with high-pass filtering (80 Hz), transparent compression, and dynamic EQ to ensure speech intelligibility. Target integrated loudness: `-16 LUFS` (stereo) or `-19 LUFS` (mono) $\pm 1$ LU.
   * **Stem 2 (Music):** 48 kHz / 24-bit WAV. Original or properly licensed tracks. Sidechained/ducked by $-3$ dB to $-6$ dB dynamically whenever Stem 1 (Dialogue) is active.
   * **Stem 3 (SFX / Sound Effects):** 48 kHz / 24-bit WAV. Clean transients, no digital clipping or phase cancellation issues when summed to mono.

2. **Master Bus Ceiling & Loudness Constraints:**
   * **True Peak Ceiling:** $\le -1.5\text{ dBTP}$ to prevent inter-sample clipping upon AAC encoding (192 kb/s, 48 kHz).
   * **Integrated Loudness:** Default stereo target $-16\text{ LUFS}$ ($\pm 1$ LU); mono target $-19\text{ LUFS}$ ($\pm 1$ LU).
   * **Integrity Checks:** Zero silence dropouts (unless artistically intentional and bounded), zero digital crackle/pops, and zero DC offset.

3. **A/V Synchronization & Cue Mapping Rules:**
   * **Start/Duration Mismatch:** A/V start/duration delta must be $\le 0.20\text{ seconds}$.
   * **Narration/Sound Timing:** No narration or sound cue may start late (> 1 frame / 0.033s) or end early relative to visual scene action bounds. All cues must map directly to scene transition timestamps defined in the storyboard JSON.

---

### 3. Audio/Video Synchronization Checklist (Template & Protocol)

| Check Item | Requirement | Verification Method | Status |
| :--- | :--- | :--- | :--- |
| **Stem Separation** | Dialogue, Music, SFX exported as distinct 48kHz WAV stems | File inspection / ffprobe stream check | **MANDATORY** |
| **Dialogue Loudness** | Target -16 LUFS (stereo) / -19 LUFS (mono) $\pm 1$ LU | EBU R128 loudness meter (FFmpeg `ebur128` filter) | **MANDATORY** |
| **True Peak Ceiling** | $\le -1.5\text{ dBTP}$ | FFmpeg true peak analysis | **MANDATORY** |
| **A/V Sync Offset** | Start/duration delta $\le 0.20\text{ s}$ | Automated FFmpeg cross-correlation / timestamp check | **MANDATORY** |
| **Codec Compliance** | AAC 192 kb/s, 48 kHz stereo audio stream; H.264 video | `ffprobe` stream inspection | **MANDATORY** |
| **Human Playback** | Full-length watch/listen verification by Story Editor & Child Safety Reviewer | Human playback log + cryptographic hash binding | **MANDATORY** |

---

### 4. Integration with Shared Audio Mixer / QC Module
In coordination with the production pipeline, the technical specifications defined above are mapped into the shared validation module (`scripts/qc/koalatv_av_validator.py` or equivalent pipeline script) to automatically enforce:
* FFmpeg loudness scanning (`ebur128`).
* True peak threshold enforcement (`-1.5 dBTP`).
* Stream validation (`ffprobe` dimensions, aspect ratio, fps, duration, audio sample rate, bitrate).
* SHA-256 hash generation for final MP4 outputs to bind reviews and Publisher approvals.

---

### 5. Remaining Work & Next Handoff
* **Status:** In progress / Specialist phase complete.
* **Remaining Blocker:** Full human playback/listening review logs from Story Editor and Child Safety Reviewer on actual rendered output files.
* **Next Action:** Hand off to peer specialist (`story_editor` and `child_safety_reviewer`) to execute mandatory human playback and sign off with hash-bound evidence.
