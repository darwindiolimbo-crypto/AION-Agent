#!/usr/bin/env python3
"""Inventory supplied KoalaTV MP3s and suggest chart matches from filenames."""
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import re
import shutil
import subprocess
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "production/music_lyric_videos"
MANIFEST = BASE / "weekly_manifest.json"
REPORT = BASE / "LATEST_MP3_SOURCE_DISCOVERY.json"
INTAKE = BASE / "audio"
PHONE_MUSIC = Path("/storage/emulated/0/Music")
MIN_DURATION_SECONDS = 120.0
MAX_DURATION_SECONDS = 600.0
AUTO_MATCH_SCORE = 0.84
MIN_MATCH_MARGIN = 0.08


def normalize(value: str) -> str:
    value = unicodedata.normalize("NFKD", str(value)).casefold()
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    return " ".join(re.findall(r"[a-z0-9]+", value))


def similarity(expected: str, filename: str) -> float:
    expected_norm, file_norm = normalize(expected), normalize(filename)
    if not expected_norm or not file_norm:
        return 0.0
    if expected_norm in file_norm:
        return 1.0
    seq = difflib.SequenceMatcher(None, expected_norm, file_norm).ratio()
    expected_tokens, file_tokens = set(expected_norm.split()), set(file_norm.split())
    containment = len(expected_tokens & file_tokens) / max(1, len(expected_tokens))
    return max(seq, containment)


