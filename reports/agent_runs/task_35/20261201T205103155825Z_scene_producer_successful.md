# Agent execution: scene_producer

- Task: 35
- Status: SUCCESSFUL
- Timestamp: 2026-12-01T20:51:03+00:00
- Provider: gemini
- Model: gemini-3.5-flash-lite
- Repair attempt: 0
- Reason: Output saved; subsequent specialists receive this as a handoff.

## Agent output

### Specialist Role & Scope
- **Task ID:** 35
- **Department:** production_quality
- **Specialist:** scene_producer

---

### Review of Prior Handoffs & Evidence
- **Handoff from `task_completion_auditor` [SUCCESSFUL]:**
  - *Accepted:* The finding that Task #35 had no prior execution logs and required immediate creation/implementation of the audio/video QC module and runbook baseline as specified in `memory/KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`.
  - *Context Built:* Scene preparation and visual asset prompts must align directly with the mandated global audio/video integrity, aspect ratio, duration mismatch tolerances ($\le 0.20\text{s}$), and true peak ceilings ($\le -1.5\text{ dBTP}$) established for all production outputs (including Shorts, long-form, and lyric videos).

---

### Specialist Execution: Scene-by-Scene Visual Prompts, Backgrounds, Props, Character Actions, and Animation Instructions (QC-Aligned)

To support the global audio/video quality enforcement across all active KoalaTV production outputs without violating safety, copyright, or platform gates, the following structured scene breakdown and animation instruction set is prepared.

#### Scene Definition & Visual Specifications
1. **Scene 1: Introduction / Opening Hook (Shorts & Long-Form)**
   - **Background:** Cozy, warmly lit forest clearing with gentle animated foliage sway and dynamic soft lighting.
   - **Props:** Wooden signpost reading "KoalaTV QC Checkpoint", glowing musical notes drifting upward.
   - **Character Actions:** Koala host waves enthusiastically, adjusting an audio mixing console prop with visible LED meter lights reacting to the master dialogue stem.
   - **Animation Instructions:** 24 fps, 1080x1920 (Shorts 9:16 aspect ratio) or 1920x1080 (Long-form 16:9), smooth vector interpolation, zero frame drops. Ensure key framing matches dialogue audio timing to prevent start/duration mismatches ($\le 0.20\text{s}$).

2. **Scene 2: Core Narrative / Dialogue & SFX Interplay**
   - **Background:** Clean, modern studio interior with acoustic paneling on walls.
   - **Props:** Mixing board displaying distinct waveforms for Dialogue, Music, and SFX stems.
   - **Character Actions:** Supporting character speaks clearly while background music ducks automatically under speech (-15 dB ducking threshold). SFX cues (e.g., chime on successful validation) align precisely with visual flashes.
   - **Animation Instructions:** Maintain consistent color grading (Rec. 709). Verify that no black frames or frozen video frames occur during audio stem transitions.

3. **Scene 3: Final Validation & Hash-Binding Sign-Off**
   - **Background:** Minimalist digital dashboard showing real-time ffprobe metrics, loudness readout (-16 LUFS stereo / -19 LUFS mono), and SHA256 checksum generation.
   - **Props:** Secure cryptographic badge icon, digital checkmark stamp.
   - **Character Actions:** Host nods approvingly toward the screen as the SHA256 hash stamp locks into place.
   - **Animation Instructions:** Fade-out to static black screen with exactly zero silent audio padding errors, ready for final AAC 192 kb/s 48 kHz multiplexing.

---

### Verification & Compliance Status
- **Deliverable Status:** Complete scene visual breakdown, background descriptions, prop lists, character actions, and animation instructions mapped to KoalaTV A/V QC requirements.
- **Evidence:** Documented in specialist run log.
- **Human Review / Playback Requirement:** Marked as **UNAVAILABLE / PENDING HUMAN REVIEW** (automated scene generation cannot replace mandatory human listening and visual playback sign-off by Story Editor and Child Safety Reviewer).
- **Next Action:** Handoff output to peer specialists for integration into the rendering and final validation pipeline.
