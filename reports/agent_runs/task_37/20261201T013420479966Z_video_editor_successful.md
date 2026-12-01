# Agent execution: video_editor

- Task: 37
- Status: SUCCESSFUL
- Timestamp: 2026-12-01T01:34:20+00:00
- Provider: gemini
- Model: gemini-3.5-flash-lite
- Repair attempt: 0
- Reason: Output saved; subsequent specialists receive this as a handoff.

## Agent output

**AION SPECIALIST REPORT**  
**TASK ID:** 37  
**DEPARTMENT:** `youtube`  
**SPECIALIST:** `video_editor`  
**DATE:** 2026-12-01  

---

### 1. REVIEW OF EARLIER SPECIALISTS’ EVIDENCE & RETRIEVED MEMORY

* **Accepted:**
  * **Standing Owner Directives & Core Operating Rules:** Absolute adherence to canonical memory, rigorous inspection before acting, zero fabrication of execution or artifacts, bounded retries, and strict adherence to safety, copyright, and child-protection protocols.
  * **Runbook & QC Mandates:** The binding requirements set forth in canonical memory and the `KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`, specifying strict technical thresholds (-16 LUFS integrated loudness, true peak $\le -1.5$ dBTP, 48 kHz audio processing, precise lip-sync/narration alignment, and hash-bound verification gates).
  * **Music & Asset Rights Clearance:** Strict recognition that commercial chart tracks remain `BLOCKED_RIGHTS_PENDING_LICENSE`. Therefore, all editing plans, audio stems, and timeline compositions for Episode 5 (“Koala and Bees”) must exclusively utilize fully cleared, original, or in-house KoalaTV educational animation assets and placeholder audio stems.
  * **Pre-Render & Post-Render FFprobe/FFmpeg Protocol:** The mandatory technical gate requiring automated stream inspection (verifying video and audio stream existence, start-time synchronization, matching durations, clean audible dialogue, and zero drift) before any render is declared complete or passed to downstream publisher gates.

* **Corrected / Clarified:**
  * *Episode Specificity:* While previous tasks (such as Task 35) established universal QC frameworks and music constraints, Task 37 specifically targets **Episode 5: "Koala and Bees"**. The editing plan below is tailored explicitly to this title's narrative beats (setup, escalation, ridiculous harmless payoff, expressive reaction, and moral lesson) rather than general framework theory.

---

### 2. EPISODE 5 (“KOALA AND BEES”) EDITING PLAN

In strict accordance with the Task 37 brief and department instructions, the following comprehensive editing plan governs the assembly, timing, audio mixing, subtitle alignment, and technical QC export of Episode 5.

#### A. Scene Order & Structural Breakdown (Target Total Runtime: 02:00 / 120 seconds)

1. **Scene 1: Setup (00:00 – 00:25 / 25s)**
   * *Visual:* Canonical Koala (Bao) lounging on his favorite eucalyptus branch on a sunny afternoon. A gentle hum begins off-screen.
   * *Audio/SFX:* Soft wind ambience, distant bird chirps, low-frequency buzzing introduced subtly at 00:15.
   * *Narration:* "Bao just wanted a quiet afternoon nap. But the neighborhood bees had other plans!"
   * *Transition:* Smooth cross-dissolve (12 frames) into Scene 2.

2. **Scene 2: Escalation (00:25 – 01:05 / 40s)**
   * *Visual:* A lively swarm of cartoon bees investigates Bao’s branch, mistaking his fluffy grey ears for giant grey flowers. Bao tries various silly methods to shoo them away (waving a leaf fan, wearing a banana peel hat, doing a goofy wiggle dance).
   * *Audio/SFX:* Dynamic buzzing panning left-to-right matching bee motion vectors. Light comedic plucked-string music bed.
   * *Narration:* "Turns out, fluffy grey ears look *way* too much like giant springtime blossoms! Time for some fancy footwork."
   * *Transition:* Whip-pan right (8 frames) into Scene 3.

3. **Scene 3: Ridiculous Harmless Payoff (01:05 – 01:35 / 30s)**
   * *Visual:* Instead of stinging, the queen bee crowns Bao with a tiny hexagonal honey-cap made of honeycomb. The bees form a neat marching band formation around him, playing tiny leaf-trumpets. Bao accepts his new royal bee status with utter delight.
   * *Audio/SFX:* Triumphant miniature brass fanfare (original in-house asset, cleared), cheerful buzzing harmony.
   * *Narration:* "Stings? No way! They crowned him King of the Buzz! Who knew bees appreciated fashion?"
   * *Transition:* Iris-out / Iris-in (12 frames) to Scene 4.

