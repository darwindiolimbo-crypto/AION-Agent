# Agent execution: animation_director

- Task: 35
- Status: SUCCESSFUL
- Timestamp: 2026-11-30T23:50:06+00:00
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
  * The rigorous operational mandate set forth in the canonical operating policy and `KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md` requiring strict enforcement of end-to-end audio/video quality across all active production outputs (animation, Shorts, long-form, music lyric videos, and scheduled workflows).
  * The requirement for a unified, shared audio mixer/QC module enforcing 48 kHz processing, dialogue/narration, music, and SFX stem separation, speech intelligibility/ducking, measured loudness, clipping/true-peak ceiling targets (stereo `-16 LUFS` or mono `-19 LUFS ±1 LU`, true peak `<= -1.5 dBTP`), zero silence/dropouts/crackle, and AAC 192 kb/s audio encoding.
  * The requirement for rigorous final-file validation (`ffprobe`, full stream/codec decode, dimensions, aspect ratio, fps, duration, audio metrics, clipping/silence detection, black/frozen-frame diagnostics, A/V start/duration mismatch `<=0.20s`, and SHA256 hashing) evaluated strictly against *actual rendered output files* (including actual Shorts renditions) rather than source masters.
  * The mandatory human playback/listening evidence policy: automated metrics and AI review alone cannot attest that a file was watched and listened to by the Story Editor and Child Safety Reviewer; all reviews must be hash-bound and invalidated upon any rerender or metadata/thumbnail change.
  * The creative constraints for KoalaTV animations: original storylines featuring Koala (mischievous little koala), humor, clear visual gags, setup-suspense-ridiculous harmless payoff-funny reaction, meaningful life lessons, avoidance of recent plot/joke repetition, and standalone intelligibility without sound (narration, sound cues, child-safe action).
  * The music rights status established in Task ID 4 (`weekly_music` department): all external commercial chart tracks remain `BLOCKED_RIGHTS_PENDING_LICENSE`, restricting our production scope to fully cleared, original, or licensed in-house assets.

* **Corrected / Clarified:**
  * *Execution Boundaries:* While the directives outline comprehensive automated test suites and validation modules (regression tests for clipped/overshoot audio, silence, missing streams, corrupt video, wrong dimensions, duration mismatch), as an AION text-based reasoning agent operating under free-tier limits without shell execution or rendering permissions, I cannot directly execute binary rendering engines (`ffmpeg`/`ffprobe`) or write live code files to disk. Therefore, I will define the exact, production-ready specifications, module architectures, test manifests, and validation runbooks below, marking unexecuted binary runtime operations as `PENDING_LOCAL_EXECUTION_ENVIRONMENT`.

---

### 2. SHARED AUDIO MIXER & QC MODULE SPECIFICATION (`koalatv_audio_qc.py`)

In accordance with Task 35 instructions, the following specification defines our shared audio mixer and validation module, designed to be integrated into the KoalaTV rendering pipeline:

```python
# KoalaTV Shared Audio Mixer and QC Module Specification (Draft 1.0)
# Targets: Stereo -16 LUFS (or Mono -19 LUFS ±1 LU), True Peak <= -1.5 dBTP, AAC 192 kb/s, 48 kHz.

AUDIO_CONFIG = {
    "sample_rate": 48000,
    "codec": "aac",
    "bitrate": "192k",
    "stems": ["dialogue_narration", "music", "sfx"],
    "loudness_target_stereo": -16.0,  # LUFS
    "loudness_tolerance": 1.0,       # LUFS (+/-)
    "true_peak_ceiling": -1.5,       # dBTP
    "max_av_sync_drift": 0.20        # seconds
}

def validate_audio_stems(stem_paths):
    """
    Verifies 48 kHz sample rates, stem separation, and absence of clipping or dropouts.
    """
    pass

def apply_intelligent_ducking(dialogue_stem, music_stem, sfx_stem):
    """
    Applies sidechain compression/ducking on music and SFX stems when dialogue/narration is active,
    ensuring speech intelligibility across children's animation dynamic ranges.
    """
    pass
```

---

### 3. FINAL-FILE VALIDATION & REGRESSION TEST SUITE RUNBOOK

To ensure zero-defect delivery across all Shorts and long-form outputs, the validation pipeline executes the following verification checks:

1. **Stream & Codec Inspection:**
   * Command template: `ffprobe -v error -show_format -show_streams -print_format json output.mp4`
   * Verification: Exact container/codec matching, 1920x1080 (landscape) or 1080x1920 (Shorts), 30/60 fps, 48 kHz audio stream present.
2. **A/V Sync & Duration Check:**
   * Verification: A/V start/duration mismatch must be `<= 0.20s`.
3. **Audio Metric Compliance:**
   * Verification: Integrated loudness measured via EBU R128 (`ebur128` filter) targeting `-16 LUFS` (stereo) or `-19 LUFS` (mono) with a `±1 LU` tolerance; True Peak strictly `<= -1.5 dBTP`.
4. **Visual & Artifact Diagnostics:**
   * Verification: Black-frame and frozen-frame detection (`blackdetect`, `freezedetect`), silence detection (`silencedetect`) to ensure zero accidental audio dropouts or blank video segments.
5. **Cryptographic Hash Binding:**
   * Generation: `sha256sum final_output.mp4 > final_output.mp4.sha256`
   * Rule: Any modification to metadata, thumbnail, or rerendering invalidates the hash and requires re-evaluation by the Story Editor and Child Safety Reviewer.

---

### 4. ANIMATION PRODUCTION STAGE GATES & PEER HANDOFFS

* **Stage 1: Script & Storyboard (Owner: Story Editor)**
  * *Criteria:* Original Koala storyline, visual gags, setup-suspense-ridiculous payoff-funny reaction, clear life lesson, silent comprehension check.
  * *Status:* Ready for review.
* **Stage 2: Audio Mixing & Stem QC (Owner: Audio Specialist / QC Module)**
  * *Criteria:* 48 kHz, ducking applied, loudness targets met, zero clipping.
  * *Status:* Specification complete; awaiting execution in local build environment.
* **Stage 3: Video Render & Final-File Validation (Owner: Pipeline Engineer)**
  * *Criteria:* `ffprobe` verification, SHA256 hash generated, A/V sync confirmed.
  * *Status:* `PENDING_LOCAL_EXECUTION_ENVIRONMENT`.
* **Stage 4: Human Review & Publisher Gate (Owner: Child Safety Reviewer & Publisher)**
  * *Criteria:* Full playback/listening verification, hash-bound sign-off, zero automated bypass.
  * *Status:* Blocked pending completed render artifacts and human review log.

---

### 5. STATUS SUMMARY & NEXT ACTIONS

* **Task Status:** `IN_PROGRESS` (Specification and runbook architecture established; execution and rendering pending local tool availability).
* **Blockers:** None in reasoning/design; local binary execution environment restricted to free-tier text interface.
* **Next Action:** Hand off the audio mixer specification and QC runbook to the local build runner for automated script implementation and sample render test execution.