def match_score(title: str, artist: str, filename: str) -> dict:
    title_score = similarity(title, filename)
    artist_norm = normalize(artist)
    filename_norm = normalize(Path(filename).stem)
    artist_tokens = set(artist_norm.split())
    filename_tokens = set(filename_norm.split())
    artist_score = (
        len(artist_tokens & filename_tokens) / len(artist_tokens)
        if artist_tokens else 0.0
    )
    # A title is the primary identifier. Artist words improve ranking but are
    # not mandatory because filenames often omit or abbreviate artist names.
    overall = 0.82 * title_score + 0.18 * (artist_score if artist_score else 0.5)
    return {
        "title_similarity": round(title_score, 4),
        "artist_similarity": round(artist_score, 4),
        "score": round(overall, 4),
    }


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
    return {
        "bytes": path.stat().st_size,
        "duration_seconds": round(duration, 3),
        "sha256": digest.hexdigest(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="List supplied MP3s and suggest similar chart title/artist matches from filenames."
    )
    parser.add_argument("--intake-dir", default=str(INTAKE))
    parser.add_argument("--phone-source-dir", default=str(PHONE_MUSIC),
                        help="Optional Android Music folder used only to import exact owner-supplied filenames into repository intake")
    parser.add_argument("--territory", choices=("global", "philippines"),
                        help="Limit this intake report to one chart territory")
    args = parser.parse_args()
    intake = Path(args.intake_dir).expanduser().resolve()
    phone_source = Path(args.phone_source_dir).expanduser().resolve()
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    INTAKE.mkdir(parents=True, exist_ok=True)

    # Phone is an intake source only. Copy exact owner-listed filenames into
    # the repository audio folder; never rename, transcode, download, or
    # substitute tracks. A recorded SHA-256 must match before import.
    phone_imports = []
    phone_import_errors = []
    for entry in manifest.get("entries", []):
        if entry.get("territory") not in {"global", "philippines"}:
            continue
        owner_meta = entry.get("owner_supplied_audio") or {}
        filename = owner_meta.get("filename") or Path(str(entry.get("audio_file") or "")).name
        if not filename:
            # The Philippines chart repeats the same Ashe track already
            # supplied for Global. Reuse that exact owner-supplied audio file.
            duplicate = next((other for other in manifest.get("entries", [])
                              if other is not entry
                              and normalize(other.get("title", "")) == normalize(entry.get("title", ""))
                              and normalize(other.get("artist", "")) == normalize(entry.get("artist", ""))
                              and other.get("audio_file")), None)
            if duplicate:
                for key in ("audio_file", "audio_sha256", "audio_duration_seconds", "audio_source"):
                    if duplicate.get(key):
                        entry[key] = duplicate[key]
                filename = Path(str(entry.get("audio_file") or "")).name
        if not filename:
            continue
        source = phone_source / filename
        destination = intake / filename
        expected_sha = entry.get("audio_sha256")
        if source.is_file() and not destination.exists():
            try:
                source_metrics = inspect_mp3(source)
                if expected_sha and source_metrics["sha256"] != expected_sha:
                    raise ValueError("phone MP3 SHA-256 does not match the manifest owner-supplied hash")
                shutil.copy2(source, destination)
                copied_metrics = inspect_mp3(destination)
                if copied_metrics["sha256"] != source_metrics["sha256"]:
                    raise ValueError("copied MP3 SHA-256 differs from the phone source")
                phone_imports.append({
                    "filename": filename,
                    "source": str(source),
                    "destination": destination.relative_to(ROOT).as_posix()
                        if destination.is_relative_to(ROOT) else str(destination),
                    **copied_metrics,
                })
            except Exception as exc:
                phone_import_errors.append({
                    "filename": filename,
                    "source": str(source),
                    "error": f"{type(exc).__name__}: {exc}",
                })
        elif source.is_file() and destination.is_file():
            # Never overwrite an existing repository asset. Verify that both
            # copies are identical before treating the phone file as synced.
            try:
                source_metrics = inspect_mp3(source)
                destination_metrics = inspect_mp3(destination)
                if source_metrics["sha256"] != destination_metrics["sha256"]:
                    raise ValueError("repository file differs from the exact phone source; refusing overwrite")
            except Exception as exc:
                phone_import_errors.append({
                    "filename": filename,
                    "source": str(source),
                    "error": f"{type(exc).__name__}: {exc}",
                })

    files = sorted(
        path.resolve() for path in intake.rglob("*")
        if path.is_file() and path.suffix.casefold() == ".mp3"
    ) if intake.is_dir() else []

    report = {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "adapter": "owner_supplied_mp3_filename_similarity_match",
        "match_rule": "exact owner filename and SHA-256 first; fuzzy filename comparison only for unassigned files; no network search",
        "intake_dir": str(intake),
        "file_list": [],
        "phone_imports": phone_imports,
        "phone_import_errors": phone_import_errors,
        "entries": [],
        "verified": [],
        "missing": [],
        "review_required": [],
        "errors": list(phone_import_errors),
        "network_search_performed": False,
        "download_performed": False,
    }

    usable_files = []
    for path in files:
        item = {"filename": path.name, "path": str(path)}
        try:
            path.relative_to(intake)
            metrics = inspect_mp3(path)
            item.update(metrics)
            item["status"] = "MP3_INTEGRITY_VERIFIED"
            usable_files.append((path, item))
        except Exception as exc:
            item["status"] = "INVALID_MP3"
            item["error"] = f"{type(exc).__name__}: {exc}"
            report["errors"].append(item)
        report["file_list"].append(item)

    used_files = set()
    title_counts = {}
    for chart_entry in manifest.get("entries", []):
        if (chart_entry.get("territory") in {"philippines", "global"}
                and (not args.territory or chart_entry.get("territory") == args.territory)):
            key = normalize(str(chart_entry.get("title", "")))
            title_counts[key] = title_counts.get(key, 0) + 1

    for entry in manifest.get("entries", []):
        if (entry.get("territory") not in {"philippines", "global"}
                or (args.territory and entry.get("territory") != args.territory)):
            continue
        title = str(entry.get("title", "")).strip()
        artist = str(entry.get("artist", "")).strip()
        row = {
            "territory": entry.get("territory"),
            "rank": entry.get("rank"),
            "title": title,
            "artist": artist,
        }
        if not title:
            row["status"] = "MISSING_CHART_TITLE"
            report["errors"].append(row)
            report["entries"].append(row)
            continue

        existing_value = entry.get("audio_file")
        existing_hash = entry.get("audio_sha256")

        # Legacy Android paths are metadata, not files available to a
        # GitHub-hosted runner. Resolve by exact basename inside the committed
        # repository intake only; never pretend /storage/emulated/... exists
        # on GitHub and never substitute a different song by fuzzy matching.
        if isinstance(existing_value, str) and existing_value.startswith("/storage/emulated/"):
            repo_candidate = (intake / Path(existing_value).name).resolve()
            try:
                repo_candidate.relative_to(intake)
            except ValueError:
                repo_candidate = None
            if repo_candidate is not None and repo_candidate.is_file():
                try:
                    repo_metrics = inspect_mp3(repo_candidate)
                except (ValueError, OSError, subprocess.SubprocessError, json.JSONDecodeError):
                    repo_metrics = None
                if repo_metrics and (not existing_hash or repo_metrics["sha256"] == existing_hash):
                    entry["audio_file"] = repo_candidate.relative_to(ROOT).as_posix()
                    entry["audio_sha256"] = repo_metrics["sha256"]
                    entry["audio_duration_seconds"] = repo_metrics["duration_seconds"]
                    entry["audio_source"] = "owner_supplied_repository"
                    used_files.add(str(repo_candidate))
                    row.update({
                        "status": "DEVICE_PATH_RESOLVED_TO_EXACT_REPOSITORY_FILE",
                        "selected_file": entry["audio_file"],
                        "match_score": 1.0,
                        "match_margin": 1.0,
                    })
                    report["verified"].append(row)
                    report["entries"].append(row)
                    continue
            row.update({
                "status": "PHONE_ONLY_MP3_NOT_PRESENT_IN_GITHUB_REPOSITORY",
                "device_path": existing_value,
                "expected_repository_path": (Path("production/music_lyric_videos/audio") / Path(existing_value).name).as_posix(),
            })
            report["missing"].append(row)
            report["entries"].append(row)
            continue

        # Trust an already recorded owner-supplied repository match only when
        # the exact file exists inside the intake directory and its current
        # bytes still match the manifest SHA-256. This prevents fuzzy matching
        # from downgrading a previously hash-verified Global entry.
        existing_value = entry.get("audio_file")
        existing_hash = entry.get("audio_sha256")
        if isinstance(existing_value, str) and existing_value.strip() and existing_hash:
            existing_path = (ROOT / existing_value).resolve()
            try:
                existing_path.relative_to(intake)
                existing_metrics = inspect_mp3(existing_path)
            except (ValueError, OSError, subprocess.SubprocessError, json.JSONDecodeError):
                existing_metrics = None
            if existing_metrics and existing_metrics["sha256"] == existing_hash:
                used_files.add(str(existing_path))
                row.update({
                    "status": "EXISTING_HASH_VERIFIED_MATCH",
                    "selected_file": existing_value,
                    "match_score": 1.0,
                    "match_margin": 1.0,
                })
                report["verified"].append(row)
                report["entries"].append(row)
                continue

        candidates = []
        for path, inventory_item in usable_files:
            if str(path) in used_files:
                continue
            scores = match_score(title, artist, path.stem)
            candidates.append({
                "filename": path.name,
                "path": str(path),
                **scores,
                "duration_seconds": inventory_item["duration_seconds"],
                "sha256": inventory_item["sha256"],
            })
        candidates.sort(key=lambda candidate: candidate["score"], reverse=True)
        row["candidates"] = candidates[:5]

        if not candidates:
            row["status"] = "NO_SUPPLIED_MP3_FILES_FOUND"
            report["missing"].append(row)
        else:
            best = candidates[0]
            runner_up = candidates[1]["score"] if len(candidates) > 1 else 0.0
            margin = best["score"] - runner_up
            # An exact title match is sufficient when the artist string is
            # abbreviated in the filename (for example, long featured-artist
            # lists). Keep the score and runner-up margin safeguards so a
            # coincidental title fragment cannot silently select an MP3.
            artist_confirmed = best["artist_similarity"] >= 0.35
            exact_title_confirmed = best["title_similarity"] == 1.0
            if (best["title_similarity"] >= AUTO_MATCH_SCORE
                    and best["score"] >= AUTO_MATCH_SCORE
                    and (artist_confirmed or exact_title_confirmed)
                    and margin >= MIN_MATCH_MARGIN):
                selected = Path(best["path"])
                try:
                    audio_path_value = selected.relative_to(ROOT).as_posix()
                    source_kind = "owner_supplied_repository"
                except ValueError:
                    audio_path_value = str(selected)
                    source_kind = "owner_supplied_device"
                entry["audio_file"] = audio_path_value
                entry["audio_sha256"] = best["sha256"]
                entry["audio_duration_seconds"] = best["duration_seconds"]
                entry["audio_source"] = source_kind
                used_files.add(str(selected))
                row.update({
                    "status": "AUTO_MATCHED_HIGH_CONFIDENCE",
                    "selected_file": audio_path_value,
                    "match_score": best["score"],
                    "match_margin": round(margin, 4),
                })
                report["verified"].append(row)
            else:
                row["status"] = "CANDIDATE_MATCH_REQUIRES_OWNER_REVIEW"
                row["match_margin"] = round(margin, 4)
                report["review_required"].append(row)
        report["entries"].append(row)

    MANIFEST.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    expected_entries = 10 if args.territory else 20
    report["status"] = (
        f"ALL_{expected_entries}_MATCHED_AND_VERIFIED"
        if len(report["verified"]) == expected_entries and not report["errors"]
        and not report["review_required"] and not report["missing"]
        else "OWNER_MP3_INTAKE_INCOMPLETE"
    )
    REPORT.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "status": report["status"],
        "mp3_files_found": len(report["file_list"]),
        "auto_matched": len(report["verified"]),
        "needs_review": len(report["review_required"]),
        "missing": len(report["missing"]),
        "invalid": len(report["errors"]),
        "intake_dir": str(intake),
        "report": str(REPORT.relative_to(ROOT)),
    }, indent=2))
    return 0 if report["status"] == f"ALL_{expected_entries}_MATCHED_AND_VERIFIED" else 2


if __name__ == "__main__":
    raise SystemExit(main())
