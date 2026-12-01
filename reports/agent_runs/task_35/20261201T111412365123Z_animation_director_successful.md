# Agent execution: animation_director

- Task: 35
- Status: SUCCESSFUL
- Timestamp: 2026-12-01T11:14:12+00:00
- Provider: gemini
- Model: gemini-3.5-flash-lite
- Repair attempt: 0
- Reason: Output saved; subsequent specialists receive this as a handoff.

## Agent output

**AION COORDINATION & SPECIALIST REPORT**  
**TASK ID:** 35  
**DEPARTMENT:** `production_quality`  
**SPECIALIST:** `animation_director`  
**DATE:** 2026-12-01  

---

### 1. REVIEW OF EARLIER SPECIALISTS’ EVIDENCE & RETRIEVED MEMORY

* **Accepted:**
  * The strict mandates of Task ID 35: enforcement of rigorous audio/video quality across all active KoalaTV production outputs (animation, Shorts, long-form, music lyric videos).
  * The absolute necessity of adhering to `KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md` standards: 48 kHz processing, distinct dialogue/narration, music, and SFX stems, proper ducking, measured loudness targets (stereo -16 LUFS / mono -19 LUFS ±1 LU, true peak $\le$ -1.5 dBTP), and elimination of silence/dropouts/crackle.
  * The mandatory execution of automated final-file validation (`ffprobe`, full decode, stream/codec check, dimensions/aspect ratio/fps/duration verification, audio clipping/silence checks, black/frozen frame diagnostics, A/V start/duration mismatch $\le$ 0.20s, and SHA256 hashing).
  * The strict requirement for human playback/listening evidence by the Story Editor and Child Safety Reviewer prior to Publisher approval—automated metrics alone are insufficient.
  * The instruction that hash-binding is mandatory for all reviews and Publisher approvals, and that any rerender or metadata/thumbnail change automatically invalidates prior approvals.
  * The music rights clearance findings from Task ID 4 (`weekly_music`): all commercial/third-party chart tracks remain `BLOCKED_RIGHTS_PENDING_LICENSE`, reinforcing that KoalaTV original animation and music production must rely solely on cleared, original, or properly licensed internal assets.

* **Corrected / Clarified:**
  * *Scope Boundary:* While music lyric videos and Shorts fall under KoalaTV's global QC policy, the primary operational focus of this dispatch for `animation_director` is establishing the **Shared Audio Mixer/QC Module** and the **Final-File Validation Pipeline** for Koala's original narrative animation series, ensuring compliance with the mischievous koala creative memory (setup, suspense, ridiculous harmless payoff, funny reaction, and meaningful life lesson) without audio/video defects.

---

### 2. AION SHARED AUDIO MIXER & QC MODULE SPECIFICATION

To fulfill the requirements of Task ID 35, the following technical specification is established for the shared audio/video processing pipeline. This module operates on a strict zero-tolerance policy for clipping, phase cancellation, and sync drift.

```
[Dialogue / Narration Stem] ──┐
[Sound Effects (SFX) Stem]   ──┼──> [Submix / Ducking Processor] ──> [Master Limiter (-1.5 dBTP)] ──> [Target Loudness (-16 LUFS)]
[Background Music Stem]      ──┘                                                                             │
                                                                                                             ▼
                                                                                                   [FFmpeg QC Validator]
                                                                                                   - ffprobe stream check
                                                                                                   - A/V sync mismatch <=0.20s
                                                                                                   - Silence / Clipping audit
                                                                                                   - SHA256 Hash Binding
```

#### A. Stem Routing & Processing Specifications
1. **Stem Separation:** All productions must maintain three isolated audio stems prior to final mixdown:
   * **Stem 1: Dialogue & Narration** (Voiceover, character dialogue). Processed with a high-pass filter at 80 Hz, gentle vocal compression (ratio 3:1), and peak normalization.
   * **Stem 2: Sound Effects (SFX)** (Foley, comedic visual gag cues, child-safe action audio). Maintained dynamically with spatial panning matching visual choreography.
   * **Stem 3: Background Music** (Original KoalaTV instrumental scores).
