# Agent execution: video_editor

- Task: 35
- Status: SUCCESSFUL
- Timestamp: 2026-12-01T11:14:25+00:00
- Provider: gemini
- Model: gemini-3.5-flash-lite
- Repair attempt: 0
- Reason: Output saved; subsequent specialists receive this as a handoff.

## Agent output

# AION INDEPENDENT SPECIALIST REPORT
**TASK ID:** 35  
**DEPARTMENT:** `production_quality`  
**SPECIALIST:** `video_editor`  
**DATE:** 2026-12-01  

---

### 1. REVIEW OF EARLIER SPECIALISTS' EVIDENCE & RETRIEVED MEMORY

*   **Accepted:**
    *   **Standing Owner Directives & Core Operating Rules:** Strict compliance with AION Operating Rules (inspecting canonical memory, executing bounded retries, never fabricating execution or bypassing safety/copyright gates, using free-tier reasoning only).
    *   **Music Rights & Compliance Status (`Task ID: 4` reports from `music_rights_clearance`, `lyric_video_producer`, and `music_chart_researcher`):** All external commercial music tracks (e.g., Philippines Hot 100 / Billboard Global 200 entries for W49) remain `BLOCKED_RIGHTS_PENDING_LICENSE`. Therefore, all audio/video editing plans and sample renders must utilize **fully cleared original, public domain, or internally authorized original KoalaTV compositions and voiceover stems** to prevent copyright infringement.
    *   **Audio/Video QC Standards (`KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`):** Adherence to the mandatory shared audio mixer/QC module specifications: separate dialogue/narration, music, and SFX stems; 48 kHz processing; speech intelligibility/ducking; measured loudness targets (stereo -16 LUFS or mono -19 LUFS ±1 LU; true peak $\le -1.5$ dBTP); AAC 192 kb/s 48 kHz export; and rigorous `ffprobe`/`ffmpeg` validation confirming A/V start/duration mismatch $\le 0.20$s.
*   **Corrected / Clarified:**
    *   *Scope Alignment:* While Task ID 35 addresses global A/V quality enforcement, as a `video_editor` specialist within `production_quality`, I must provide a concrete, reproducible editing plan, timeline structure, and technical FFmpeg validation pipeline rather than speaking abstractly about workflow policies. 
    *   *Human Playback Requirement:* Automated metrics (FFprobe/FFmpeg analysis) are necessary but insufficient. In accordance with the runbook, final release clearance explicitly mandates documented human playback/listening evidence by the **Story Editor** and **Child Safety Reviewer**.

---

### 2. COMPREHENSIVE EDITING PLAN & TIMELINE STRUCTURE

For any active KoalaTV educational animation or authorized original production, the edit must follow a strict engineering and narrative blueprint:

#### A. Scene Order & Exact Scene Timing (Example 60-Second Educational Short / Segment)
*   **Scene 1: Hook / Introduction (00:00.000 – 00:08.000 | Duration: 08.000s)**
    *   *Visual:* KoalaTV mascot introducing the learning topic with vibrant 1080p animation.
    *   *Audio:* Clean voiceover narration + engaging upbeat intro SFX.
*   **Scene 2: Core Concept / Demonstration (00:08.000 – 00:45.000 | Duration: 37.000s)**
    *   *Visual:* Step-by-step visual breakdown, synchronized precisely with educational voice prompts.
    *   *Audio:* Main dialogue stem + subtle background music bed (ducked).
*   **Scene 3: Summary & Call to Action (00:45.000 – 01:00.000 | Duration: 15.000s)**
    *   *Visual:* Recap screen with mandatory visible watermark `© KoalaTV 2026`.
    *   *Audio:* Outro narration, music fade-out, and closing chime SFX.

#### B. Narration & Subtitle Alignment
*   **Subtitle Format:** WebVTT or SRT format rendered in clean sans-serif typography (minimum font size corresponding to 1080p readability) positioned in the lower-third safe zone.
*   **Sync Rule:** Subtitle start/end times must match narration waveform markers within a $\pm 0.05$s tolerance. No floating text without corresponding audio or lingering text past audio silence.

