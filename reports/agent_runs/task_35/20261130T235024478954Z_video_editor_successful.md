# Agent execution: video_editor

- Task: 35
- Status: SUCCESSFUL
- Timestamp: 2026-11-30T23:50:24+00:00
- Provider: gemini
- Model: gemini-3.5-flash-lite
- Repair attempt: 0
- Reason: Output saved; subsequent specialists receive this as a handoff.

## Agent output

# AION SPECIALIST EXECUTION REPORT

**TASK ID:** 35  
**DEPARTMENT:** `production_quality`  
**SPECIALIST:** `video_editor`  
**DATE:** 2026-12-01  
**STATUS:** IN_PROGRESS / EDITING_PLAN_AND_QC_SPECIFICATION_COMPLETE  

---

## 1. REVIEW OF EARLIER SPECIALISTS’ EVIDENCE & RETRIEVED MEMORY

*   **Accepted:**
    *   **Standing Owner Directives & Runbook Mandates:** The imperative to inspect canonical memory, task state, workflow logs, and artifacts before acting; never abandon pending work; enforce rigorous audio/video quality control (`KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`); and adhere strictly to copyright, licensing, and safety gates.
    *   **Music Rights & Production Blockers (`Task ID: 4` reports):** Acknowledgment that external chart tracks (Philippines Hot 100 & Billboard Global 200) currently reside under `BLOCKED_RIGHTS_PENDING_LICENSE`. Therefore, this editing plan and QC specification apply strictly to **fully cleared, internal, original KoalaTV educational animation and music assets**, ensuring zero copyright infringement or unauthorized publishing.
    *   **Technical Specifications:** Mandatory adherence to 48 kHz audio processing, stereo `-16 LUFS` (or mono `-19 LUFS` ±1 LU) target loudness, true peak `<= -1.5 dBTP`, AAC audio encoding at `192 kb/s`, and strict A/V start/duration synchronization tolerances (`<= 0.20s`).
*   **Corrected / Clarified:**
    *   *Scope Alignment:* While Task Brief 35 addresses global AION/KoalaTV audio/video quality enforcement across animation, Shorts, and long-form workflows, this specific execution artifact establishes the **Master Video Editing Plan & FFprobe/FFmpeg Quality Control Standard Operating Procedure (SOP)** that must govern every render executed by the `video_editor` specialist before handoff to human reviewers (Story Editor and Child Safety Reviewer) and the Publisher agent.

---

## 2. MASTER VIDEO EDITING PLAN (KOALATV PRODUCTION STANDARD)

To ensure high engagement, strict educational suitability, and flawless technical compliance for children's animated content, all KoalaTV video assets must follow this standardized editing architecture:

### A. Scene Structure & Timeline Template (Standard 60-Second Educational/Music Asset)
1.  **Scene 1: Introduction & Hook (00:00.000 – 00:05.000 / Duration: 5.0s)**
    *   *Visual:* Vibrant, high-contrast title card with visible permanent watermark `© KoalaTV 2026` positioned in the lower-right corner (minimum 80% opacity, 10-pixel padding from edge).
    *   *Audio:* Intro SFX (soft chimes) ducked under welcoming host narration.
    *   *Transition:* Hard cut or smooth 12-frame cross dissolve into Scene 2.
2.  **Scene 2: Core Educational Concept / Lyric Delivery (00:05.000 – 00:45.000 / Duration: 40.0s)**
    *   *Visual:* Main character animation synchronized with narrative milestones. Subtitles rendered in high-legibility sans-serif font (minimum 42pt, yellow text with dark outline/drop shadow for child readability).
    *   *Audio:* Isolated dialogue/narration stem (Stem 1) playing at dialogue target level; background instrumental music (Stem 2) automatically ducked by `-12 dB` whenever speech is active using sidechain compression; sound effects (Stem 3) mapped precisely to visual gags/transitions.
