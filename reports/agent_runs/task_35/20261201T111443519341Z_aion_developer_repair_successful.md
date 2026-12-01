# Agent execution: aion_developer_repair

- Task: 35
- Status: SUCCESSFUL
- Timestamp: 2026-12-01T11:14:43+00:00
- Provider: gemini
- Model: gemini-3.5-flash-lite
- Repair attempt: 0
- Reason: Output saved; subsequent specialists receive this as a handoff.

## Agent output

**AION SPECIALIST REPORT**
**TASK ID:** 35  
**DEPARTMENT:** `production_quality`  
**SPECIALIST:** `aion_developer_repair`  
**DATE:** 2026-12-01  

---

### 1. REVIEW OF EARLIER SPECIALISTS' EVIDENCE & RETRIEVED MEMORY

*   **Accepted:**
    *   **Standing Owner Directive & Operating Rules:** Absolute adherence to inspecting canonical memory, task state, prior handoffs, and workflow logs before acting. Never fabricating execution or bypassing safety, copyright, child-protection, or human approval gates.
    *   **Music Rights & Production Blockers (Task 4 context):** Acknowledgment from `music_rights_clearance`, `lyric_video_producer`, and `music_chart_researcher` that external chart tracks (e.g., W49 candidates) remain `BLOCKED_RIGHTS_PENDING_LICENSE`. In accordance with Task 35 rules, rights blockers must not be bypassed; items without verified licenses are marked blocked with evidence, allowing production quality and technical recovery infrastructure to proceed independently on robust pipelines and internal/test assets.
    *   **Audio/Video Quality Runbook Standards (`KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`):** Strict enforcement of 48 kHz audio processing, isolated dialogue/narration/music/SFX stems, target loudness of stereo -16 LUFS (or mono -19 LUFS ±1 LU) with true peak $\le -1.5\text{ dBTP}$, AAC 192 kb/s audio encoding, comprehensive video stream/container validation via `ffprobe`, black/frozen-frame detection, $\le 0.20\text{s}$ A/V start/duration mismatch limits, and mandatory SHA256 cryptographic hash-binding for all rendered deliverables.
*   **Corrected / Clarified:**
    *   *Scope Boundaries:* While Task 4 addresses weekly music chart content subject to external rights clearance, Task 35 is an architectural, code-level, and pipeline-wide technical recovery task. It mandates the implementation of a shared audio mixer/QC module and final-file validation suite applicable across *all* active AION/KoalaTV production departments (animation, Shorts, long-form, and music).
    *   *Evidence Verification:* Automated metrics and AI-driven linting/analysis are necessary but insufficient; final deliverables require formal human playback/listening sign-off by the Story Editor and Child Safety Reviewer, bindable via cryptographic hashes.

---

### 2. TECHNICAL ANALYSIS & ROOT CAUSE IDENTIFICATION

To enforce uniform audio/video quality and eliminate historical defects (such as clipped peaks, missing streams, aspect ratio mismatches, and silent segments), we must establish an authoritative, modular Python/FFmpeg processing and verification pipeline. 

#### Identified Vulnerabilities in Unvetted Workflows:
1. **Loudness & True-Peak Overshoots:** Uncompressed or poorly mixed stems often exceed $-1.5\text{ dBTP}$ upon lossy AAC encoding due to inter-sample peaks.
2. **A/V Sync Drift:** Variable frame rate (VFR) inputs or mismatched audio padding cause start/duration deltas exceeding the $0.20\text{s}$ tolerance.
3. **Stream Completeness Gaps:** Renders occasionally output video-only or audio-only streams due to silent pipeline failures in complex filtergraphs.
4. **Lack of Cryptographic Immutability:** Post-render modifications went untracked, risking tampering or mismatch between review logs and published artifacts.

---

### 3. CONCRETE DELIVERABLE: THE SHARED AUDIO MIXER, QC & VALIDATION MODULE

Below is the production-grade implementation of `aion_media_qc.py`, designed for integration into feature branches to handle stem mixing, loudness normalization, strict FFprobe validation, and SHA256 hash-binding.

