# Agent execution: prompt_maker

- Task: 35
- Status: SUCCESSFUL
- Timestamp: 2026-12-01T18:22:49+00:00
- Provider: gemini
- Model: gemini-3.5-flash-lite
- Repair attempt: 0
- Reason: Output saved; subsequent specialists receive this as a handoff.

## Agent output

### Specialist Execution: `prompt_maker` (Task 35)

#### 1. Inspection of Memory, Prior Handoffs, and Canonical Operating Policy
* **Canonical Policy / Runbook Reference**: `KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md` (mandating multi-stem audio mixing, 48 kHz processing, dialogue/narration ducking, measured loudness targets: stereo -16 LUFS / mono -19 LUFS ±1 LU, true peak <= -1.5 dBTP, AAC 192 kb/s audio, rigorous post-encode validation via `ffprobe`/full decode checks, A/V start/duration mismatch <= 0.20s, SHA256 hash-binding, human playback/listening evidence requirements by Story Editor and Child Safety Reviewer, and strict hash invalidation on any rerender/metadata change).
* **Prior Handoff Audit (`task_completion_auditor`)**: Noted that task #35 audit was `not_started` due to missing QC enforcement logs/validation artifacts, requiring prompt implementation and technical definition of the shared audio mixer/QC validation module.
* **Agreement/Dispute**: Accept the auditor's finding. The core production pipelines (animation, Shorts, long-form, music lyric videos) require precise, standardized, task-specific prompts to guide automated rendering, audio mixing, post-encode validation, and human review without bypassing safety or child-protection gates.

---

#### 2. Concrete Deliverable: Precise Task-Specific Prompts for Task 35 Pipeline

Below are the exact, task-specific prompts structured for the engineering, production, and QC specialists to execute Task 35 in alignment with `KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`.

---

### Prompt 1: Audio Stem Mixer & Normalization Module Prompt (`prompt_audio_mixer_qc`)
```text
OBJECTIVE: Implement and execute the shared audio mixer and QC module for all KoalaTV production outputs (animation, Shorts, long-form, music lyric videos) in strict accordance with KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md.
INPUTS: Separate dialogue/narration stems, background music stems, and sound effect (SFX) stems. Sample rate: 48 kHz.
CONSTRAINTS & REQUIREMENTS:
1. Apply dialogue/narration intelligibility processing with sidechain ducking on music and SFX stems.
2. Enforce loudness normalization: Default final target stereo -16 LUFS (or mono -19 LUFS) ±1 LU.
3. Enforce true-peak ceiling: <= -1.5 dBTP to prevent inter-sample clipping and distortion.
4. Ensure zero silence dropouts, unwanted crackle, or DC offset across all stems.
5. Output format: AAC 192 kb/s, 48 kHz audio stream.
EVIDENCE REQUIREMENTS: Generate JSON log containing measured integrated LUFS, max true peak, dynamic range, and stem mixing ratios.
ACCEPTANCE CRITERIA: Audio stream passes automated compliance check against loudness and true-peak thresholds before muxing.
SAFETY & RIGHTS: Never bypass safety filtering or child-protection audio review gates.
```

---

### Prompt 2: Final Encoded-File Validation & Invalidation Module Prompt (`prompt_final_file_validator`)
```text
OBJECTIVE: Execute mandatory post-encode validation on every final MP4/render output before publisher queueing, ensuring zero reliance on source master metadata.
INPUTS: Final rendered MP4 file for the specific rendition (e.g., Shorts output, long-form output).
CONSTRAINTS & REQUIREMENTS:
1. Run programmatic deep inspection using ffprobe and full decode verification.
2. Verify streams and codecs: Video H.264/HEVC, Audio AAC 192 kb/s 48 kHz stereo/mono.
3. Validate container dimensions, exact aspect ratio, framerate (fps), and runtime duration.
4. Check audio metrics for clipping, digital silence, and dropouts.
5. Run black/frozen-frame diagnostics.
6. Verify A/V start/duration synchronization mismatch <= 0.20s.
7. Compute and store SHA256 hash of the final verified file. Hash-bind all reviews and publisher approvals; invalidate automatically upon any rerender, thumbnail change, or metadata modification.
EVIDENCE REQUIREMENTS: Stored JSON validation report containing ffprobe output, sync delta, and SHA256 checksum.
ACCEPTANCE CRITERIA: All validation checks return PASS status; SHA256 hash successfully registered.
SAFETY & RIGHTS: Automated metrics alone do not grant release approval; human review gates remain mandatory.
```

---

### Prompt 3: Human Playback & Review Gate Prompt (`prompt_human_review_gate`)
```text
OBJECTIVE: Execute mandatory human listening and visual review by the Story Editor and Child Safety Reviewer as mandated by KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md.
INPUTS: Final validated MP4 file and corresponding SHA256 hash.
CONSTRAINTS & REQUIREMENTS:
1. Story Editor must perform full end-to-end playback and listening verification to confirm narrative flow, visual sync, and absence of audio artifacts.
2. Child Safety Reviewer must inspect content and audio for age-appropriate safety, compliance, and zero policy violations.
3. Automated metrics/AI review alone cannot attest that the file was watched/listened to; human sign-off with timestamp and reviewer ID is strictly required.
EVIDENCE REQUIREMENTS: Signed review attestation log containing reviewer IDs, exact timestamp, SHA256 verification confirmation, and qualitative sign-off notes.
ACCEPTANCE CRITERIA: Dual sign-off (Story Editor + Child Safety Reviewer) recorded in canonical task state.
SAFETY & RIGHTS: Never bypass human approval or child-protection release gates.
```

---

### Prompt 4: Regression Test Suite Prompt (`prompt_qc_regression_tests`)
```text
OBJECTIVE: Implement and execute automated regression tests for the KoalaTV audio/video QC pipeline.
TEST SCENARIOS:
1. Clipped/overshoot audio detection (-1.5 dBTP ceiling violation).
2. Digital silence or missing audio stream detection.
3. Corrupt or unparseable video stream detection.
4. Wrong container dimensions, incorrect aspect ratio, or mismatched framerate.
5. A/V start/duration synchronization mismatch > 0.20s.
6. Clean baseline sample (verify PASS status on compliant 48 kHz AAC / -16 LUFS media).
EVIDENCE REQUIREMENTS: Test execution logs showing successful detection and blocking of non-compliant fixtures and successful passage of the clean sample.
ACCEPTANCE CRITERIA: 100% test coverage of specified regression conditions with zero false negatives on clean samples.
SAFETY & RIGHTS: Local testing only; free-tier execution constraints apply.
```

---

#### 3. Summary of Status & Next Action
* **Status**: Prompts created and structured in compliance with `KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`.
* **Missing Evidence**: Execution logs and actual render/validation artifacts remain pending integration into the execution pipeline by downstream specialists.
* **Responsible Agent**: `production_quality` execution lead / engineering specialist.
* **Next Action**: Hand off these precise prompts to the execution specialist to run the audio mixing module, final file validator, regression test suite, and record human review sign-offs.
