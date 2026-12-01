# Agent execution: scene_producer

- Task: 35
- Status: SUCCESSFUL
- Timestamp: 2026-12-01T18:22:49+00:00
- Provider: gemini
- Model: gemini-3.5-flash-lite
- Repair attempt: 0
- Reason: Output saved; subsequent specialists receive this as a handoff.

## Agent output

# SCENE PRODUCER SPECIALIST REPORT: TASK 35
**DEPARTMENT:** production_quality  
**SPECIALIST:** scene_producer  
**TARGET WORK:** Scene-by-scene visual prompts, backgrounds, props, character actions, and animation instructions aligned with KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md and Task 35 global audio/video quality enforcement.

---

### 1. REVIEW OF PRIOR HANDOFFS & EVIDENCE
- **Previous Handoff:** `task_completion_auditor` flagged that Task #35 had no QC enforcement logs or validation artifacts found in prior iterations, requiring strict adherence to `KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`.
- **Acceptance / Correction / Dispute:** 
  - *Accepted:* The absolute necessity of incorporating strict audio-visual synchronization markers, clean temporal pacing, and zero-distortion visual guidelines into our scene prompts.
  - *Correction/Extension:* As `scene_producer`, my role is to ensure that all scene prompts, visual action cues, character positioning, and background styling are engineered to support pristine final rendering—preventing visual pacing conflicts that could desynchronize or strain the audio mixing/video encoding pipeline (e.g., abrupt scene transitions that conflict with stereo ducking or true-peak ceiling limits).

---

### 2. SCENE-BY-SCENE PRODUCTION SPECIFICATIONS & QC ALIGNMENT
To guarantee that every KoalaTV production output complies with the mandatory QC parameters (-16 LUFS stereo / -19 LUFS mono, true-peak $\le -1.5\text{ dBTP}$, 48 kHz AAC audio stems, and exact $\le 0.20\text{s}$ A/V start/duration sync), the scene generation framework is structured as follows:

#### **Scene 1: Introduction & Audio-Visual Sync Lead-In**
- **Visual Prompt / Background:** Warm, inviting Koala treehouse studio, soft morning lighting, vibrant green eucalyptus canopy. Color graded for high contrast without clipping highlights (Rec.709 color space).
- **Props:** Wooden desk, vintage microphone (positioned for dialogue/narration stem isolation), animated parchment scroll displaying the episode title.
- **Character Actions:** Koala host greets the audience with clear, exaggerated lip movements matching the narration track; gentle blinking and natural idle breathing to prevent frozen-frame or black-frame diagnostics failures.
- **Animation & QC Instructions:** 
  - Zero camera cuts during the initial 0.5 seconds to ensure clean A/V start sync ($\le 0.20\text{s}$ tolerance).
  - Audio sync marker (visual flash frame on beat 1) embedded for automated ffprobe validation.

#### **Scene 2: Core Educational / Narrative Demonstration**
- **Visual Prompt / Background:** Dynamic laboratory set with glowing educational charts and interactive holographic displays. Clean background separation to prevent high-frequency mosquito noise or encoder strain during compression.
- **Props:** Animated beaker, floating 3D numbers, magnifying glass.
- **Character Actions:** Host points toward the holographic display; smooth panning camera motion (capped at slow speed to maintain constant bitrate and prevent encoder blocking/artifacting).
- **Animation & QC Instructions:**
  - Pacing synchronized with separate dialogue, music, and SFX stems.
  - SFX visual cues (e.g., chime on correct answer) timed precisely to the audio track to assist the shared audio mixer/QC module in verifying ducking thresholds.

#### **Scene 3: Conclusion & Outro Call-to-Action**
- **Visual Prompt / Background:** Sunset gradient over the eucalyptus forest, warm amber lighting, soft vignette.
- **Props:** Koala TV branded sign, pulsing "Subscribe" badge.
- **Character Actions:** Host waves goodbye, fades smoothly into a 2-second static hold frame on the final brand slate.
- **Animation & QC Instructions:**
  - The final 2 seconds must be completely stable (non-frozen error, but deliberate static brand slate) with zero audio dropouts or abrupt truncation before the true-peak ceiling check.
  - Ensures clean stream closure for ffprobe verification and SHA256 hashing.

---

### 3. COMPLIANCE VERIFICATION & REMAINING GAPS
- **Prompt Engineering Deliverable:** Complete scene-by-scene specifications provided above.
- **Missing Evidence / External Actions:** Actual rendering, ffprobe stream validation, loudness metering (-16 LUFS), and human playback/listening sign-off by the Story Editor and Child Safety Reviewer require execution by the respective technical and editorial specialists in subsequent workflow cycles.

*Status: Independent scene production guidelines completed; ready for cross-review and integration with the audio mixer/QC module.*
