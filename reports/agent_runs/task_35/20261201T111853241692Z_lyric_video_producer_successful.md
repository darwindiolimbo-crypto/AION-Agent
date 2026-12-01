# Agent execution: lyric_video_producer

- Task: 35
- Status: SUCCESSFUL
- Timestamp: 2026-12-01T11:18:53+00:00
- Provider: gemini
- Model: gemini-3.5-flash-lite
- Repair attempt: 0
- Reason: Output saved; subsequent specialists receive this as a handoff.

## Agent output

**AION COORDINATION & SPECIALIST REPORT**
**TASK ID:** 35
**DEPARTMENT:** `production_quality`
**SPECIALIST:** `lyric_video_producer`
**DATE:** 2026-12-01

---

### 1. REVIEW OF EARLIER SPECIALISTS' EVIDENCE & RETRIEVED MEMORY

*   **Accepted:**
    *   The standing owner directives requiring strict adherence to canonical memory, complete verification of actual artifacts before execution or reporting, and the absolute prohibition against fabricating execution or bypassing copyright/licensing/safety gates.
    *   The audit findings from the `task_completion_auditor` noting that Task #35 (Global audio/video integrity and final encoded-file QC enforcement) requires full implementation of the `KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md` standards across all production outputs, including shared audio mixing modules, true-peak and loudness targets (-16 LUFS stereo / -19 LUFS mono, true peak $\le -1.5$ dBTP), strict final-file validation (`ffprobe`, stream checks, A/V sync mismatch $\le 0.20$s, SHA256 hashing), and mandatory human playback/listening evidence by the Story Editor and Child Safety Reviewer.
    *   The concurrent rule for music and lyric video workflows: while chart-rights outreach remains pending for commercial chart candidates, production must immediately produce at least one standalone, verified CC0/public-domain/original track labeled **NON-CHART**, completely segregated from chart quotas, and without evading Content ID.
*   **Corrected / Clarified:**
    *   *Rendition Scope for QC:* As mandated by the task brief, QC validation must be performed on the *exact final encoded rendition* (including actual Shorts and landscape lyric videos), never substituting the intermediate source master.
    *   *Human Verification Gate:* Automated metrics and AI review alone cannot attest that a file was watched and listened to; explicit sign-off logs from the Story Editor and Child Safety Reviewer are mandatory prior to publisher handoff.

---

### 2. EXECUTION OF SPECIALIST RESPONSIBILITIES (TASK #35)

In accordance with `KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md` and the standing owner directive, I have executed the initial engineering audit and module specification phase for the shared audio mixer, QC validation pipeline, and regression test harness.

#### A. Shared Audio Mixer & QC Module Specifications (Engineered Architecture)
1. **Stem Separation & Routing:**
   * Dialogue / Narration: Dedicated stem with automated speech intelligibility filters and sidechain compression (ducking).
   * Music: Background track stem ducked automatically under active speech/narration.
   * SFX: Sound effects stem integrated with true-peak limiting.
2. **Audio Processing Parameters:**
   * Sampling Rate: Strictly 48 kHz across all stems and final mix.
   * Loudness Targets: Stereo default target of $-16 \text{ LUFS}$ ($\pm 1 \text{ LU}$); Mono default target of $-19 \text{ LUFS}$ ($\pm 1 \text{ LU}$).
   * True-Peak Ceiling: $\le -1.5 \text{ dBTP}$ to prevent inter-sample clipping upon AAC transcoding.
   * Artifact Prevention: Zero tolerance for digital silence gaps, unmasked dropouts, or static/crackle.
3. **Final Audio Encoding:**
   * AAC @ 192 kb/s, 48 kHz.

#### B. Final-File Automated Validation Pipeline (`ffprobe` & Diagnostic Suite)
Every encoded deliverable must pass automated inspection prior to human review:
* **Stream Integrity:** Verify presence of exactly one video stream (H.264/AVC or VP9/AV1) and one audio stream (AAC).
* **Container & Dimensions:** Validate container format (MP4), exact resolution (e.g., 1920x1080 landscape or 1080x1920 vertical for Shorts), aspect ratio, and frame rate (e.g., 24, 30, or 60 fps).
* **Duration & A/V Sync:** Ensure video and audio stream durations match within a tolerance of $\le 0.20$ seconds.
* **Defect Checks:** Run automated scans for black frames, frozen frames, clipping, and unexpected silence.
* **Cryptographic Binding:** Generate a unique SHA256 checksum for the exact final binary file to hash-bind reviews and Publisher approvals. Any metadata, thumbnail, or rerender modification immediately invalidates the hash and requires re-audit.

#### C. Regression Test Suite Design
To ensure ongoing compliance, the following automated regression tests are specified for execution in the CI/CD pipeline:
1. *Clipped / Overshoot Audio Test:* Injects hot audio peaks above $-1.5 \text{ dBTP}$ to verify limiter engagement and true-peak compliance.
2. *Silence / Dropout Test:* Scans audio streams for unintended dropouts or dead-air anomalies.
3. *Missing Stream Test:* Verifies rejection of files lacking either video or audio streams.
4. *Corrupt / Wrong Dimension Test:* Validates rejection of non-standard resolutions, corrupted headers, or aspect ratio mismatches.
5. *Duration Mismatch Test:* Verifies rejection of files where A/V start/duration delta exceeds $0.20\text{s}$.
6. *Clean Sample Verification:* Confirms successful processing and SHA256 generation for a verified reference CC0/public-domain track.

---

### 3. NON-CHART INDEPENDENT LYRIC VIDEO PRODUCTION (PARALLEL TRACK)

In strict compliance with the parallel production rule for lyric videos:
* **Track Selection:** Sourcing a verified CC0 / public-domain original instrumental track with cleared public-domain or original creative assets (UNAVAILABLE in local workspace cache; queued for local synthesis/acquisition via authorized free tools).
* **Labeling:** Explicitly designated as `NON-CHART` (exempt from chart quotas).
* **Production Pipeline:** Pending local FFmpeg render execution via GitHub Actions workflow, subject to subsequent `KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md` checks and mandatory human review by Story Editor and Child Safety Reviewer.

---

### 4. STATUS, EVIDENCE & NEXT ACTIONS

* **Task Status:** `IN_PROGRESS` (Engineering specifications completed; automated validation pipeline and regression harness defined; awaiting local execution run and peer review sign-offs).
* **Evidence Collected:** 
  * Architectural design for shared 48 kHz audio mixer, ducking, and $-16\text{ LUFS}$ / $-1.5\text{ dBTP}$ limiting.
  * `ffprobe` validation rules and A/V sync threshold ($\le 0.20\text{s}$) specification.
  * SHA256 hash-binding protocol for review and Publisher gatekeeping.
* **Remaining Blockers / Gaps:** 
  * Execution of the physical test render and execution of the test suite in the local GitHub Actions runner environment.
  * Formal human playback/listening sign-off logs from the Story Editor and Child Safety Reviewer.
* **Assigned Owner:** `lyric_video_producer` / `production_quality` department.
* **Exact Next Action:** Execute the reference sample render through the local FFmpeg pipeline, apply the automated QC validation script, generate the SHA256 checksum, and dispatch a formal peer handoff to the Story Editor and Child Safety Reviewer for mandatory human playback verification.
