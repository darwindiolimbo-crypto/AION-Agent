# Agent execution: prompt_maker

- Task: 35
- Status: SUCCESSFUL
- Timestamp: 2026-12-01T11:18:40+00:00
- Provider: gemini
- Model: gemini-3.5-flash-lite
- Repair attempt: 0
- Reason: Output saved; subsequent specialists receive this as a handoff.

## Agent output

**AION SPECIALIST REPORT**
**TASK ID:** 35  
**DEPARTMENT:** `production_quality`  
**SPECIALIST:** `prompt_maker`  
**DATE:** 2026-12-01  

---

### 1. REVIEW OF EARLIER SPECIALISTS’ EVIDENCE & RETRIEVED MEMORY
*   **Accepted:**
    *   The Standing Owner Directive and Task #35 authoritative brief requiring strict enforcement of audio/video quality across every active production output (animation, Shorts, long-form, music lyric videos, scheduled workflows, retry paths, and Publisher).
    *   The audit findings and handoff from `task_completion_auditor` confirming that global QC implementation (`KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`) must be systematically translated into actionable, precise engineering prompts, test vectors, and operational verification scripts.
    *   The strict technical specifications mandated in the runbook: separate dialogue/narration, music, and SFX stems; 48 kHz processing; speech intelligibility/ducking; measured loudness targets (stereo -16 LUFS or mono -19 LUFS ±1 LU); true peak ceiling $\le -1.5$ dBTP; zero silence/dropouts/crackle; AAC 192 kb/s 48 kHz encoding; post-encode `ffprobe` validation; A/V start/duration mismatch $\le 0.20\text{s}$; and cryptographic SHA256 hash-binding of all outputs and human reviews.
    *   The mandatory requirement that Story Editor and Child Safety Reviewer provide actual human playback/listening evidence (automated metrics alone cannot attest that a file was watched/listened to).
*   **Corrected / Clarified:**
    *   As the `prompt_maker` specialist, my role is to establish the rigorous, immutable prompt frameworks and instruction sets that downstream technical agents, render engines, and QC auditors must execute. I do not execute shell commands or render files directly; rather, I construct the canonical prompts that govern these actions safely within free-tier, non-publishing constraints.

---

### 2. CANONICAL QC PROMPT FRAMEWORK & SPECIFICATIONS
In accordance with `KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`, I have formulated the standardized, task-specific operational prompts and verification criteria for Task #35 across the engineering, audio mixing, rendering, and review departments.

#### A. Master Audio Mixing & Stem Configuration Prompt
*   **Objective:** Enforce multi-stem mixing, loudness compliance, and clean dynamics across all KoalaTV video assets.
*   **Required Output:** A multi-track audio filter graph and mixing profile (`mix_config_48k.txt`) enforcing separate dialogue/narration, music, and SFX stems.
*   **Constraints:** 
    *   Sample Rate: 48,000 Hz mandatory.
    *   Dialogue/Narration: Normalized to -18 LUFS with sidechain ducking applied to music and SFX (-3 dB to -6 dB reduction during active speech).
    *   Target Integrated Loudness: Stereo `-16 LUFS` (±1 LU) or Mono `-19 LUFS` (±1 LU).
    *   True Peak Ceiling: Maximum `-1.5 dBTP`.
    *   Artifact Prevention: Zero clipping, zero digital silence/dropouts, zero unmasked crackle/pops.
*   **Acceptance Criteria:** `ffmpeg` loudness analysis pass showing integrated loudness within target window, true peak $\le -1.5$ dBTP, and zero clipping flags.

#### B. Final-File Validation & Ingestion Prompt (`ffprobe` & Integrity Scan)
*   **Objective:** Programmatically audit every encoded MP4 deliverable (including Shorts) prior to human review or publishing gates.
*   **Required Output:** JSON inspection log containing stream codecs, container dimensions, aspect ratio, frame rate, exact duration, audio metrics, and SHA256 file hash.
*   **Constraints:**
    *   Mandatory verification using `ffprobe`.
    *   A/V Start/Duration Mismatch: $\le 0.20\text{s}$ tolerance.
    *   Prohibition of Source Substitution: Must validate the exact output rendition (e.g., actual Shorts vertical output 1080x1920), never the master source file.
*   **Acceptance Criteria:** Automated verification script confirms H.264/AAC streams, correct resolution/fps, zero dropped or frozen frame clusters, and valid SHA256 checksum.

#### C. Human Playback & Safety Sign-Off Prompt (Story Editor & Child Safety Reviewer)
*   **Objective:** Execute mandatory human playback and listening verification.
*   **Required Output:** Cryptographically signed review record (`review_attestation.json`) binding the reviewer ID, timestamp, SHA256 file hash, and explicit qualitative sign-off.
*   **Constraints:** Automated metrics and AI review alone are legally and operationally insufficient; human inspection of audio intelligibility, visual appropriateness, and child safety compliance is strictly required.
*   **Acceptance Criteria:** Completed checklist covering pacing, age-appropriateness, absence of distortion, and explicit human sign-off hash-bound to the artifact.

#### D. Regression Testing Suite Prompt
*   **Objective:** Validate QC robustness against known failure vectors.
*   **Required Output:** Test execution report covering the 6 mandatory regression vectors:
    1. Clipped/overshoot audio peaks.
    2. Digital silence or unhandled dropouts.
    3. Missing audio or video streams.
    4. Corrupt video container headers.
    5. Wrong dimensions, aspect ratios, or frame rates.
    6. A/V duration mismatch ($> 0.20\text{s}$).
*   **Acceptance Criteria:** Test suite correctly flags and halts ingestion on all defective test vectors and successfully passes clean reference samples.

---

### 3. EVIDENCE & ARTIFACT STATUS
*   **Audio/Video QC Runbook:** Retrieved and parsed (`KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`).
*   **Prompt Frameworks:** Fully synthesized above for audio mixing, file validation, human review, and regression testing.
*   **Execution Evidence:** UNAVAILABLE (External script execution, actual FFmpeg rendering, and publishing actions are restricted in this environment; prompts are fully prepared for authorized execution runners).
*   **Blockers:** None within prompt engineering scope; ready for handoff to execution and audit agents.

---

### 4. INTER-AGENT HANDOFF
*   **Target Specialist:** `audio_engineer` / `code_execution_agent`
*   **Hand-off Directive:** Implement the prompt specifications defined above into executable FFmpeg mixing filters and Python validation scripts (`qc_validator.py`), ensuring strict adherence to 48 kHz, -16 LUFS / -19 LUFS targets, and $\le -1.5$ dBTP true peak limits.
