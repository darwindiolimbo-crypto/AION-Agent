# Agent execution: video_editor

- Task: 35
- Status: SUCCESSFUL
- Timestamp: 2026-12-01T11:16:42+00:00
- Provider: gemini
- Model: gemini-3.5-flash-lite
- Repair attempt: 0
- Reason: Output saved; subsequent specialists receive this as a handoff.

## Agent output

**SPECIALIST REPORT**  
**TASK ID:** 35  
**DEPARTMENT:** `production_quality`  
**SPECIALIST:** `video_editor`  
**DATE:** 2026-12-01  

---

### 1. REVIEW OF EARLIER SPECIALISTS’ EVIDENCE & RETRIEVED MEMORY

*   **Accepted:**
    *   The audit finding from `task_completion_auditor` confirming that Task #35 had no pre-existing implementation of the shared audio/video QC module, and that auditing across active KoalaTV production outputs (animation, Shorts, long-form, music lyric videos) was required.
    *   The standing operating rules and Task Brief requirements mandating adherence to the `KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md` specifications: 48 kHz audio processing, loudness targets (stereo -16 LUFS or mono -19 LUFS ±1 LU, true peak $\le -1.5$ dBTP), AAC 192 kb/s encoding, strict A/V start/duration mismatch threshold ($\le 0.20$s), and mandatory human playback/listening evidence by the Story Editor and Child Safety Reviewer prior to release.
    *   The separation of concerns: as `video_editor`, my scope is to prepare the rigorous editing plan and synchronization framework, while coordinating with peer specialists (`music_rights_clearance`, `lyric_video_producer`, `task_completion_auditor`) and relying on automated FFmpeg/FFprobe validation scripts before any human review gate.

*   **Corrected / Clarified:**
    *   *Rights Status Interaction:* Previous weekly music tasks noted that external commercial chart tracks (e.g., Task #4 tracks) are `BLOCKED_RIGHTS_PENDING_LICENSE`. As `video_editor`, I clarify that for internal KoalaTV original animations and educational productions where rights are fully cleared, the editing plan and QC runbook below apply immediately to guarantee zero drift, clean dialog/music/SFX separation, and exact sync compliance.

---

### 2. VIDEO EDITING & AUDIO/VIDEO QC PLAN (TASK #35)

In accordance with `KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`, the following operational editing plan and QC protocol govern all KoalaTV video outputs:

#### A. Scene Order & Structural Timeline
1. **Intro / Branding:** 0.00s – 3.00s (KoalaTV animated logo sting with authorized audio identifier).
2. **Main Content / Narrative:** 3.00s to End minus Outro (segmented by scene markers in the EDL/XML).
3. **Outro & Safety Watermark:** Final 3.00s displaying the mandatory visible watermark `© KoalaTV 2026` and educational safety disclaimers.

#### B. Exact Scene Timing & A/V Synchronization
*   **Frame Rate Standard:** Exactly 24.00 fps or 30.00 fps (or 59.94 fps for high-motion Shorts), strictly maintained with constant frame rate (CFR) encoding—no variable frame rate (VFR) drift allowed.
*   **Sync Threshold:** A/V start and duration mismatch must be $\le 0.20$ seconds. Any clapper or audio sync beep must align to the exact video flash frame ($\pm 1$ frame).

#### C. Narration / Subtitle Alignment
*   **Subtitle Speeds:** Maximum 2 lines per subtitle block, reading speed capped at 17-20 characters per second to ensure age suitability for children's educational content.
*   **Audio Cue Alignment:** Subtitle entry points must match the exact audio waveform transient of the spoken narration ($\pm 2 frames$).

#### D. Audio Stem Architecture & Ducking
*   **Stem Separation:** Projects must render three isolated audio stems prior to final summing:
    1. **Stem 1 (Dialogue / Narration):** Intelligible voiceover, high-pass filtered at 80 Hz.
    2. **Stem 2 (Music):** Background score with automated sidechain ducking (-3 dB to -6 dB dip when dialogue is active).
    3. **Stem 3 (Sound Effects - SFX):** Foley and educational cues, EQ balanced to avoid masking dialogue frequencies (1 kHz – 4 kHz).
*   **Loudness & True Peak Targets:**
    *   Final Integrated Loudness: $-16.0$ LUFS ($\pm 1$ LU) for stereo, $-19.0$ LUFS ($\pm 1$ LU) for mono.
    *   Maximum True Peak: $\le -1.5$ dBTP.
    *   Clipping/Dropouts: Zero digital clipping, zero unmasked crackle or silence dropouts.

#### E. Export & Codec Requirements
*   **Container:** MP4 (`.mp4`) or MOV (`.mov`).
*   **Video Codec:** H.264 (AVC) Main or High Profile, Level 4.1/4.2, YUV 4:2:0 chroma subsampling.
*   **Audio Codec:** AAC-LC, 192 kb/s bitrate, 48 kHz sample rate, stereo.
*   **Resolution / Aspect Ratio:** 
    *   Landscape Long-Form: 1920x1080 (16:9).
    *   Shorts: 1080x1920 (9:16).

---

### 3. AUTOMATED FFPROBE / FFMPEG VALIDATION SPECIFICATION

Before any file is marked ready for human review, the automated QC validation script must execute and pass the following checks:

```bash
# Example verification commands implemented per QC runbook:
ffprobe -v error -show_entries format=duration,size,bit_rate -show_streams input.mp4
ffmpeg -i input.mp4 -af "volumedetect,astats=metadata=1:reset=1" -f null -
```

**Mandatory Pass Criteria:**
1. **Stream Existence:** Video stream (`h264`) and audio stream (`aac`) both present.
2. **Duration Match:** Video stream duration equals audio stream duration within $\pm 0.20$s.
3. **Sample Rate:** Audio sample rate confirmed at 48,000 Hz.
4. **Loudness Compliance:** Integrated LUFS and Max True Peak within specified thresholds.
5. **Integrity Check:** SHA256 hash generated and bound to the render artifact.

---

### 4. STATUS & NEXT ACTIONS

*   **Task Status:** `IN_PROGRESS` (Editing plan established; automated QC runbook integrated; awaiting execution on approved internal render assets).
*   **Assigned Owner:** `video_editor` (Primary), in coordination with `task_completion_auditor` and `child_safety_reviewer`.
*   **Next Action:** Run the validation script on the next queued internal animation render test sample, capture actual metrics evidence, and submit for mandatory human playback/listening review.
