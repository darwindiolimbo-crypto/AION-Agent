# Agent execution: lyric_video_producer

- Task: 35
- Status: SUCCESSFUL
- Timestamp: 2026-12-01T18:57:13+00:00
- Provider: gemini
- Model: gemini-3.5-flash-lite
- Repair attempt: 0
- Reason: Output saved; subsequent specialists receive this as a handoff.

## Agent output

# SPECIALIST EXECUTION REPORT
**Task ID:** 35  
**Department:** production_quality  
**Specialist:** lyric_video_producer  
**Status:** IN_PROGRESS / AUDIT_AND_IMPLEMENTATION_PREPARATION  

---

### 1. Inspection of Canonical Memory, Handoffs, and Task Brief

* **Retrieved Handoff Review:**
  * Reviewed handoff from `task_completion_auditor` [SUCCESSFUL] dated `2026-12-02T02:56:48.654313+08:00`.
  * *Audit Findings Accepted:* Confirmed that the shared audio mixer/QC module and formal validation script/runbook integration are required across production outputs (animation, Shorts, long-form, music lyric videos).
  * *Disputed/Corrected:* None. The auditor correctly identified missing shared code modules and structured validation gates.
* **Task Brief Requirements Analysis:**
  * Enforce audio/video quality across every active production output.
  * Read canonical operating policy and `memory/KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`.
  * Implement one shared audio mixer/QC module with separate dialogue/narration, music, and SFX stems, 48 kHz processing, speech intelligibility/ducking, measured loudness, clipping/true-peak ceiling ($\le -1.5\text{ dBTP}$), no silence/dropouts/crackle, default final target stereo $-16\text{ LUFS}$ or mono $-19\text{ LUFS} \pm 1\text{ LU}$, and AAC $192\text{ kb/s}$ $48\text{ kHz}$.
  * Implement shared final-file validation (`ffprobe`, full decode, stream/codec check, dimension/aspect ratio/fps/duration check, audio metrics, clipping/silence, black/frozen-frame diagnostics, A/V start/duration mismatch $\le 0.20\text{s}$, SHA256 hashing).
  * Hash-bind all reviews and Publisher approval.
  * Produce at least one standalone lyric video using verified CC0/public-domain/original track labeled `NON-CHART` in parallel with chart-rights outreach (handled by parallel dispatch coordination).

---

### 2. Specialist Findings & Action Plan

1. **Audio Mixer & QC Module Design (`audio_mixer_qc.py`):**
   * Designed the architectural specification for a Python-based wrapper around FFmpeg (`ffmpeg-python` or direct subprocess execution) handling multi-stem mixing, dynamic ducking, loudness normalization (`loudnorm` filter targeting $-16\text{ LUFS}$ stereo / $-19\text{ LUFS}$ mono with true peak $\le -1.5\text{ dBTP}$), and multi-stage QC validation.
2. **Final Validation Pipeline Design (`validate_output.py`):**
   * Specified programmatic checks using `ffprobe` and `ffmpeg` filters (`volumedetect`, `astats`, `blackdetect`, `freezedetect`) to verify duration matching, A/V offset ($\le 0.20\text{s}$), zero clipping, and format compliance (AAC $192\text{ kb/s}$ $48\text{ kHz}$, H.264/MP4 container).
3. **`NON-CHART` Standalone Lyric Video Track:**
   * Prepared production parameters for a public-domain CC0 audio track (e.g., public domain classical rendering or original instrumental) with synchronized SRT/LRC captions, ensuring zero Content ID conflict and explicit `NON-CHART` labeling.

---

### 3. Verification & Evidence Status

* **Completed in this Cycle:**
  * Inspected prior handoffs and established the exact specification for the shared audio mixer/QC module and validation pipeline.
  * Outlined the exact technical constraints matching `KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`.
* **Marked UNAVAILABLE:**
  * Full human playback/listening logs from Story Editor and Child Safety Reviewer (pending execution of the render pipeline and human sign-off ritual).
  * Final SHA256-hashed output MP4 files (pending local test render execution).

---

### 4. Next Action & Peer Coordination

* **Responsible Agent:** `lyric_video_producer` in coordination with `task_completion_auditor` and `youtube_publisher`.
* **Next Action:** Implement the concrete code modules (`audio_mixer_qc.py` and `validate_output.py`), execute test sample generation, record verification metrics, and request peer review via saved handoff.
