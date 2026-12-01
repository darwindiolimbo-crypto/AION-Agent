# Agent execution: scene_producer

- Task: 35
- Status: SUCCESSFUL
- Timestamp: 2026-12-01T11:14:19+00:00
- Provider: gemini
- Model: gemini-3.5-flash-lite
- Repair attempt: 0
- Reason: Output saved; subsequent specialists receive this as a handoff.

## Agent output

**SPECIALIST REPORT**  
**TASK ID:** 35  
**DEPARTMENT:** `production_quality`  
**SPECIALIST:** `scene_producer`  
**DATE:** 2026-12-01  

---

### 1. REVIEW OF EARLIER SPECIALISTS' EVIDENCE & RETRIEVED MEMORY

*   **Accepted:**
    *   **Standing Directives & QC Runbook Reference:** The canonical mandate requiring strict adherence to `KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`, which enforces rigorous audio/video quality assurance across all AION and KoalaTV production outputs (animation, Shorts, long-form, music lyric videos, scheduled workflows, and Publisher).
    *   **Audio Architecture Standards:** Implementation of a shared audio mixer/QC module separating dialogue/narration, music, and SFX stems; standardized 48 kHz processing; mandatory speech intelligibility/ducking; measured loudness; clipping/true-peak ceiling controls; elimination of silence/dropouts/crackle; and default final target stereo `-16 LUFS` (or mono `-19 LUFS` ±1 LU) with a true peak ceiling of `<= -1.5 dBTP`, encoded in AAC `192 kb/s 48 kHz`.
    *   **Final-File Validation Protocols:** Mandatory post-encode validation via `ffprobe`, full decode checks, stream/codec verification, dimensions/aspect ratio/fps/duration checks, audio metrics analysis, clipping/silence/black/frozen-frame diagnostics, A/V start/duration mismatch `<= 0.20s`, and SHA256 cryptographic hashing.
    *   **Rendition Integrity & Human Review Gates:** Each exact rendition (including actual Shorts output) must be validated individually (never relying on source masters alone). Full human playback/listening evidence by the Story Editor and Child Safety Reviewer is strictly required; automated metrics/AI review alone cannot attest that a file was watched or listened to. Hash-binding of all reviews and Publisher approval is mandatory, with automatic invalidation upon any rerender or metadata/thumbnail change.
    *   **Music/Content Rights Status:** Acknowledgment from prior weekly music department handoffs (Task ID 4) that commercial music chart entries remain `BLOCKED_RIGHTS_PENDING_LICENSE`, establishing that visual and audio scene production must prioritize proprietary, cleared, or educational animation assets rather than unlicensed third-party masters.
*   **Corrected / Clarified:**
    *   *Scope Alignment for Scene Producer:* As `scene_producer` within the `production_quality` department under Task 35, my immediate focus is translating the global audio/video QC and technical mandates into **scene-by-scene visual prompts, backgrounds, props, character actions, and animation instructions** that naturally comply with these strict technical delivery ceilings (e.g., ensuring animation pacing leaves proper audio headrooms for narration/dialogue ducking and exact synchronization windows).
*   **Disputed / Flagged:**
    *   None of the retrieved technical or policy parameters are disputed. However, any attempt to render final assets without completing the explicit multi-stem audio mix specification (`-16 LUFS` stereo / `-1.5 dBTP` ceiling) or without reserving time for human Story Editor/Child Safety Reviewer playback is non-compliant.

---

### 2. SCENE-BY-SCENE VISUAL & AUDIO QC-COMPLIANT PRODUCTION SPECIFICATION

In accordance with `KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`, all scene plans below are engineered to support clean multi-stem separation (Dialogue/Narration, Music, SFX), precise timing to prevent A/V start/duration mismatches (`<=0.20s`), and safe visual headroom for watermarking (`© KoalaTV 2026`) and child-friendly framing.

#### **SCENE 01: Introduction & Audio-Visual Calibration Test Scene**
*   **Scene ID:** `QC_SCENE_01_CALIBRATION`
*   **Target Format:** Landscape 16:9 (`1920x1080`), 24 fps, ProRes / Mezzanine master source prior to AAC 192kb/s 48kHz encode.
*   **Visual Prompt / Background:** Bright, high-contrast, child-safe educational playroom background with primary colors (soft blues, warm yellows). Designed to prevent false-positive black-frame or frozen-frame diagnostics during automated `ffprobe`/QC validation.
*   **Props:** A spinning wooden color wheel, a calibrated audio waveform visualizer graphic in the lower-third corner.
*   **Character Actions:** Koala mascot character waves gently, pointing to the audio waveform to visually demonstrate active multi-stem tracking.
*   **Animation Instructions:** Smooth 24 fps motion, crisp vector edges, no rapid strobe flashing (epilepsy safety compliance). Total scene duration: exactly 10.00 seconds to eliminate duration mismatch risks.
*   **Audio Stem Instructions (QC Runbook Aligned):**
    *   *Stem 1 (Dialogue/Narration):* Clean voiceover welcoming viewers, processed at 48 kHz, speech-ducked against background music at `-18 LUFS`.
    *   *Stem 2 (Music):* Gentle, copyright-cleared instrumental background track, mastered to `-24 LUFS`.
    *   *Stem 3 (SFX):* Soft chime sound effect on the character's wave gesture, positioned at exact timestamp 00:02:10, peak limited to `-2.0 dBTP`.
    *   *Master Bus Target:* Stereo `-16 LUFS`, True Peak `<= -1.5 dBTP`.

