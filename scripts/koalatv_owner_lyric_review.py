#!/usr/bin/env python3
"""Record an explicit human full-track lyric/timing review; never self-approve Gemini output."""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "production" / "music_lyric_videos"
MANIFEST = BASE / "weekly_manifest.json"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def checked_file(value: str, suffixes: set[str] | None = None) -> Path:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("A required asset path is missing.")
    path = (ROOT / value).resolve()
    if ROOT not in path.parents or not path.is_file() or path.stat().st_size == 0:
        raise ValueError(f"Required asset is missing, empty or outside the repository: {value}")
    if suffixes and path.suffix.lower() not in suffixes:
        raise ValueError(f"Unexpected asset type: {value}")
    return path


def validate_package(entry: dict) -> tuple[dict, dict, Path, Path, Path, Path]:
    alignment = entry.get("lyric_alignment")
    if not isinstance(alignment, dict):
        raise ValueError("Gemini alignment metadata is missing.")
    evidence_path = checked_file(alignment.get("evidence_file"), {".json"})
    audio_path = checked_file(entry.get("audio_file"), {".mp3"})
    source_path = checked_file(entry.get("lyrics_text_file"), {".txt"})
    lrc_path = checked_file(entry.get("lyrics_file"), {".lrc"})
    srt_path = checked_file(entry.get("srt_file"), {".srt"})
    evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
    audio_hash, source_hash = sha256(audio_path), sha256(source_path)
    lrc_hash, srt_hash = sha256(lrc_path), sha256(srt_path)
    expected = {
        "audio_sha256": audio_hash,
        "source_lyrics_sha256": source_hash,
        "lyrics_sha256": lrc_hash,
        "srt_sha256": srt_hash,
    }
    for key, value in expected.items():
        if evidence.get(key) != value:
            raise ValueError(f"Alignment evidence hash mismatch: {key}.")
    if alignment.get("audio_sha256") != audio_hash:
        raise ValueError("Manifest audio hash does not match the exact MP3.")
    if alignment.get("source_lyrics_sha256") != source_hash:
        raise ValueError("Manifest source-lyrics hash does not match the source text.")
    if alignment.get("lyrics_sha256") != lrc_hash or alignment.get("srt_sha256") != srt_hash:
        raise ValueError("Manifest LRC/SRT hashes do not match the generated files.")
    if evidence.get("status") not in {"UNVERIFIED", "VERIFIED"}:
        raise ValueError("Unexpected alignment evidence state.")
    cues = evidence.get("cues")
    source_lines = [line.strip() for line in source_path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    if not isinstance(cues, list) or not cues or len(cues) != len(source_lines):
        raise ValueError("Cue count does not match the non-empty source lyric lines.")
    for index, cue in enumerate(cues):
        if not isinstance(cue, dict) or cue.get("text") != source_lines[index]:
            raise ValueError(f"Cue {index + 1} differs from the exact supplied source line.")
    if not evidence.get("request_receipts"):
        raise ValueError("Gemini request receipts are missing.")
    return alignment, evidence, evidence_path, audio_path, lrc_path, srt_path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--territory", required=True, choices=("global", "philippines"))
    parser.add_argument("--rank", type=int, help="Review only this rank; default reviews all ten.")
    parser.add_argument("--interactive", action="store_true", help="Ask for explicit full-track listening approval.")
    args = parser.parse_args()
    if not args.interactive:
        parser.error("--interactive is required; Gemini output cannot approve itself.")
    if args.rank is not None and not 1 <= args.rank <= 10:
        parser.error("--rank must be between 1 and 10.")

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    entries = sorted(
        (e for e in manifest.get("entries", [])
         if e.get("territory") == args.territory
         and (args.rank is None or int(e.get("rank", 0)) == args.rank)),
        key=lambda e: int(e.get("rank", 999)),
    )
    if not entries:
        raise SystemExit(f"No {args.territory} entries selected.")

    reviewer = input("Reviewer name/role (channel owner): ").strip()
    if not reviewer:
        raise SystemExit("A reviewer identity is required.")
    approved_count = 0
    for entry in entries:
        rank = int(entry.get("rank", 0))
        try:
            alignment, evidence, evidence_path, audio_path, lrc_path, srt_path = validate_package(entry)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            print(f"SKIP {args.territory} #{rank}: {exc}")
            continue
        if alignment.get("status") == "VERIFIED" and evidence.get("status") == "VERIFIED":
            approved_count += 1
            print(f"ALREADY VERIFIED {args.territory} #{rank}: {entry.get('title')}")
            continue
        print(f"\nREVIEW {args.territory} #{rank}: {entry.get('artist')} — {entry.get('title')}")
        print(f"Audio: {audio_path}")
        print(f"LRC:   {lrc_path}")
        print(f"SRT:   {srt_path}")
        print("Listen to the entire MP3 while checking every lyric cue against the actual vocal.")
        confirmation = input("Type LISTENED_AND_CHECKED_FULL_TRACK to approve this package: ").strip()
        if confirmation != "LISTENED_AND_CHECKED_FULL_TRACK":
            print(f"NOT APPROVED {args.territory} #{rank}")
            continue
        notes = input("Review notes (required; describe timing/wording check): ").strip()
        if not notes:
            print(f"NOT APPROVED {args.territory} #{rank}: review notes are required.")
            continue
        reviewed_at = datetime.now(timezone.utc).isoformat()
        review = {
            "status": "APPROVED",
            "reviewer": reviewer,
            "reviewed_at": reviewed_at,
            "review_notes": notes,
            "full_track_listened": True,
            "audio_sha256": sha256(audio_path),
            "lyrics_sha256": sha256(lrc_path),
            "srt_sha256": sha256(srt_path),
        }
        evidence["status"] = "VERIFIED"
        evidence["verification_state"] = "HUMAN_FULL_TRACK_LISTENING_REVIEW_APPROVED"
        evidence["human_listening_review"] = review
        alignment["status"] = "VERIFIED"
        alignment["human_listening_review"] = review
        evidence_path.write_text(json.dumps(evidence, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        approved_count += 1
        print(f"VERIFIED {args.territory} #{rank}: {entry.get('title')}")

    temporary = MANIFEST.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(MANIFEST)
    print(f"Human review approved: {approved_count}/{len(entries)} selected entries.")
    return 0 if approved_count == len(entries) else 2


if __name__ == "__main__":
    raise SystemExit(main())