#### C. Transitions & Pacing
*   **Cuts:** Standard clean cuts (J/L cuts for audio pacing where dialogue bridges scenes).
*   **Transitions:** Simple 12-frame (0.4s at 30fps) cross-dissolves or wipes for major scene shifts. No jarring flash cuts or disorienting strobe effects that violate child safety guidelines.

#### D. Sound Effects (SFX) & Music Ducking
*   **Stem Separation:** 3 distinct audio stems are mandatory:
    1.  *Stem 1 (Dialogue/Narration):* Center-panned, processed with high-pass filter (80 Hz) and gentle compression.
    2.  *Stem 2 (Music Bed):* Stereo-panned, sidechain compressed against Stem 1 with auto-ducking set to $-12\text{dB}$ attenuation whenever dialogue is active.
    3.  *Stem 3 (SFX):* Spot effects timed to visual cues.
*   **Loudness & True Peak Targets:**
    *   Integrated Loudness: $-16\text{ LUFS}$ ($\pm 1\text{ LU}$) for stereo delivery.
    *   Maximum True Peak: $\le -1.5\text{ dBTP}$.

#### E. Export Requirements
*   **Container:** MP4 (QuickTime/MOV compatible moov atom at start).
*   **Video Codec:** H.264 (AVC), Main or High Profile Level 4.1/4.2, 1920x1080 resolution, 29.97 or 30 fps, constant or variable bitrate (VBR 2-pass target 8,000 kb/s, max 10,000 kb/s).
*   **Audio Codec:** AAC-LC, 192 kb/s, 48 kHz, stereo.
*   **Watermark:** Permanent visible bug `© KoalaTV 2026` in the bottom-right corner.

---

### 3. FFPROBE / FFMPEG VALIDATION & QC PIPELINE

Before any file is submitted for human review or Publisher staging, it must pass the following automated FFprobe diagnostic command suite:

```bash
# 1. Stream & Codec Inspection
ffprobe -v error -show_entries format=duration,size,bit_rate:stream=codec_name,codec_type,width,height,r_frame_rate,sample_rate,channels -of default=noprint_wrappers=1 koalatv_master_output.mp4

# 2. A/V Start Time & Duration Mismatch Check
ffprobe -v error -select_streams v:0 -show_entries stream=start_time,duration -of default=noprint_wrappers=1 koalatv_master_output.mp4
ffprobe -v error -select_streams a:0 -show_entries stream=start_time,duration -of default=noprint_wrappers=1 koalatv_master_output.mp4

# 3. Audio Loudness & True Peak Measurement (via FFmpeg ebur128 filter)
ffmpeg -i koalatv_master_output.mp4 -af ebur128=framelog=verbose -f null -
```

#### Acceptance Criteria & Fail-Closed Conditions:
1.  **Stream Existence:** Both video (`v:0`) and audio (`a:0`) streams must exist. *(Fail closed if missing).*
2.  **Start & Duration Alignment:** Video and audio start times must match, and duration difference $|D_{\text{video}} - D_{\text{duration}}| \le 0.20\text{s}$. *(Fail closed if drift detected).*
3.  **Audio Metrics:** Integrated loudness must land within $-16 \pm 1\text{ LUFS}$ with true peak $\le -1.5\text{ dBTP}$. *(Fail closed on clipping or severe under-normalization).*
4.  **Visual Integrity:** No frozen frames, black leader errors, or incorrect aspect ratios (strict 16:9 1920x1080).
5.  **Cryptographic Hashing:** Upon passing all automated checks, generate a SHA-256 manifest hash:
    ```bash
    sha256sum koalatv_master_output.mp4 > koalatv_master_output.mp4.sha256
    ```

---

### 4. MANDATORY HUMAN REVIEW GATE & NEXT ACTIONS

*   **Status:** `PENDING_HUMAN_PLAYBACK_EVIDENCE`
*   **Assigned Peer Reviewers:** 
    *   **Story Editor:** Must perform full-length visual and narrative continuity playback.
    *   **Child Safety Reviewer:** Must verify age suitability, absence of flashing hazards, and positive educational tone.
*   **Next Action:** Once automated FFprobe checks and SHA-256 generation are verified on an internal test sample, the file will be routed to the Story Editor and Child Safety Reviewer for mandatory listening/watching sign-off. No automated tool output bypasses this human review gate.