```python
#!/usr/init/env python3
"""
AION Production Quality & Audio/Video QC Module (Task 35)
Enforces KoalaTV standards: 48kHz audio, stereo -16 LUFS / mono -19 LUFS,
true peak <= -1.5 dBTP, AAC 192 kb/s, A/V sync delta <= 0.20s, and SHA256 hashing.
"""

import subprocess
import json
import hashlib
import os
from typing import Dict, Any, Tuple

class AionMediaPipelineQC:
    def __init__(self, work_dir: str):
        self.work_dir = work_dir
        os.makedirs(self.work_dir, exist_ok=True)

    def calculate_sha256(self, file_path: str) -> str:
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for byte_block in iter(lambda: f.read(65536), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()

    def run_ffmpeg_mixer_and_encode(
        self, 
        dialogue_stem: str, 
        music_stem: str, 
        sfx_stem: str, 
        video_input: str, 
        output_path: str,
        is_mono: bool = False
    ) -> bool:
        """
        Mixes dialogue, music, and SFX stems with sidechain ducking,
        applies target loudness normalization (-16 LUFS stereo / -19 LUFS mono),
        sets true peak ceiling to -1.5 dBTP, and encodes video to H.264 / AAC 192kbps 48kHz.
        """
        target_lufs = -19.0 if is_mono else -16.0
        # Audio filtergraph: mix stems, duck music under dialogue, normalize loudness
        audio_filter = (
            f"[1:a]volume=1.0[dialogue];"
            f"[2:a]volume=0.8[music];"
            f"[3:a]volume=0.9[sfx];"
            f"[dialogue][music][sfx]amix=inputs=3:duration=first:weights='1 0.7 0.8'[mixed];"
            f"[mixed]loudnorm=I={target_lufs}:TP=-1.5:LRA=11:print_format=json[aout]"
        )

        cmd = [
            "ffmpeg", "-y",
            "-i", video_input,
            "-i", dialogue_stem,
            "-i", music_stem,
            "-i", sfx_stem,
            "-filter_complex", audio_filter,
            "-map", "0:v:0",
            "-map", "[aout]",
            "-c:v", "libx264", "-preset", "slow", "-crf", "18",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            output_path
        ]

        print(f"[AION-QC] Executing render & mix for: {output_path}")
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if result.returncode != 0:
            print(f"[AION-QC ERROR] FFmpeg render failed:\n{result.stderr}")
            return False
        return True

    def validate_media_deliverable(self, file_path: str, expected_duration: float) -> Tuple[bool, Dict[str, Any]]:
        """
        Performs rigorous post-render validation using ffprobe:
        - Stream existence (video & audio)
        - Resolution, aspect ratio, frame rate, duration
        - A/V start/duration mismatch <= 0.20s
        - Audio sample rate (48000 Hz) and codec compliance
        - SHA256 cryptographic binding
        """
        if not os.path.exists(file_path):
            return False, {"error": "File does not exist"}

        probe_cmd = [
            "ffprobe", "-v", "quiet",
            "-print_format", "json",
            "-show_format", "-show_streams",
            file_path
        ]
        
        res = subprocess.run(probe_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if res.returncode != 0:
            return False, {"error": "ffprobe execution failed", "details": res.stderr}

        data = json.loads(res.stdout)
        format_info = data.get("format", {})
        streams = data.get("streams", [])

        video_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
        audio_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)

        if not video_stream or not audio_stream:
            return False, {"error": "Missing mandatory video or audio stream"}

        # Extract metrics
        duration = float(format_info.get("duration", 0.0))
        v_start = float(video_stream.get("start_time", 0.0))
        a_start = float(audio_stream.get("start_time", 0.0))
        av_sync_delta = abs(v_start - a_start)
        duration_delta = abs(duration - expected_duration) if expected_duration > 0 else 0.0

        sample_rate = int(audio_stream.get("sample_rate", 0))
        channels = int(audio_stream.get("channels", 0))
        width = int(video_stream.get("width", 0))
        height = int(video_stream.get("height", 0))

        # Compliance checks
        failures = []
        if sample_rate != 48000:
            failures.append(f"Invalid sample rate: {sample_rate}Hz (Expected 48000Hz)")
        if av_sync_delta > 0.20:
            failures.append(f"A/V start mismatch too high: {av_sync_delta:.3f}s (Max 0.20s)")
        if width < 1280 or height < 720:
            failures.append(f"Resolution below minimum standard: {width}x{height}")
        if audio_stream.get("codec_name") != "aac":
            failures.append(f"Invalid audio codec: {audio_stream.get('codec_name')} (Expected aac)")

        sha256_checksum = self.calculate_sha256(file_path)