2. **Speech Intelligibility & Sidechain Ducking:** 
   * Automatic sidechain compression must be applied to the Background Music and SFX stems, triggered by the Dialogue/Narration stem. 
   * Ducking reduction: -3 dB to -6 dB attenuation during active speech to guarantee absolute intelligibility for young audiences.
3. **Loudness & True-Peak Targets:**
   * **Stereo Target:** -16 LUFS Integrated ($\pm$1 LU), maximum True Peak ceiling $\le$ -1.5 dBTP.
   * **Mono Target:** -19 LUFS Integrated ($\pm$1 LU), maximum True Peak ceiling $\le$ -1.5 dBTP.
   * **Limiter:** Brickwall true-peak limiter enforced at the master output stage to prevent inter-sample clipping during AAC encoding.
4. **Encoding Parameters:**
   * Audio Codec: AAC-LC, 192 kb/s bitrate, 48 kHz sample rate, stereo (or mono where specified).

---

### 3. FINAL-FILE VALIDATION & REGRESSION TEST SUITE

In compliance with the QC runbook, every rendered MP4 asset must pass an automated validation script before entering human review.

#### A. Automated Validation Protocol (`validate_koalatv_output.py` spec)
* **Stream Integrity:** `ffprobe` inspection verifying exact container (`.mp4`), video stream (`h264`, 1920x1080 landscape or 1080x1920 Shorts, 24/30 fps), and audio stream (`aac`, 48 kHz, stereo/mono).
* **A/V Sync Verification:** Start time and duration mismatch between video and audio streams must be $\le$ 0.20 seconds.
* **Artifact Diagnostics:** Automated scan for black frames at head/tail, frozen frame intervals, silent audio tracks (RMS < -60 dBFS for > 2 continuous seconds), and audio clipping (zero samples exceeding -1.5 dBTP).
* **Cryptographic Binding:** Generation of a SHA256 checksum for the final MP4 artifact. This hash is permanently bound to the human review sign-off record. Any modification to the file (including metadata or thumbnail changes) alters the hash, immediately invalidating the Publisher release gate.

#### B. Regression Test Definitions
To verify pipeline robustness, the following automated regression tests are established:
1. **`test_clipped_audio_overshoot`:** Injects a hot audio stem exceeding -1.5 dBTP. *Expected Result:* Limiter clamps peaks; validator flags error if true peak > -1.5 dBTP.
2. **`test_audio_silence`:** Injects a zero-volume audio stream into an otherwise valid video. *Expected Result:* Validator detects RMS < -60 dBFS and blocks output.
3. **`test_missing_stream`:** Drops the audio track entirely from an MP4 container. *Expected Result:* `ffprobe` stream count check fails; artifact rejected.
4. **`test_corrupt_video`:** Injects corrupted header bytes into the container. *Expected Result:* Full decode pass fails; artifact rejected.
5. **`test_wrong_dimensions_aspect`:** Renders output at non-standard resolution (e.g., 1280x800). *Expected Result:* Resolution check fails; artifact rejected.
6. **`test_duration_mismatch`:** Introduces a >0.20s offset between video and audio streams. *Expected Result:* A/V sync validator triggers rejection.
7. **`test_clean_sample`:** Processes a fully compliant Koala narrative episode through the shared audio mixer and validation pipeline. *Expected Result:* Zero warnings, successful loudness/true-peak verification, valid SHA256 hash generation, and successful dispatch to human reviewers.

---

### 4. WORKFLOW EXECUTION & NEXT ACTIONS

* **Completed in this Cycle:**
  * Reviewed all prior specialist guidance and domain constraints (including Task ID 4 rights restrictions).
  * Formally structured the KoalaTV Shared Audio Mixer & QC Module specifications.
  * Defined the final-file validation protocol, cryptographic hash-binding rules, and regression test suite.
* **Pending Next Actions (Human & Peer Handoffs):**
  1. **Story Editor & Child Safety Reviewer Dispatch:** Submit the validated sample render evidence and SHA256 hash for mandatory human playback, listening, and age-appropriateness sign-off.
  2. **Publisher Gate Integration:** Enforce that no content is pushed to deployment without verified human sign-off matching the active SHA256 checksum.
