#!/usr/bin/env python3
"""Intake owner-supplied KoalaTV chart MP3s by exact song title and artist."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "production/music_lyric_videos"
MANIFEST = BASE / "weekly_manifest.json"
REPORT = BASE / "LATEST_MP3_SOURCE_DISCOVERY.json"
INTAKE = BASE / "assets/supplied_audio"
MIN_DURATION_SECONDS = 150.0
MAX_DURATION_SECONDS = 600.0


def normalize_label(value: str) -> str:
    """Case/spacing-insensitive exact text match; retain words and punctuation."""
    return re.sub(r"\\s+", " ", unicodedata.normalize("NFKC", str(value)).strip()).casefold()


def inspect_mp3(path: Path) -> dict:
    if not path.is_file() or path.stat().st_size == 0:
        raise ValueError("file is missing or empty")
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "format=duration:stream=codec_type,codec_name", "-of", "json", str(path)],
        capture_output=True, text=True, check=True, timeout=30,
    )
    data = json.loads(probe.stdout)
    audio = [item for item in data.get("streams", []) if item.get("codec_type") == "audio"]
    if len(audio) != 1 or audio[0].get("codec_name") != "mp3":
        raise ValueError("FFprobe did not verify exactly one MP3 audio stream")
    duration = float(data.get("format", {}).get("duration") or 0)
    if not MIN_DURATION_SECONDS <= duration <= MAX_DURATION_SECONDS:
        raise ValueError(f"duration {duration:.3f}s is outside full-track range")
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return {"bytes": path.stat().st_size, "duration_seconds": round(duration, 3),
            "sha256": digest.hexdigest()}


def index_supplied_files(intake: Path) -> dict:
    """Index only '<exact title> - <exact artist>.mp3'; never guess or fuzzy-match."""
    index = {}
    if not intake.is_dir():
        return index
    for path in intake.iterdir():
        if not path.is_file() or path.suffix.casefold() != ".mp3":
            continue
        parts = path.stem.split(" - ")
        if len(parts) != 2 or not all(part.strip() for part in parts):
            continue
        key = (normalize_label(parts[0]), normalize_label(parts[1]))
        index.setdefault(key, []).append(path.resolve())
    return index


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Verify owner-supplied MP3s matched by exact title and artist; no search/download."
    )
    parser.add_argument("--intake-dir", default=str(INTAKE))
    args = parser.parse_args()
    intake = Path(args.intake_dir).expanduser().resolve()
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    supplied = index_supplied_files(intake)
    report = {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "adapter": "owner_supplied_mp3_intake_by_exact_title_and_artist",
        "filename_pattern": "<exact song title> - <exact artist>.mp3",
        "match_rule": "exact title and artist after Unicode normalization, casefold and whitespace normalization; no rank matching or fuzzy matching",
        "intake_dir": str(intake),
        "entries": [], "verified": [], "missing": [], "errors": [],
        "network_search_performed": False, "download_performed": False,
    }
    for entry in manifest.get("entries", []):
        territory = entry.get("territory")
        if territory not in {"philippines", "global"}:
            continue
        title, artist = str(entry.get("title", "")).strip(), str(entry.get("artist", "")).strip()
        row = {"territory": territory, "rank": entry.get("rank"),
               "artist": artist, "title": title}
        if not title or not artist:
            row["status"] = "MISSING_TITLE_OR_ARTIST"
            report["errors"].append(row)
            report["entries"].append(row)
            continue
        matches = supplied.get((normalize_label(title), normalize_label(artist)), [])
        if not matches:
            row["status"] = "MISSING_OWNER_SUPPLIED_MP3"
            report["missing"].append(row)
        elif len(matches) > 1:
            row["status"] = "AMBIGUOUS_DUPLICATE_TITLE_ARTIST_FILES"
            row["matching_files"] = [p.name for p in matches]
            report["errors"].append(row)
        else:
            path = matches[0]
            try:
                # Do not accept files outside the explicitly selected intake directory.
                path.relative_to(intake)
                metrics = inspect_mp3(path)
                relative = path.relative_to(ROOT).as_posix()
                entry["audio_file"] = relative
                entry["audio_sha256"] = metrics["sha256"]
                entry["audio_duration_seconds"] = metrics["duration_seconds"]
                entry["audio_source"] = "owner_supplied"
                row.update({"status": "VERIFIED_FILE_INTEGRITY", "filename": path.name,
                            "path": relative, **metrics})
                report["verified"].append(row)
            except Exception as exc:
                row.update({"status": "INVALID_MP3", "error": f"{type(exc).__name__}: {exc}"})
                report["errors"].append(row)
        report["entries"].append(row)

    MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\\n", encoding="utf-8")
    report["status"] = (
        "ALL_SUPPLIED_MP3S_VERIFIED" if len(report["verified"]) == 20 and
        not report["missing"] and not report["errors"] else "OWNER_MP3_INTAKE_INCOMPLETE"
    )
    REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "verified": len(report["verified"]),
                      "missing": len(report["missing"]), "invalid_or_ambiguous": len(report["errors"]),
                      "intake_dir": str(intake),
                      "report": str(REPORT.relative_to(ROOT))}, indent=2))
    return 0 if not report["errors"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