3.  **Scene 3: Conclusion & Outro (00:45.000 – 01:00.000 / Duration: 15.0s)**
    *   *Visual:* Summary screen, call-to-action (appropriate for children's privacy guidelines), fading to black.
    *   *Audio:* Music track fades out smoothly over the final 3.0 seconds (no abrupt digital truncations).

### B. Audio Mixing & Stem Architecture
*   **Stem Separation:** Masters must be delivered with three distinct rendered stems prior to final mixdown to prevent frequency masking:
    *   `Stem 1 (Dialogue/Narration):` Filtered with a high-pass filter at 80 Hz, de-essed, and normalized to `-18 LUFS`.
    *   `Stem 2 (Music / Instrumental):` Filtered and sidechain-ducked against Stem 1.
    *   `Stem 3 (Sound Effects):` Clean, non-clipping cartoon/UI SFX.
*   **Master Bus Processing:**
    *   Sample Rate: **48 kHz** (mandatory for video sync).
    *   Loudness Target: **-16 LUFS** (Stereo) / **-19 LUFS** (Mono) ±1 LU.
    *   True Peak Ceiling: `<= -1.5 dBTP`.
    *   Limiter: Brickwall limiter applied post-mix to completely eliminate inter-sample clipping and digital crackle.

### C. Export & Encoding Requirements
*   **Container:** MP4 (`.mp4`) / QuickTime-compatible wrapper.
*   **Video Codec:** H.264 (AVC), High Profile, Level 4.1 (for 1080p) or Level 3.1 (for 720p). Constant Frame Rate (CFR) at exactly 24.00, 25.00, or 30.00 fps (no variable frame rate / VFR).
*   **Audio Codec:** AAC-LC, exactly `192 kb/s` bitrate, stereo (2 channels), 48 kHz.
*   **Resolution & Aspect Ratio:** 
    *   Landscape: `1920x1080` (16:9 square pixels).
    *   Shorts / Vertical: `1080x1920` (9:16 square pixels).
    *   Thumbnails: `1280x720` JPEG/PNG.

---

## 3. FFPROBE & FFMEPEG AUTOMATED QC VERIFICATION SCRIPT

In accordance with the `KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`, every rendered MP4 asset must pass the following automated verification checks before human review or publishing. 

### Step A: Stream Existence, Codec, and Duration Audit (FFprobe)
```bash
ffprobe -v error -show_format -show_streams -print_format json output_render.mp4 > ffprobe_report.json
```
*Required Verification Criteria in JSON Output:*
*   `streams` array must contain exactly **two active streams**: one `video` stream and one `audio` stream.
*   Video codec must equal `h264`; audio codec must equal `aac`.
*   Audio sample rate (`sample_rate`) must equal `48000`.
*   Video and audio stream durations (`duration`) must match within a tolerance of `<= 0.20` seconds.

### Step B: A/V Start Time & Synchronization Check
```bash
ffprobe -v error -select_streams v:0 -show_entries stream=start_time -of default=noprint_wrappers=1:nokey=1 output_render.mp4
ffprobe -v error -select_streams a:0 -show_entries stream=start_time -of default=noprint_wrappers=1:nokey=1 output_render.mp4
```
*Required Condition:* Both video and audio `start_time` values must be `0.000000` (or exhibit an offset mismatch `<= 0.20s`).

### Step C: Audio Loudness, Clipping, and Silence Audit (FFmpeg Ebur128 & Volumedetect)
```bash
# Measure integrated loudness and true peak
ffmpeg -i output_render.mp4 -af ebur128=framelog=verbose -f null - 2> loudness_report.txt

# Scan for clipping and digital black/silence
ffmpeg -i output_render.mp4 -af volumedetect -f null - 2> volume_report.txt
```
*Required Condition:* 
*   Integrated loudness must land between `-17.0 LUFS` and `-15.0 LUFS`.
*   Max true peak must not exceed `-1.5 dBTP`.
*   `max_volume` must be below `0.0 dB` (zero digital clipping).
*   Zero silent audio dropouts (`silencedetect` filter must return no sustained unscripted dropouts).

### Step D: Cryptographic Hashing & Artifact Binding
```bash
sha256sum output_render.mp4 > output_render.mp4.sha256
```
*   The resulting SHA-256 hash binds the rendered media file to the review logs. Any subsequent metadata edit, thumbnail change, or re-render invalidates the hash and requires a complete re-execution of the QC pipeline and human review.

---

## 4. HUMAN REVIEW & RELEASE GATES

Automated metrics and AI verification alone are **strictly insufficient** for release. Before any KoalaTV asset is cleared for the Publisher agent:
1.  **Story Editor Review:** Must execute full-length playback/listening to verify narrative pacing, subtitle synchronization, educational clarity, and visual integrity.
2.  **Child Safety Reviewer Review:** Must review the asset to confirm absolute compliance with child safety standards (no inappropriate imagery, themes, flashing lights, or privacy violations).
3.  **Hash-Binding:** Both human reviewers must cryptographically sign off against the exact SHA-256 hash of the rendered media file.

---

## 5. PEER HANDOFF REQUEST

*   **To:** `child_safety_reviewer` & `story_editor`
*   **Handoff Question:** The editing plan and FFprobe/FFmpeg automated QC specification for Task 35 are fully prepared and aligned with `KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`. Once internal test renders are generated and pass automated FFprobe/FFmpeg verification, are you prepared to execute full human playback/listening review and sign off against the file's SHA-256 hash?
*   **Next Action:** Await internal asset availability and execute test render verification upon clearance of dependent pipeline tasks.