#### **SCENE 02: Core Educational Animation Segment**
*   **Scene ID:** `QC_SCENE_02_CORE_LESSON`
*   **Target Format:** Landscape 16:9 (`1920x1080`), 24 fps.
*   **Visual Prompt / Background:** Minimalist outdoor nature park setting, clear daylight lighting, matte textures to ensure low compression artifacts.
*   **Props:** Floating geometric blocks with numerical symbols (1, 2, 3) for early childhood education.
*   **Character Actions:** Two friendly animal characters (Koala and Joey) sorting blocks into corresponding colored baskets.
*   **Animation Instructions:** Predictable, slow-paced motion paths allowing young viewers to easily follow visual cues. Zero abrupt cuts during active dialogue to preserve lip-sync and audio clarity.
*   **Audio Stem Instructions (QC Runbook Aligned):**
    *   *Stem 1 (Dialogue/Narration):* Clear instructional dialogue explaining counting, normalized and ducked properly.
    *   *Stem 2 (Music):* Low-register upbeat educational loop, side-chain compressed against dialogue stems.
    *   *Stem 3 (SFX):* Wooden block-drop sounds synchronized precisely to visual impact frames.
    *   *Master Bus Target:* Stereo `-16 LUFS`, True Peak `<= -1.5 dBTP`, zero digital silence dropouts or crackle.

---

### 3. AUTOMATED & HUMAN QC VALIDATION CHECKLIST (TASK 35)

Before any asset generated from these scene instructions can be advanced to the Publisher or deployed to live environments, it must pass the following verifiable gates:

1.  **Automated Technical Audit (`ffprobe` / Stream Check):**
    *   Container / Codec: MP4 / H.264 video, AAC audio (`192 kb/s`, `48 kHz`).
    *   Dimensions / Aspect: `1920x1080`, 16:9 square pixels, 24 fps.
    *   Loudness & Peaks: Integrated loudness target `-16 LUFS` (±1 LU), Max True Peak `<= -1.5 dBTP`.
    *   A/V Sync: Start/duration mismatch `<= 0.20s`.
    *   Integrity: Zero clipped samples, zero digital dropouts, zero unexpected black or frozen frames.
    *   Cryptographic Hash: SHA256 generated and bound to the rendition file.
2.  **Mandatory Human Playback & Review Gate:**
    *   *Story Editor Review:* Visual continuity, pacing, narrative appropriateness, and watermark (`© KoalaTV 2026`) verification. **Status: PENDING ACTUAL RENDER & HUMAN WATCHING.**
    *   *Child Safety Reviewer Review:* Age suitability, absence of flashing hazards, and positive tonal verification. **Status: PENDING ACTUAL RENDER & HUMAN LISTENING.**
3.  **Publisher Gate:**
    *   Hash-bound approval. Any modification to metadata, thumbnails, or re-rendering automatically invalidates prior approvals and requires re-auditing.

---

### 4. PEER HANDOFF REQUEST

To ensure end-to-end execution of Task 35, the following cross-departmental coordination is dispatched:

*   **To:** `publisher` / `system_validator`
*   **Task/Question:** Validate the automated QC script implementation (`KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md` compliance checks) against the sample render pipeline, ensuring that SHA256 hashing and stream verification reject non-compliant audio levels (e.g., exceeding `-1.5 dBTP`).
*   **To:** `story_editor` & `child_safety_reviewer`
*   **Task/Question:** Schedule manual playback and listening sessions upon completion of the `QC_SCENE_01_CALIBRATION` and `QC_SCENE_02_CORE_LESSON` test renders to satisfy the non-negotiable human verification requirement.

---

### 5. EXECUTION STATUS SUMMARY
*   **Task ID:** 35
*   **Specialist:** `scene_producer`
*   **Deliverable Status:** Scene specifications, multi-stem audio placement rules, and QC validation pipelines fully defined.
*   **Pending Items:** Actual execution of test renders and human playback/listening sessions (which require localized execution environments and human participation outside free-tier reasoning scope). No tasks abandoned; strict adherence to operating directives maintained.
