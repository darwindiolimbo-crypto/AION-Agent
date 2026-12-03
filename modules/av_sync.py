"""Fail-closed audio/video integrity checks for KoalaTV renders."""
from __future__ import annotations
import json
import re
import subprocess
from pathlib import Path


class AVSyncError(RuntimeError):
    pass


def _run(args):
    try:
        result = subprocess.run(args, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or exc.stdout or "").strip()
        command = Path(args[0]).name if args else "media tool"
        excerpt = detail[-800:] if detail else "no diagnostic output"
        raise AVSyncError(
            f"{command} inspection failed (exit {exc.returncode}): {excerpt}"
        ) from exc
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


def inspect_audio_quality(path):
    """Measure decoded audio for clipping, unsafe peaks, silence and DC offset.

    These objective checks cannot detect every perceptual artifact; the release
    validator also requires a hash-bound human listening approval.
    """
    path = Path(path)
    if not path.is_file() or path.stat().st_size <= 0:
        raise AVSyncError(f"Missing or empty audio file: {path}")
    _, stats = _run([
        "ffmpeg", "-hide_banner", "-nostats", "-i", str(path),
        "-map", "0:a:0", "-af", "astats=metadata=0:reset=0",
        "-f", "null", "-",
    ])
    def metric(pattern, label):
        match = re.search(pattern, stats, re.IGNORECASE)
        if not match:
            raise AVSyncError(f"{path.name}: could not measure {label}")
        return float(match.group(1))
    peak = metric(r"Peak level dB:\s*(-?[0-9.]+)", "sample peak")
    rms = metric(r"RMS level dB:\s*(-?[0-9.]+)", "RMS level")
    dc = abs(metric(r"DC offset:\s*(-?[0-9.]+)", "DC offset"))
    clipped_match = re.search(r"Number of clipped samples:\s*(\d+)", stats, re.IGNORECASE)
    if not clipped_match:
        raise AVSyncError(f"{path.name}: could not measure clipped sample count")
    clipped = int(clipped_match.group(1))
    if clipped:
        raise AVSyncError(f"{path.name}: {clipped} clipped samples detected")
    if peak > -1.0:
        raise AVSyncError(f"{path.name}: peak {peak:.2f} dBFS is too close to digital full scale")
    if rms < -28.0:
        raise AVSyncError(f"{path.name}: RMS {rms:.2f} dBFS is too quiet")
    if rms > -7.0:
        raise AVSyncError(f"{path.name}: RMS {rms:.2f} dBFS is excessively hot")
    if dc > 0.01:
        raise AVSyncError(f"{path.name}: DC offset {dc:.4f} exceeds 0.01")
    _, silence_log = _run([
        "ffmpeg", "-hide_banner", "-nostats", "-i", str(path),
        "-map", "0:a:0", "-af", "silencedetect=noise=-50dB:d=2.5",
        "-f", "null", "-",
    ])
    long_silences = re.findall(r"silence_duration:\s*([0-9.]+)", silence_log)
    if any(float(value) >= 2.5 for value in long_silences):
        raise AVSyncError(f"{path.name}: unexpected silence of at least 2.5 seconds detected")
    return {
        "sample_peak_dbfs": round(peak, 3),
        "rms_dbfs": round(rms, 3),
        "dc_offset": round(dc, 6),
        "clipped_samples": clipped,
        "long_silence_events": len(long_silences),
        "status": "passed",
    }
