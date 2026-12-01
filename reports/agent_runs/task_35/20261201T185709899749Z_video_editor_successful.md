# Agent execution: video_editor

- Task: 35
- Status: SUCCESSFUL
- Timestamp: 2026-12-01T18:57:09+00:00
- Provider: gemini
- Model: gemini-3.5-flash-lite
- Repair attempt: 0
- Reason: Output saved; subsequent specialists receive this as a handoff.

## Agent output

### Specialist Role: `video_editor`
**Task ID:** 35  
**Department:** `production_quality`  
**Status:** In Progress / Active Execution  

---

### 1. Review of Prior Evidence & Handoffs
* **Audit Finding Review:** I accept the finding from `task_completion_auditor` that the shared audio mixer/QC module and automated validation checks were pending implementation in actual codebase files.
* **Prior Handoff Assessment:** The auditor noted missing automated validation scripts and integration tests for audio/video integrity. 
* **Scope Correction / Confirmation:** As the `video_editor` specialist, my focus under Task 35 is to produce the concrete **Editing Plan** covering scene order, exact scene timing, narration/subtitle alignment, transitions, sound effects, music ducking, and export requirements, alongside strict pre-flight/post-flight FFprobe/FFmpeg synchronization and quality standards.

---

### 2. Video Editing Plan & QC Specifications

#### A. Scene Order & Timing Structure
* **Standard Video Format (Long-form / General):**
  * **00:00:00 - 00:00:05:** Hook / Teaser (High-impact visual, clear dialogue or narration start).
  * **00:00:05 - 00:00:30:** Introduction & Core Premise.
  * **00:00:30 - End minus 30s:** Body scenes, split into logical chapters (paced at 3–5 seconds per visual shot or dynamic B-roll cut).
  * **Final 30s:** Conclusion, Call to Action, and End Screen.
* **Shorts Format (Vertical 9:16):**
  * **00:00:00 - 00:00:03:** Instant Hook (Visual + Bold Subtitle pop-in).
  * **00:00:03 - 00:00:55:** Rapid pacing (cuts every 1.5 - 2.5 seconds to maintain retention).
  * **00:00:55 - 00:00:60:** Quick sign-off.

#### B. Narration / Subtitle Alignment
* **Narration Stem:** Isolated dialogue/voiceover stem (`dialogue.wav`), normalized to -16 LUFS (stereo) or -19 LUFS (mono).
* **Subtitle Sync Rule:** Subtitles must appear frame-accurate to voice onset (±0.05s tolerance). Burned-in or sidecar SRT/VTT must be verified against the audio waveform to eliminate any drift.

#### C. Transitions & Visual Polish
* **Cuts:** Clean hard cuts for standard dialogue and fast-paced sequences.
* **Dissolves / Fades:** Cross-dissolves (max 0.5s duration) only used for major scene transitions or time jumps.
* **Color / Framing:** 1080p/4K master export, maintaining correct aspect ratios (16:9 horizontal or 9:16 vertical) with zero letterboxing distortion.

#### D. Sound Effects (SFX) & Music Ducking
* **Stem Separation:** Mandatory 3-stem architecture:
  1. *Stem 1: Dialogue/Voiceover* (Priority 1)
  2. *Stem 2: Sound Effects (SFX)* (Timed to visual impacts, UI clicks, transitions)
  3. *Stem 3: Background Music* (Sidechain compressed / ducked automatically against dialogue by -12dB to -18dB whenever speech is active).
* **Loudness Targets:**
  * Integrated Loudness: `-16 LUFS` (Stereo) / `-19 LUFS` (Mono) $\pm 1$ LU.
  * True Peak Ceiling: `<= -1.5 dBTP`.
  * Maximum Sample Peak: `<= -1.0 dB`.

#### E. Export Requirements
* **Video Codec:** H.264 (Main or High Profile) or HEVC.
* **Audio Codec:** AAC-LC, 192 kb/s, 48 kHz, Stereo.
* **Container:** MP4 (faststart enabled for web streaming).

---

### 3. Pre-Export & Post-Render FFprobe/FFmpeg Verification Protocol

Before any render is marked ready or handed off to human reviewers, the output file must pass automated FFprobe verification checks:

```bash
# 1. Stream Verification (Ensure both video and audio streams exist and start together)
ffprobe -v error -show_entries stream=codec_type,duration,start_time -of default=noprint_wrappers=1 output.mp4

# 2. Duration & A/V Sync Mismatch Check (Difference must be <= 0.20s)
# 3. Loudness & True Peak Validation via ffmpeg ebur128 filter
ffmpeg -i output.mp4 -af ebur128=framelog=verbose -f null -
```

* **Failure Policy:** If FFprobe/FFmpeg detects missing streams, audio clipping (> -1.5 dBTP), incorrect sample rates (not 48 kHz), or an A/V duration mismatch greater than 0.20s, the render fails closed. The file is rejected, and a re-edit is triggered automatically.

---

### 4. Human Playback & Review Gate
* **Mandatory Requirement:** Automated metrics and AI review alone cannot attest that the file was watched and listened to. 
* **Sign-off Rule:** A designated human Story Editor and Child Safety Reviewer must complete full playback/listening, verify content appropriateness, and sign off via hash-bound review logs before any Publisher approval or distribution.

---

### 5. Next Action & Handoff
* **Current Status:** Editing plan and QC standards defined.
* **Next Action:** Hand off to engineering / automation specialist to integrate the validation checks into the shared audio mixer/QC pipeline script.
