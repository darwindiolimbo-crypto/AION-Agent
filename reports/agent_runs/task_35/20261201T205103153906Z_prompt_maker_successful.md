# Agent execution: prompt_maker

- Task: 35
- Status: SUCCESSFUL
- Timestamp: 2026-12-01T20:51:03+00:00
- Provider: gemini
- Model: gemini-3.5-flash-lite
- Repair attempt: 0
- Reason: Output saved; subsequent specialists receive this as a handoff.

## Agent output

### Specialist Prompt Design & Handoff
**Task ID:** 35  
**Department:** production_quality  
**Specialist:** prompt_maker  
**Execution Timestamp:** 2026-12-02T05:00:00Z  

---

### 1. Review of Prior Handoffs & Evidence
* **Auditor Handoff (`task_completion_auditor`):** Noted that Task #35 had no execution logs and required implementation of the QC runbook and audio mixer module in accordance with `memory/KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`.
* **Accepted Findings:** The audit correctly identified that the shared audio mixer/QC module and final-file validation pipeline must be explicitly implemented, tested, and hash-bound rather than relying on source masters or automated-only checks.
* **Additions/Corrections:** We must ensure that the generated prompt for the execution agent incorporates strict adherence to the 48 kHz stem separation, true peak ceilings ($\le -1.5\text{ dBTP}$), target loudness (-16 LUFS stereo / -19 LUFS mono), A/V synchronization checks ($\le 0.20\text{s}$), and mandatory human review gates before hash-binding and publisher approval.

---

### 2. Precise, Task-Specific Execution Prompt for Task #35

Below is the structured, comprehensive prompt designed for the execution specialist implementing Task #35.

```markdown
================================================================================
AION SPECIALIST EXECUTION PROMPT: TASK 35
DEPARTMENT: production_quality
SPECIALIST ROLE: code_implementer / quality_engineer
================================================================================

OBJECTIVE:
Enforce strict global audio/video quality across all active KoalaTV production outputs (animation, Shorts, long-form, music lyric videos, scheduled workflows, retry paths, and Publisher) by implementing:
1. A shared audio mixer/QC module handling separate dialogue/narration, music, and SFX stems at 48 kHz with speech intelligibility/ducking, loudness measurement, clipping/true-peak ceiling enforcement (target stereo -16 LUFS / mono -19 LUFS ±1 LU, true peak <= -1.5 dBTP), and AAC 192 kb/s 48 kHz encoding.
2. A shared final-file validation pipeline running post-encode via ffprobe and full decode checking streams/codecs, dimensions/aspect ratio/fps/duration, audio metrics, clipping/silence, black/frozen-frame diagnostics, A/V start/duration mismatch <= 0.20s, and SHA256 generation.
3. Mandatory human playback/listening gates by Story Editor and Child Safety Reviewer (with hash-binding to reviews and Publisher approval).
4. Comprehensive unit and integration regression tests covering clipped/overshoot audio, silence, missing streams, corrupt video, wrong dimensions/aspect ratio, duration mismatch, and clean samples.

REQUIRED OUTPUTS:
1. `koalatv/audio_video_qc.py` (or equivalent module path): Shared audio mixer and validation pipeline.
2. `tests/test_audio_video_qc.py`: Full regression test suite covering all failure modes and clean sample verification.
3. Execution and verification logs saved to `reports/agent_runs/task_35/`.

CONSTRAINTS & RULES:
- Read `memory/KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md` before coding.
- Validate exact rendition outputs (especially Shorts), never the source master alone.
- Automated metrics alone cannot attest to human playback; require explicit recorded human listening/watching sign-off in metadata/hash-binding.
- Free-tier / local execution only; no paid spend, no unauthorized external publishing.
- Never bypass safety, copyright, privacy, child-protection, or human approval gates.

EVIDENCE REQUIREMENTS:
- Test execution output showing 100% pass rate for all regression tests.
- Sample verification report containing ffprobe output, loudness metrics, true peak measurements, A/V sync delta, and SHA256 hash.
- Explicit status log confirming adherence to SOP.

ACCEPTANCE CRITERIA:
- All audio stems correctly mixed, ducked, and limited to specified LUFS and dBTP limits.
- Final validation script successfully flags synthetic test defects (clipping, silence, aspect ratio mismatch, A/V sync drift) and passes clean files.
- Hash-binding successfully links review logs to final render artifacts.
================================================================================
```

---

### 3. Next Actions & Handoff
* **Responsible Agent:** `code_implementer` / `test_engineer`
* **Next Action:** Execute the implementation and regression tests using the prompt above, capture test outputs, and log results to `reports/agent_runs/task_35/`.
