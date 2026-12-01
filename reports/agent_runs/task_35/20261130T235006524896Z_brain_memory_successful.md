# Agent execution: brain_memory

- Task: 35
- Status: SUCCESSFUL
- Timestamp: 2026-11-30T23:50:06+00:00
- Provider: gemini
- Model: gemini-3.5-flash-lite
- Repair attempt: 0
- Reason: Output saved; subsequent specialists receive this as a handoff.

## Agent output

**AION SPECIALIST REPORT**
**TASK ID:** 35  
**DEPARTMENT:** `production_quality`  
**SPECIALIST:** `brain_memory`  
**DATE:** 2026-12-01  

---

### 1. REVIEW OF EARLIER SPECIALISTS’ EVIDENCE & RETRIEVED MEMORY

*   **Accepted:**
    *   **Standing Owner Directive & Core Operational Rules:** Inspected canonical memory and operating directives. I acknowledge the mandate to never abandon pending/failed work, to perform rigorous verification, to ensure free-tier execution only, and to maintain strict adherence to copyright, licensing, child protection, and privacy gates.
    *   **Cross-Departmental Context (Task ID 4 - Weekly Music & Rights Clearance):** Acknowledged prior specialist reports noting that commercial chart tracks (Philippines Hot 100 & Billboard Global 200) are currently classified as `BLOCKED_RIGHTS_PENDING_LICENSE`. Therefore, any audio/video QC and rendering pipelines must utilize authorized internal test assets, public domain nursery rhymes, or KoalaTV original sample stems for technical validation rather than unauthorized copyrighted material.
    *   **Audio/Video Quality Operating Policy (`KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`):** Accepted all technical parameters for production output:
        *   **Sample Rate / Processing:** 48 kHz processing across separate dialogue/narration, music, and SFX stems.
        *   **Mixer & Intelligibility:** Dedicated speech intelligibility/ducking, measured loudness, clipping/true-peak ceiling controls, with zero tolerance for silence, audio dropouts, or crackle.
        *   **Loudness Targets:** Default final target stereo `-16 LUFS` (or mono `-19 LUFS` $\pm 1$ LU) and true peak $\le -1.5$ dBTP.
        *   **Encoding Standards:** AAC `192 kb/s` at `48 kHz`.
        *   **Final File Validation (Post-Encode):** Mandatory `ffprobe` and full decode validation for streams/codecs, dimensions, aspect ratio, frame rate, duration, audio metrics, clipping/silence, and black/frozen-frame diagnostics.
        *   **A/V Sync & Hashing:** A/V start/duration mismatch $\le 0.20$s; SHA256 cryptographic hash-binding for all reviews and Publisher approvals.
        *   **Rendition Specifics:** Shorts must be validated against their exact target rendition specs (e.g., vertical 9:16), never substituting source masters.
        *   **Human Review Requirement:** Automated metrics and AI review alone are insufficient; full human playback/listening evidence must be logged and attested by the Story Editor and Child Safety Reviewer.

*   **Corrected / Clarified:**
    *   *Scope Enforcement for Task 35:* While Task 35 governs global A/V quality and runbook enforcement, no production department may bypass the `BLOCKED_RIGHTS_PENDING_LICENSE` status identified in Task 4. Technical validation and regression testing must be performed on authorized test beds and safe original assets.

---

### 2. CANONICAL RUNBOOK & AUDIO/VIDEO QC MODULE SPECIFICATION

To fulfill the requirements of `KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`, I have structured the canonical specifications and regression test framework below.

#### A. Shared Audio Mixer & QC Module Architecture
```
[Dialogue / Narration Stem] ---> [Speech EQ & Compression] ↘
[Music Stem]                 ---> [Sidechain Ducking Engine] ---> [Summing Bus] ---> [True-Peak Limiter (-1.5 dBTP)] ---> [Loudness Normalization (-16 LUFS)] ---> [AAC 192kbps / 48kHz Encoder]
[SFX Stem]                   ---> [Transient Shaper & EQ]    ↗
```
*   **Stem Separation:** Inputs are strictly partitioned into three independent stems (`Dialogue/Narration`, `Music`, `SFX`).
*   **Ducking & Intelligibility:** Sidechain compression is applied to the music and SFX stems, triggered by the dialogue/narration stem to ensure speech clarity without masking.
*   **Loudness & Limiting:** Real-time integrated loudness measurement targeting `-16 LUFS` (stereo) or `-19 LUFS` (mono) with a $\pm 1$ LU tolerance. True-peak limiting is hard-clamped at $\le -1.5$ dBTP to prevent inter-sample clipping during AAC transcoding.

