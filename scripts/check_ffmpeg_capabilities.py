#!/usr/bin/env python3
"""Inspect FFmpeg/FFprobe runtime capabilities required by KoalaTV rendering.

This is a non-rendering capability inventory: it does not create test media,
invoke a smoke render, or modify production assets.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "production" / "music_lyric_videos" / "LATEST_FFMPEG_CAPABILITIES.json"
LATEST_STABLE_REFERENCE = "9.1"
REQUIRED_ENCODERS = {"libx264", "aac"}
REQUIRED_FILTERS = {"drawtext", "fps", "scale", "crop", "loudnorm", "astats", "silencedetect"}
REQUIRED_DEMUXERS = {"gif", "mov", "mp3", "wav", "flac"}
REQUIRED_MUXERS = {"mp4"}
FONT_CANDIDATES = (
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
)


def run(args: list[str]) -> str:
    result = subprocess.run(args, check=True, capture_output=True, text=True)
    return result.stdout + result.stderr


def version_of(binary: str) -> str:
    output = run([binary, "-version"])
    match = re.search(r"\bversion\s+(?:n)?([0-9]+(?:\.[0-9]+){1,3})", output)
    if not match:
        raise RuntimeError(f"Cannot parse {binary} version banner.")
    return match.group(1)


def parse_listed_names(output: str, flag_pattern: str) -> set[str]:
    """Parse FFmpeg's flag/name listings without depending on terminal columns."""
    names: set[str] = set()
    for line in output.splitlines():
        columns = line.split()
        if (
            len(columns) < 2
            or not re.fullmatch(flag_pattern, columns[0])
            or columns[1] == "="
        ):
            continue
        # FFmpeg demuxer/muxer listings expose comma-separated aliases
        # (for example mov,mp4,m4a,...); normalize them individually.
        names.update(part for part in columns[1].split(",") if part)
    return names


def listed_names(binary: str, option: str, flag_pattern: str) -> set[str]:
    return parse_listed_names(run([binary, "-hide_banner", option]), flag_pattern)


def inspect_filter(binary: str, name: str) -> dict:
    """Verify one registered libavfilter filter via FFmpeg's own help registry."""
    completed = subprocess.run(
        [binary, "-hide_banner", "-h", f"filter={name}"],
        check=False,
        capture_output=True,
        text=True,
    )
    output = (completed.stdout or "") + (completed.stderr or "")
    registered = bool(
        re.search(rf"(?im)^\s*Filter\s+{re.escape(name)}(?:\s|$)", output)
        or re.search(rf"(?im)^\s*{re.escape(name)}\s+AVOptions\s*:", output)
    )
    explicitly_unknown = bool(
        re.search(r"(?i)unknown filter|filter not found|no such filter", output)
    )
    available = registered and not explicitly_unknown
    return {
        "available": available,
        "returncode": completed.returncode,
        "evidence": output[-1600:],
    }


def main() -> int:
    errors: list[str] = []
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    if not ffmpeg:
        errors.append("ffmpeg executable not found on PATH")
    if not ffprobe:
        errors.append("ffprobe executable not found on PATH")

    result = {
        "checked_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "status": "BLOCKED",
        "latest_stable_reference": LATEST_STABLE_REFERENCE,
        "ffmpeg_path": ffmpeg,
        "ffprobe_path": ffprobe,
        "required": {
            "encoders": sorted(REQUIRED_ENCODERS),
            "filters": sorted(REQUIRED_FILTERS),
            "demuxers": sorted(REQUIRED_DEMUXERS),
            "muxers": sorted(REQUIRED_MUXERS),
        },
        "missing": {},
        "fonts": {},
        "errors": errors,
    }
    if ffmpeg and ffprobe:
        try:
            ffmpeg_version = version_of(ffmpeg)
            ffprobe_version = version_of(ffprobe)
            result["ffmpeg_version"] = ffmpeg_version
            result["ffprobe_version"] = ffprobe_version
            if ffmpeg_version.split(".")[0] != ffprobe_version.split(".")[0]:
                errors.append("ffmpeg and ffprobe major versions do not match")
            encoders = listed_names(ffmpeg, "-encoders", r"[A-Z.]{6}")
            filter_listing = run([ffmpeg, "-hide_banner", "-filters"])
            # Keep the original FFmpeg listing in the report for future diagnosis.
            # The three-character feature columns vary across CLI builds, so the
            # filter registry itself is authoritative via per-filter help queries.
            filter_listing_parsed = parse_listed_names(filter_listing, r"[A-Za-z.]{3,4}")
            filter_checks = {
                name: inspect_filter(ffmpeg, name)
                for name in sorted(REQUIRED_FILTERS)
            }
            filters = {
                name for name, check in filter_checks.items()
                if check["available"]
            }
            demuxers = listed_names(ffmpeg, "-demuxers", r"D")
            muxers = listed_names(ffmpeg, "-muxers", r"E")
            missing = {
                "encoders": sorted(REQUIRED_ENCODERS - encoders),
                "filters": sorted(REQUIRED_FILTERS - filters),
                "demuxers": sorted(REQUIRED_DEMUXERS - demuxers),
                "muxers": sorted(REQUIRED_MUXERS - muxers),
            }
            result["ffmpeg_filter_listing"] = filter_listing
            result["filter_listing_parsed_names"] = sorted(filter_listing_parsed)
            result["filter_help_checks"] = filter_checks
            result["available"] = {
                "encoders": sorted(encoders),
                "filters": sorted(filters),
                "demuxers": sorted(demuxers),
                "muxers": sorted(muxers),
            }
            result["missing"] = missing
            for group, names in missing.items():
                if names:
                    errors.append(f"Missing required {group}: {', '.join(names)}")
            result["fonts"] = {str(path): path.is_file() for path in FONT_CANDIDATES}
            if not any(path.is_file() for path in FONT_CANDIDATES):
                errors.append("No supported DejaVu Sans font found for lyric overlays")
            result["build_configuration"] = run([ffmpeg, "-buildconf"])
            result["hardware_accelerators"] = run([ffmpeg, "-hide_banner", "-hwaccels"]).splitlines()
            result["version_status"] = (
                "AT_OR_ABOVE_LATEST_STABLE_REFERENCE"
                if tuple(map(int, ffmpeg_version.split("."))) >= tuple(map(int, LATEST_STABLE_REFERENCE.split(".")))
                else "OLDER_THAN_LATEST_STABLE_REFERENCE"
            )
        except (OSError, subprocess.CalledProcessError, RuntimeError) as exc:
            errors.append(f"Capability inspection failed: {type(exc).__name__}: {exc}")

    result["errors"] = errors
    result["status"] = "READY" if not errors else "BLOCKED"
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0 if not errors else 2


if __name__ == "__main__":
    raise SystemExit(main())
