# Agent execution: video_editor

- Task: 39
- Status: SUCCESSFUL
- Timestamp: 2026-12-01T18:52:03+00:00
- Provider: gemini
- Model: gemini-3.5-flash-lite
- Repair attempt: 0
- Reason: Output saved; subsequent specialists receive this as a handoff.

## Agent output

### INDEPENDENT SPECIALIST REPORT: `video_editor`
**TASK ID:** 39  
**DEPARTMENT:** `children_animation`  
**SPECIALIST ROLE:** `video_editor`  
**TIMESTAMP:** 2026-12-02T03:00:00+08:00  

---

### 1. REVIEW OF PRIOR EVIDENCE & HANDOFFS
- **Audit Findings (`task_completion_auditor`):** Confirmed that Task #39 currently has no story brief, ComfyUI workflow configuration, generated video frames, or raw asset assembly. 
- **Acceptance:** I accept the audit finding that upstream narrative, storyboarding, and frame generation assets are not yet produced or delivered to the production pipeline.
- **Consequence for `video_editor`:** As a video editor, my mandate is to prepare the rigorous **Editing Plan** (scene order, exact scene timing, narration/subtitle alignment, transitions, sound effects, music ducking, and export requirements) and establish the strict FFmpeg/FFprobe validation protocol once frames and audio are generated. Because upstream ComfyUI generation and asset creation are currently blocked or pending execution by peer specialists, I cannot yet assemble or render a final MP4 file. I will formulate and record the definitive editing plan and technical validation specifications now, establishing the exact blueprint for assembly.

---

### 2. EPISODE 6 EDITING PLAN (KOALATV: "KOALA AND THE MAGICAL TREEHOUSE")
*Story Premise (Anticipated for Planning):* Koala builds a rickety treehouse that wobbles hilariously when a gentle breeze passes by, requiring teamwork with his forest friends to reinforce it safely, teaching a lesson on patience and engineering basics.

#### A. Scene Order & Target Timing
Total Target Duration: ~60 seconds (Standard KoalaTV short format).
- **Scene 1 (0:00 - 0:10): Setup.** Koala proudly hammering a crooked plank onto his treehouse branch. *Transition:* Whip pan left to right.
- **Scene 2 (0:10 - 0:25): Escalating Action.** A sudden gust of wind causes the treehouse to sway comically ("Uh-oh! Wobbly-wobbly!"). Koala grabs his bouncing toolkit. *Transition:* Match cut on action.
- **Scene 3 (0:25 - 0:45): Climax & Resolution.** Friends (Wombat and Possum) arrive with ropes and giant wooden braces, stabilizing the structure just in time. *Transition:* Dissolve to steady state.
- **Scene 4 (0:45 - 1:00): Moral & Outro.** Koala waves happily from the sturdy treehouse balcony. End card and subscribe prompt.

#### B. Narration & Subtitle Alignment
- **Narration Track (`audio_narration_ep6.wav`):** Recorded at 48kHz 24-bit stereo, clear children-friendly voiceover with enthusiastic inflection.
- **Subtitle Track (`subtitles_ep6.srt`):**
  - Chunk 1 (0:02 - 0:08): "Look at my brand-new treehouse!"
  - Chunk 2 (0:12 - 0:18): "Whoa! It's dancing in the breeze!"
  - Chunk 3 (0:28 - 0:38): "Teamwork makes the treehouse strong!"
  - Chunk 4 (0:47 - 0:56): "Safe and cozy!"
- **Alignment Rule:** Subtitles must appear exactly 200ms before spoken audio starts and persist until 200ms after audio ends, rendered in high-contrast rounded bold fonts (Yellow `#FFEB3B` with black outline) for child readability.

#### C. Audio Mix, Sound Effects (SFX), & Music Ducking
- **BGM (`koalatv_theme_instrumental.wav`):** Upbeat cheerful ukulele and marimba track.
- **Music Ducking Strategy:** 
  - BGM baseline volume at `-18dB` during narration.
  - Duck BGM to `-24dB` when SFX (hammering, wind whistling, cheering) play.
  - Duck BGM to `-28dB` during key humorous dialogue beats to ensure vocal clarity.
- **SFX Timeline:**
  - `sfx_hammer.wav` at 0:03, 0:05, 0:07.
  - `sfx_wind_gust.wav` ramping up from 0:10 to 0:15.
  - `sfx_cheer.wav` at 0:30.

#### D. Transitions & Export Requirements
- **Video Specifications:**
  - Resolution: 1920x1080 (16:9 widescreen).
  - Framerate: 24.00 fps (or matching source frame generation rate).
  - Codec: H.264 (`libx264`), High Profile, Level 4.1.
  - Pixel Format: `yuv420p` (ensuring universal player compatibility).
- **Audio Specifications:**
  - Codec: AAC-LC (`aac`), stereo, 192 kbps, 48kHz sample rate.
- **Thumbnail:** 1280x720 PNG extracted from Scene 3 (climax stabilization shot) with overlaid bold text "Koala's Treehouse!".

---

### 3. MANDATORY FFPROBE / FFMEG QUALITY CONTROL (QC) PROTOCOL
Before any rendering is marked complete or submitted for release, the final output video (`koalatv_ep6_final.mp4`) must pass the following automated FFprobe inspection checks:

```bash
# 1. Verify stream existence, durations, and codecs
ffprobe -v error -show_entries format=duration,size:stream=codec_type,codec_name,width,height,r_frame_rate,duration koalatv_ep6_final.mp4

# 2. Check for A/V start time sync (Zero-drift check)
ffprobe -v error -select_streams v:0 -show_entries stream=start_time koalatv_ep6_final.mp4
ffprobe -v error -select_streams a:0 -show_entries stream=start_time koalatv_ep6_final.mp4
```

**Pass Criteria:**
1. Both video and audio streams exist.
2. `start_time` for both video and audio is `0.000000` (or perfectly matched).
3. Audio and video durations match within a 50ms tolerance.
4. Audio is audible, non-clipped (peak < -1.0 dBFS), and clean.
5. No missing or late narration frames.

*Failure Action:* If any synchronization check or stream verification fails, **fail closed**, log the exact mismatch, and reject the render for re-editing.

---

### 4. STATUS & NEXT ACTIONS
- **Deliverable Status:** Editing Plan & QC Protocol fully prepared and documented. Actual assembly pending upstream frame/audio generation.
- **Blocker:** Upstream ComfyUI video generation and asset production (Task #39 story brief & ComfyUI execution).
- **Assigned Owner:** Story/Generation department / ComfyUI Adapter runner.
- **Next Action:** Await story brief approval and frame generation outputs, then execute timeline assembly and FFprobe QC verification according to this plan.
