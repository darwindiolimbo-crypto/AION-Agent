"""Fail-closed audio/video integrity checks for KoalaTV renders."""
from __future__ import annotations
import json
import re
import subprocess
from pathlib import Path


class AVSyncError(RuntimeError):
    pass


def _run(args):
    result = subprocess.run(args, check=True, capture_output=True, text=True)
    return result.stdout, result.stderr


def inspect_av(path, tolerance=0.20):
    path = Path(path)
    if not path.is_file() or path.stat().st_size <= 0:
        raise AVSyncError(f"Missing or empty media file: {path}")
    stdout, _ = _run([
        "ffprobe", "-v", "error", "-show_entries",
        "stream=codec_type,start_time,duration,codec_name:format=duration",
        "-of", "json", str(path),
    ])
    data = json.loads(stdout)
    streams = data.get("streams", [])
    video = next((x for x in streams if x.get("codec_type") == "video"), None)
    audio = next((x for x in streams if x.get("codec_type") == "audio"), None)
    if not video or not audio:
        raise AVSyncError(f"{path.name}: both video and audio streams are required")
    def number(obj, key, fallback=None):
        try:
            return float(obj[key])
        except (KeyError, TypeError, ValueError):
            return fallback
    vstart = number(video, "start_time", 0.0)
    astart = number(audio, "start_time", 0.0)
    vdur = number(video, "duration")
    adur = number(audio, "duration")
    if vdur is None or adur is None:
        raise AVSyncError(f"{path.name}: ffprobe could not determine stream durations")
    offset = abs(vstart - astart)
    duration_delta = abs(vdur - adur)
    if offset > tolerance:
        raise AVSyncError(f"{path.name}: audio/video start offset {offset:.3f}s exceeds {tolerance:.2f}s")
    if duration_delta > tolerance:
        raise AVSyncError(f"{path.name}: audio/video duration mismatch {duration_delta:.3f}s exceeds {tolerance:.2f}s")
    if min(vdur, adur) < 1.0:
        raise AVSyncError(f"{path.name}: media duration is unexpectedly short")
    _, stderr = _run([
        "ffmpeg", "-hide_banner", "-i", str(path), "-map", "0:a:0",
        "-af", "volumedetect", "-f", "null", "-",
    ])
    match = re.search(r"mean_volume:\s*(-?inf|-?[0-9.]+) dB", stderr)
    peak = re.search(r"max_volume:\s*(-?inf|-?[0-9.]+) dB", stderr)
    if not match or not peak:
        raise AVSyncError(f"{path.name}: audio loudness could not be measured")
    mean = float("-inf") if match.group(1) == "-inf" else float(match.group(1))
    maximum = float("-inf") if peak.group(1) == "-inf" else float(peak.group(1))
    if mean < -50.0 or maximum < -35.0:
        raise AVSyncError(f"{path.name}: audio appears silent or too quiet (mean {mean:.1f} dB, peak {maximum:.1f} dB)")
    return {
        "file": path.name,
        "video_codec": video.get("codec_name"),
        "audio_codec": audio.get("codec_name"),
        "video_start_seconds": round(vstart, 3),
        "audio_start_seconds": round(astart, 3),
        "video_duration_seconds": round(vdur, 3),
        "audio_duration_seconds": round(adur, 3),
        "start_offset_seconds": round(offset, 3),
        "duration_delta_seconds": round(duration_delta, 3),
        "audio_mean_volume_db": round(mean, 2),
        "audio_peak_volume_db": round(maximum, 2),
        "status": "passed",
    }


def verify_episode_av(clips, final_video, report_path=None, tolerance=0.20):
    """Check every scene clip and final render; any problem blocks release."""
    checks = [inspect_av(path, tolerance=tolerance) for path in clips]
    final = inspect_av(final_video, tolerance=tolerance)
    report = {
        "status": "passed",
        "tolerance_seconds": tolerance,
        "scene_checks": checks,
        "final_video_check": final,
    }
    if report_path:
        Path(report_path).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report