4. **Scene 4: Expressive Reaction & Meaningful Lesson (01:35 – 02:00 / 25s)**
   * *Visual:* Bao proudly wearing his honeycomb crown, sharing a jar of sweet eucalyptus nectar with his tiny bee friends as the sun sets. Final freeze-frame on Bao's beaming smile and a friendly wave.
   * *Audio/SFX:* Warm, gentle wind-down music bed, soft collective buzz fading out.
   * *Narration:* "Sometimes, the things that bug us the most turn out to be the sweetest friends. Stay curious, little explorers!"
   * *Transition:* Fade to black (24 frames) over final 1.5 seconds.

---

#### B. Subtitle & Narration Alignment
* **Standard:** Open captions / subtitles burned-in or rendered as clean sidecar WebVTT/SRT files. Font: Child-friendly sans-serif (e.g., Rounded Comic / Montserrat Bold), high-contrast white text with a dark outline for maximum legibility.
* **Timing Rule:** Subtitles must appear precisely 2 frames *before* the corresponding narration phoneme begins and persist until 4 frames after the sentence boundary, ensuring zero reading latency for early readers.
* **Sync Verification:** Subtitle start/end markers locked to narration audio track timestamps via NLE marker sync.

---

#### C. Audio Mixing & Music Ducking Architecture
* **Sample Rate & Bit Depth:** Master timeline locked strictly to **48 kHz / 24-bit uncompressed audio processing**.
* **Dialogue / Narration Stems:** Normalized to a target integrated loudness of **-16 LUFS** ($\pm 1$ LU). Placed on dedicated Dialogue bus.
* **Music & SFX Ducking:** 
  * Music bed sits at **-24 LUFS** during background play.
  * Sidechain compressor applied from the Dialogue bus to the Music bus with a 3:1 ratio, 15ms attack, and 250ms release, automatically ducking music by **-6 dB** whenever narration is active.
* **True Peak Limit:** Master output limiter set to a ceiling of **-1.5 dBTP** to prevent inter-sample clipping during digital platform transcoding.

---

#### D. Export & Container Requirements
* **Video Container:** MP4 (QuickTime/ISO Base Media File Format).
* **Video Codec:** H.264 (AVC), Main or High Profile, Level 4.1. Resolution: 1080p (1920x1080), 24.976 fps or 30.00 fps constant frame rate (CFR). Bitrate: 8,000 kbps VBR (2-pass).
* **Audio Codec:** AAC-LC, Stereo (L/R), 192 kb/s bitrate, 48 kHz sample rate.

---

### 3. MANDATORY PRE-RENDER / POST-RENDER FFPROBE & FFMPEG QC VERIFICATION SCRIPT

Before any render output from the video editor is cleared for human review or publisher handoff, the following automated validation command must be executed against the master file (`koala_bees_ep5_master.mp4`):

```bash
# 1. Inspect Stream Existence, Durations, and Codec Parameters
ffprobe -v error -show_entries format=duration,size,bit_rate -show_streams koala_bees_ep5_master.mp4

# 2. Verify Exact Audio/Video Start Synchronization and Drift
ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,width,height,r_frame_rate,start_time koala_bees_ep5_master.mp4
ffprobe -v error -select_streams a:0 -show_entries stream=codec_name,sample_rate,channels,start_time koala_bees_ep5_master.mp4

# 3. Automated Loudness & True Peak Compliance Check (EBU R128 / ITU-R BS.1770-4)
ffmpeg -i koala_bees_ep5_master.mp4 -af ebur128=framelog=verbose -f null -
```

**Pass/Fail Criteria (Fail Closed):**
* Both video (`v:0`) and audio (`a:0`) streams must exist.
* `start_time` for both streams must equal `0.000000` (zero drift / synchronous start).
* Integrated loudness must measure between -17.0 and -15.0 LUFS (-16 LUFS target).
* Max True Peak must not exceed -1.5 dBTP.

---

### 4. STATUS & NEXT ACTIONS

* **Status:** `PENDING_RENDER_AND_QC_EXECUTION` (Editing plan fully formulated, structured, and aligned with canonical QC runbooks; awaiting timeline assembly and local FFprobe/FFmpeg verification run).
* **Assigned Owner:** `video_editor` (current role) / `production_quality` (peer reviewer).
* **Exact Next Action:** Upon asset ingestion and timeline assembly in the NLE environment, execute the rendering pass of Episode 5, run the exact `ffprobe`/`ffmpeg` QC validation commands detailed in Section 3, and dispatch the resulting verification log to the Producer and Story Editor for hash-bound human review.