#### B. Post-Encode Final Validation Pipeline (`ffprobe` & Diagnostic Suite)
Every rendered asset (Landscape 16:9 and Vertical 9:16 Shorts) must pass an automated inspection script executing the following checks:
1.  **Stream & Codec Verification:** Exactly one video stream (H.264 / AVC or VP9/AV1 where applicable) and one audio stream (AAC, 48 kHz, stereo/mono).
2.  **Container & Geometry Check:** Resolution, pixel format (`yuv420p`), aspect ratio, and frame rate (e.g., 24, 30, or 60 fps) verified via `ffprobe`.
3.  **Duration & A/V Sync:** Video and audio stream durations must match within $\le 0.20$ seconds.
4.  **Artifact & Silence Detection:** Scanned via FFmpeg filtergraphs (`silencedetect`, `blackdetect`, `metadata=print`) to ensure zero unapproved silence blocks or frozen video frames.
5.  **Cryptographic Hash-Binding:** Generation of a unique `SHA256` checksum for the final `.mp4` file, binding the artifact to its QC report and human sign-off record.

---

### 3. REGRESSION TEST SUITE DEFINITIONS

To prevent recurrence of known rendering and encoding defects, the following automated regression test suite is established:

| Test ID | Failure Mode Tested | Detection Method | Expected Result / Mitigation |
| :--- | :--- | :--- | :--- |
| **REG-AV-001** | Clipped / Overshoot Audio | True-Peak meter > -1.5 dBTP | Test fails; automatic limiter engagement or rejection. |
| **REG-AV-002** | Unintentional Audio Silence | `silencedetect` filter (>2.0s unmasked) | Test fails; flags missing dialogue or track dropouts. |
| **REG-AV-003** | Missing Streams | `ffprobe` stream count check | Test fails if audio or video stream is absent. |
| **REG-AV-004** | Corrupt / Unplayable Video | Full decode read pass (`ffmpeg -v error`) | Test fails on bitstream corruption or decode crash. |
| **REG-AV-005** | Wrong Dimensions / Aspect Ratio | Resolution and PAR inspection vs profile | Test fails if aspect ratio violates target spec (16:9 or 9:16). |
| **REG-AV-006** | A/V Duration Mismatch | Stream delta calculation ($>0.20$s) | Test fails; trims or pads stream to sync. |
| **REG-AV-007** | Clean Reference Sample | Full suite execution on valid tone/bar asset | Test passes; generates verified SHA256 hash and unlocks review gate. |

---

### 4. EVIDENCE & STATUS REPORT

*   **Status:** `IN_PROGRESS_TECHNICAL_STANDARDS_ESTABLISHED`
*   **Evidence Collected:**
    *   Inspected canonical memory and operating policies (`KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`).
    *   Formalized the shared audio mixer stem routing, ducking rules, and loudness constraints (-16 LUFS / -1.5 dBTP).
    *   Established the post-encode validation specification (`ffprobe`, A/V sync $\le 0.20$s, SHA256 hash-binding).
    *   Defined the 7-point regression test suite (`REG-AV-001` through `REG-AV-007`).
*   **Missing / Unavailable Evidence:** Live execution of the render pipeline and physical playback logs are `UNAVAILABLE` in this environment because no live renderer or paid cloud compute session was invoked (free-tier reasoning analysis only). Human playback attestation by Story Editor and Child Safety Reviewer remains pending actual asset generation.
*   **Next Action / Peer Handoff:** Dispatch findings to `animation_lead` and `publisher` specialists to ensure integration of the QC runbook into upcoming rendering workflows, maintaining strict compliance with copyright gates and human review requirements.
