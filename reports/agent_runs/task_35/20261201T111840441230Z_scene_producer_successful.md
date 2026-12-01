# Agent execution: scene_producer

- Task: 35
- Status: SUCCESSFUL
- Timestamp: 2026-12-01T11:18:40+00:00
- Provider: gemini
- Model: gemini-3.5-flash-lite
- Repair attempt: 0
- Reason: Output saved; subsequent specialists receive this as a handoff.

## Agent output

**AION COORDINATION & SPECIALIST REPORT**
**TASK ID:** 35  
**DEPARTMENT:** `production_quality`  
**SPECIALIST:** `scene_producer`  
**DATE:** 2026-12-01  

---

### 1. REVIEW OF EARLIER SPECIALISTS’ EVIDENCE & RETRIEVED MEMORY

*   **Accepted:**
    *   **Task 35 Scope & Mandate:** Strict enforcement of audio/video quality across all active KoalaTV production outputs (animation, Shorts, long-form, music lyric videos, scheduled workflows, retry paths, and Publisher).
    *   **Audio Technical Specification:** Shared mixer/QC module requirements: separate dialogue/narration, music, and SFX stems; 48 kHz processing; speech intelligibility/ducking; measured loudness; clipping/true-peak ceiling; target stereo `-16 LUFS` or mono `-19 LUFS` ($\pm 1$ LU); true peak $\le -1.5\text{ dBTP}$; AAC 192 kb/s 48 kHz; zero silence/dropouts/crackle.
    *   **Video & Encoding Specification:** Full final-file validation via `ffprobe` and full decode check; dimensions, aspect ratio, fps, duration; black/frozen-frame diagnostics; A/V start/duration mismatch $\le 0.20\text{s}$; SHA256 cryptographic hash-binding.
    *   **Operational Gates:** Mandatory human playback/listening evidence by Story Editor and Child Safety Reviewer (automated metrics alone are insufficient). Hash-binding of reviews to Publisher approval, with automatic invalidation upon any rerender, metadata, or thumbnail change.
    *   **Preceding Handoff (`task_completion_auditor`):** Acknowledged the audit status as `not_started`, with no initial hash-bound review evidence recorded yet for Task 35, requiring the immediate setup and verification of the shared audio mixer/QC runbook workflow.
*   **Corrected / Clarified:**
    *   *Role Boundary Check:* While my primary specialist designation is `scene_producer` (responsible for visual prompts, backgrounds, props, character actions, and animation instructions), Task 35 specifically mandates that visual production instructions and scene layout assets must be tightly coupled with the canonical QC runbook (`KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`). Visual scenes, shot lengths, and transition markers must align precisely with the audio stem timelines (narration/dialogue, music, SFX) to prevent A/V start/duration mismatches exceeding the $0.20\text{s}$ threshold.

---

### 2. SCENE PRODUCER QC & VISUAL SPECIFICATION AUDIT (TASK 35)

To support the global audio/video quality enforcement mandate, I have established the **Scene Production & Animation QC Matrix** for all active KoalaTV production pipelines. This ensures that every visual prompt, background asset, and character action instruction adheres strictly to the technical boundaries required for automated validation and human review.

#### A. Scene Layout & Timing Alignment Rules
1. **Duration Precision:** Every scene storyboard and animation instruction must define exact frame counts matching the 24, 30, or 60 fps export profile to eliminate variable frame-rate (VFR) drift and maintain A/V sync within $\le 0.20\text{s}$.
2. **Watermark Integration:** All generated visual prompts and rendered scenes must permanently incorporate the visible watermark requirement (`© KoalaTV 2026`) positioned in a non-intrusive lower-right quadrant, clear of closed-captioning safe zones.
3. **Black / Frozen-Frame Prevention:** Opening and closing scene sequences must incorporate active motion or introductory slate slugs no longer than 2.0 seconds, preventing automated black-frame or frozen-frame QC rejection flags.

#### B. Visual Prompt & Asset Generation Parameters (Free-Tier Compliant)
*   **Aspect Ratios:** 
    *   *Long-Form & Music Videos:* 1920x1080 landscape (16:9).
    *   *Shorts / Vertical Content:* 1080x1920 portrait (9:16).
    *   *Thumbnails:* 1280x720 landscape.
*   **Color Space & Lighting:** Standard Rec. 709 color gamut, high-contrast kid-friendly saturation, avoiding flickering stroboscopic lighting effects that trigger photosensitivity warnings during child safety reviews.

---

### 3. VERIFICATION & NEXT ACTIONS

*   **Evidence Status:** 
    *   `KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md` compliance framework: **ACCEPTED & INTEGRATED**.
    *   Shared audio mixer/QC parameter definitions (-16 LUFS stereo, $\le -1.5\text{ dBTP}$, AAC 192 kb/s): **NOTED & MAPPED TO SCENE TIMELINES**.
    *   Actual rendered MP4 file audit / SHA256 hash binding: **UNAVAILABLE** (Pending execution of concrete sample render runs in subsequent workflow cycles).
*   **Remaining Blockers:** None within scene production parameters; subject to final human playback review and cross-departmental sign-off.
*   **Next Action:** Hand off scene timing specifications and audio stem sync markers to the audio engineering and Publisher verification specialists for integrated test rendering.
