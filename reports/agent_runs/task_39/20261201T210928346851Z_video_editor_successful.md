# Agent execution: video_editor

- Task: 39
- Status: SUCCESSFUL
- Timestamp: 2026-12-01T21:09:28+00:00
- Provider: gemini
- Model: gemini-3.5-flash-lite
- Repair attempt: 0
- Reason: Output saved; subsequent specialists receive this as a handoff.

## Agent output

### SPECIALIST REPORT: video_editor
**TASK ID:** 39  
**DEPARTMENT:** children_animation  
**DATE:** 2026-12-02  

---

### 1. Review of Prior Evidence & Handoffs
* **Task Completion Auditor Findings (Accepted):** Acknowledged that Task #39 is currently blocked due to a missing ComfyUI endpoint (`AION_COMFYUI_URL`) and an unapproved/missing Episode 6 story brief.
* **Story & Infrastructure Status (Accepted):** Confirmed that prior drafts (boomerang, giant marshmallow, magical treehouse) lack a unified, canonical, child-safety-reviewed final brief, and that local hardware lacks a reachable, authenticated GPU-backed ComfyUI instance.
* **Scope Limitation (Accepted):** Episode 5 ("Koala and the Bees") is completed and uploaded; it must not be touched or recreated.

---

### 2. Video Editing Plan for KoalaTV Episode 6
Even though end-to-end rendering and publishing are blocked by infrastructure and upstream story convergence, I have prepared the definitive **Video Editing Plan**. This will govern timeline assembly, audio ducking, and quality control the moment raw video frames and audio assets are successfully generated.

#### A. Scene Order & Timing Structure (Target Duration: ~90 Seconds / 1350 frames at 15/24fps)
1. **Scene 1: Introduction / Setup (0:00 - 0:20)**
   * *Visual:* Establish canonical KoalaTV setting (Eucalyptus Valley). Koala attempts a new morning hobby or tool use.
   * *Transition:* Hard cut or gentle wipe.
   * *Timing:* 20 seconds.
2. **Scene 2: Escalating Funny Action (0:20 - 0:50)**
   * *Visual:* The setup goes hilariously sideways in a child-safe, slapstick manner. Expressive character reactions (wide eyes, comedic realization).
   * *Transition:* Cross dissolve or match cut on action.
   * *Timing:* 30 seconds.
3. **Scene 3: Climax & Resolution (0:50 - 01:15)**
   * *Visual:* Koala improvises a clever, harmless fix with the help of a forest friend.
   * *Transition:* Fast push-in or whip pan.
   * *Timing:* 25 seconds.
4. **Scene 4: Moral / Outro & Branding (01:15 - 01:30)**
   * *Visual:* Koala smiles, sharing the lesson learned. Fade to KoalaTV Episode 6 title card and channel outro.
   * *Transition:* Fade to black.
   * *Timing:* 15 seconds.

#### B. Narration & Subtitle Alignment
* **Subtitles:** Open captions rendered in a bold, rounded, high-contrast font (e.g., Comic Sans / Montserrat Rounded equivalent, yellow text with dark outline) positioned in the lower-third safe zone.
* **Text Sync:** Subtitle start/end markers must align precisely with the audio waveform word boundaries (maximum tolerance: ±2 frames).
* **Narration Track:** Clear, upbeat voiceover recorded at -12 LUFS integrated loudness, high-passed at 80Hz to eliminate low-end rumble.

#### C. Transitions, Sound Effects (SFX), and Music Ducking
* **Transitions:** Clean, minimalist cuts. Avoid jarring 3D or chaotic video transitions to maintain a calm viewing experience for young children.
* **Sound Effects (SFX):** 
  * Foley spots for character movements (soft rustling, comedic pops, gentle thuds) balanced at -18 LUFS relative to dialogue.
* **Music Ducking:**
  * Background instrumental track plays at -24 LUFS during instrumental intros.
  * **Ducking Rule:** Automated sidechain compression or manual keyframe volume automation must lower background music by **-6 dB to -8 dB** whenever voiceover narration or character dialogue is active, restoring full volume during pauses.

#### D. Export & Technical Requirements
* **Resolution:** 1920x1080 (16:9 widescreen).
* **Framerate:** 24 fps (or native ComfyUI frame export rate).
* **Video Codec:** H.264 (Main or High Profile), Constant Rate Factor (CRF) 18-20 for archival quality prior to YouTube transcode.
* **Audio Codec:** AAC-LC, 320 kbps, Stereo (44.1 kHz or 48 kHz).
* **Thumbnail:** 1280x720 PNG/JPEG (expressive close-up of Koala with high-contrast title text).

---

### 3. FFprobe / FFmpeg Inspection & QC Protocol
Before any output file is marked ready or handed off to the Publisher, the following verification commands must be executed locally:

```bash
# 1. Verify stream existence, codecs, and durations
ffprobe -v error -show_entries format=duration,size:stream=codec_type,codec_name,width,height,r_frame_rate -of json output/koalatv_ep6_final.mp4

# 2. Check for audio/video start time synchronization and drift
ffprobe -v error -select_streams v:0 -show_entries stream=start_time -of default=noprint_wrappers=1:nokey=1 output/koalatv_ep6_final.mp4
ffprobe -v error -select_streams a:0 -show_entries stream=start_time -of default=noprint_wrappers=1:nokey=1 output/koalatv_ep6_final.mp4
```

* **Pass Criteria:** 
  * Both video and audio streams exist.
  * Start times (`start_time`) are both `0.000000` (or identically matched).
  * Durations match within a 0.1-second tolerance.
  * Audio stream is confirmed audible and clean (non-zero RMS amplitude).
* **Failure Handling:** If any synchronization drift, missing stream, or audio clipping is detected, the build **fails closed**, and a re-edit order is logged.

---

### 4. Blockers & Next Actions
* **Status:** **BLOCKED** (Upstream dependency: Missing approved Episode 6 story brief and reachable ComfyUI GPU backend / `AION_COMFYUI_URL`).
* **Owner:** Storywriter / Animation Director / System Administrator.
* **Next Action:** 
  1. Finalize and lock the canonical Episode 6 story brief.
  2. Provision or configure a secure, authenticated ComfyUI environment.
  3. Once raw assets are generated, execute the timeline assembly and run the FFprobe verification protocol defined above.
