#!/usr/bin/env python3
"""Align sourced and cleared lyrics to the exact chart MP3 with Gemini; never transcribe or invent lyrics."""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from scripts.music_lyric_video_pipeline import safe_asset, safe_audio_asset, validate_rights

BASE = ROOT / "production" / "music_lyric_videos"
MANIFEST = BASE / "weekly_manifest.json"
OUTPUT = BASE / "assets" / "gemini_lyrics"
ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
CHUNK_SECONDS = 36.0
OVERLAP_SECONDS = 2.0
MIN_CONFIDENCE = 0.80


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def probe_full_track(path: Path) -> tuple[float, dict]:
    process = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "format=duration:stream=codec_type,codec_name",
         "-of", "json", str(path)],
        capture_output=True, text=True, check=True, timeout=30,
    )
    info = json.loads(process.stdout)
    streams = [item for item in info.get("streams", []) if item.get("codec_type") == "audio"]
    if len(streams) != 1 or streams[0].get("codec_name") != "mp3":
        raise ValueError("FFprobe did not confirm exactly one MP3 audio stream.")
    duration = float(info.get("format", {}).get("duration") or 0)
    if not 120.0 <= duration <= 600.0:
        raise ValueError(f"MP3 duration {duration:.3f}s is outside the full-track range 120–600 seconds.")
    return duration, {
        "codec": "mp3",
        "bytes": path.stat().st_size,
        "duration_seconds": round(duration, 3),
    }


def load_sourced_lyrics(entry: dict, audio_hash: str) -> tuple[Path, Path, list[str], str]:
    text_path = safe_asset(entry.get("lyrics_text_file"), {".txt"})
    provenance_path = safe_asset(entry.get("lyrics_source_file"), {".json"})
    raw_text = text_path.read_text(encoding="utf-8-sig")
    # Only remove line-edge whitespace; preserve all internal source wording.
    lines = [line.strip() for line in raw_text.splitlines()]
    lines = [line for line in lines if line]
    if not lines:
        raise ValueError("Source lyric file contains no lines.")
    text_hash = sha256(text_path)
    declared = str(entry.get("lyrics_text_sha256") or "").lower()
    if declared and declared != text_hash:
        raise ValueError("Source lyric SHA-256 differs from the manifest.")
    evidence = json.loads(provenance_path.read_text(encoding="utf-8"))
    if not isinstance(evidence, dict) or evidence.get("status") not in {"VERIFIED", "CLEARED"}:
        raise ValueError("Lyrics-source provenance must be VERIFIED or CLEARED.")
    track = evidence.get("track", {})
    for field in ("territory", "rank", "artist", "title", "chart_week"):
        if track.get(field) != entry.get(field):
            raise ValueError(f"Lyrics-source provenance does not match manifest field {field}.")
    if evidence.get("audio_sha256") != audio_hash or evidence.get("lyrics_sha256") != text_hash:
        raise ValueError("Lyrics-source provenance does not bind the exact MP3 and source-text hashes.")
    sources = evidence.get("sources")
    if not isinstance(sources, list) or len(sources) < 2:
        raise ValueError("At least two independent lyric sources are required.")
    for number, source in enumerate(sources, 1):
        if not isinstance(source, dict) or not str(source.get("url") or "").startswith("https://"):
            raise ValueError(f"Lyrics source #{number} lacks an HTTPS URL.")
        if not (source.get("retrieved_at") or source.get("checked_at")):
            raise ValueError(f"Lyrics source #{number} lacks a retrieval timestamp.")
    return text_path, provenance_path, lines, text_hash


def lrc_time(seconds: float) -> str:
    return f"[{int(seconds // 60):02d}:{seconds % 60:05.2f}]"


def srt_time(seconds: float) -> str:
    milliseconds = round(seconds * 1000)
    hours, milliseconds = divmod(milliseconds, 3_600_000)
    minutes, milliseconds = divmod(milliseconds, 60_000)
    whole_seconds, milliseconds = divmod(milliseconds, 1000)
    return f"{hours:02d}:{minutes:02d}:{whole_seconds:02d},{milliseconds:03d}"


def gemini_align(segment_path: Path, entry: dict, segment_duration: float,
                 source_lines: list[str], *, chunk_index: int,
                 chunk_count: int, track_offset: float) -> tuple[dict, dict]:
    key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not key:
        raise RuntimeError("GEMINI_SECRET_MISSING: GitHub Actions must provide GEMINI_API_KEY or GOOGLE_API_KEY.")
    if segment_path.stat().st_size > 19 * 1024 * 1024:
        raise RuntimeError("Gemini audio segment exceeds the inline request size limit.")
    model = os.getenv("AION_GEMINI_AUDIO_MODEL") or os.getenv("AION_GEMINI_MODEL") or "gemini-3.5-flash-lite"
    numbered = "\n".join(f"{index}: {line}" for index, line in enumerate(source_lines, 1))
    prompt = f"""Align the already sourced and cleared lyric text below to the supplied audio segment.
Do not transcribe, paraphrase, complete, normalize, reorder, correct or invent words.
Track: {entry.get('artist')} — {entry.get('title')} ({entry.get('territory')} rank {entry.get('rank')}).
Segment {chunk_index}/{chunk_count}; duration {segment_duration:.3f}s; full-track offset {track_offset:.3f}s.
All timestamps are relative to this segment only.

AUTHORITATIVE SOURCE LYRICS:
{numbered}

Return a cue only when one exact source line is audibly sung in this segment.
Every cue must include source_line_index and copy that source line byte-for-byte.
Repeated lyric lines remain separate numbered source lines.
For an instrumental/no-vocal segment return an empty cues array and say so in coverage_notes.
Use real vocal onset/end times; do not estimate evenly spaced timestamps.

Return ONLY JSON:
{{
 "language":"language name or unknown",
 "cues":[{{"source_line_index":1,"start_seconds":0.0,"end_seconds":2.4,"text":"EXACT SOURCE LINE","confidence":0.95}}],
 "uncertain_cues":[{{"source_line_index":1,"reason":"..."}}],
 "coverage_notes":"opening/middle/ending coverage or explicit instrumental/no-vocal segment"
}}
Every cue must be within 0 to {segment_duration:.3f}s. No markdown fences."""
    payload = {
        "contents": [{"parts": [
            {"text": prompt},
            {"inline_data": {
                "mime_type": "audio/wav",
                "data": base64.b64encode(segment_path.read_bytes()).decode("ascii"),
            }},
        ]}],
        "generationConfig": {"temperature": 0.1, "responseMimeType": "application/json"},
    }
    request = urllib.request.Request(
        ENDPOINT.format(model=model) + "?key=" + urllib.parse.quote(key),
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=240) as response:
            body = json.loads(response.read().decode("utf-8"))
            receipt = {
                "provider": "google_genai",
                "model": model,
                "http_status": getattr(response, "status", 200),
                "request_id": response.headers.get("x-goog-request-id"),
                "generated_at": datetime.now(timezone.utc).isoformat(),
            }
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Gemini source-lyric alignment failed HTTP {exc.code}: {detail[:1000]}") from exc
    parts = body.get("candidates", [{}])[0].get("content", {}).get("parts", [])
    raw = "\n".join(part.get("text", "") for part in parts if part.get("text"))
    if not raw:
        raise RuntimeError("Gemini returned an empty alignment response.")
    result = json.loads(raw)
    if not isinstance(result, dict) or not isinstance(result.get("cues"), list):
        raise RuntimeError("Gemini response does not contain a valid cues array.")
    receipt["response_sha256"] = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return result, receipt


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--territory", required=True, choices=("global", "philippines"))
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--rank", type=int)
    choice.add_argument("--next", action="store_true")
    args = parser.parse_args()
    if args.rank is not None and not 1 <= args.rank <= 10:
        raise SystemExit("--rank must be between 1 and 10.")

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    entries = sorted(
        [item for item in manifest.get("entries", []) if item.get("territory") == args.territory],
        key=lambda item: int(item.get("rank", 999)),
    )
    if args.next:
        entry = next((item for item in entries if not (
            item.get("lyrics_file") and item.get("srt_file")
            and isinstance(item.get("lyric_alignment"), dict)
            and item["lyric_alignment"].get("evidence_file")
        )), None)
        if entry is None:
            print(json.dumps({"status": "ALL_TRACKS_HAVE_ALIGNMENT_PACKAGES", "territory": args.territory}))
            return 0
    else:
        entry = next((item for item in entries if int(item.get("rank", 0)) == args.rank), None)
    if entry is None:
        raise SystemExit(f"Manifest entry not found: {args.territory} rank {args.rank or 'next'}.")

    rights_errors = validate_rights(entry)
    if rights_errors:
        raise SystemExit("RIGHTS_NOT_CLEARED: " + "; ".join(rights_errors))
    audio_path = safe_audio_asset(entry.get("audio_file"))
    duration, audio_probe = probe_full_track(audio_path)
    audio_hash = sha256(audio_path)
    if str(entry.get("audio_sha256") or "").lower() != audio_hash:
        raise SystemExit("MP3_SHA256_MISMATCH: refusing to align against a different recording.")
    source_text_path, source_evidence_path, source_lines, source_hash = load_sourced_lyrics(entry, audio_hash)
    if entry.get("lyrics_file") or entry.get("srt_file"):
        raise SystemExit("ALIGNMENT_OUTPUT_EXISTS: refusing to overwrite an existing LRC/SRT package.")

    chunks = math.ceil(duration / CHUNK_SECONDS)
    cues, receipts, coverage = [], [], []
    language = "unknown"
    with tempfile.TemporaryDirectory(prefix="aion_gemini_lyrics_") as temp_dir:
        temp_root = Path(temp_dir)
        for chunk_index in range(1, chunks + 1):
            core_start = (chunk_index - 1) * CHUNK_SECONDS
            core_end = min(duration, chunk_index * CHUNK_SECONDS)
            segment_start = max(0.0, core_start - OVERLAP_SECONDS)
            segment_end = min(duration, core_end + OVERLAP_SECONDS)
            segment_duration = segment_end - segment_start
            wav_path = temp_root / f"segment_{chunk_index:02d}.wav"
            subprocess.run(
                ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                 "-ss", f"{segment_start:.3f}", "-i", str(audio_path),
                 "-t", f"{segment_duration:.3f}", "-vn", "-ac", "1",
                 "-ar", "16000", "-c:a", "pcm_s16le", "-f", "wav", str(wav_path)],
                capture_output=True, text=True, check=True, timeout=120,
            )
            result, receipt = gemini_align(
                wav_path, entry, segment_duration, source_lines,
                chunk_index=chunk_index, chunk_count=chunks, track_offset=segment_start,
            )
            receipts.append(receipt)
            language = result.get("language") or language
            notes = str(result.get("coverage_notes") or "")
            coverage.append({"chunk": chunk_index, "notes": notes})
            if result.get("uncertain_cues"):
                raise SystemExit(f"LOW_CONFIDENCE_ALIGNMENT: chunk {chunk_index} returned uncertain cue(s).")
            if not result["cues"] and not any(
                tag in notes.casefold() for tag in ("instrumental", "no vocals", "no-vocal", "no singing")
            ):
                raise SystemExit(f"EMPTY_ALIGNMENT_UNEXPLAINED: chunk {chunk_index}.")
            for cue_number, cue in enumerate(result["cues"], 1):
                if not isinstance(cue, dict):
                    raise SystemExit(f"INVALID_ALIGNMENT_CUE: chunk {chunk_index}, cue {cue_number}.")
                try:
                    source_index = int(cue.get("source_line_index"))
                    local_start = float(cue.get("start_seconds"))
                    local_end = float(cue.get("end_seconds"))
                    confidence = float(cue.get("confidence", 0))
                except (TypeError, ValueError) as exc:
                    raise SystemExit(f"INVALID_ALIGNMENT_FIELDS: chunk {chunk_index}, cue {cue_number}.") from exc
                if not 1 <= source_index <= len(source_lines):
                    raise SystemExit(f"INVALID_SOURCE_LINE_INDEX: chunk {chunk_index}, cue {cue_number}.")
                if cue.get("text") != source_lines[source_index - 1]:
                    raise SystemExit(f"GEMINI_CHANGED_SOURCE_LYRICS: source line {source_index}.")
                if (not math.isfinite(local_start) or not math.isfinite(local_end)
                    or local_start < 0 or local_end <= local_start
                    or local_end > segment_duration + 0.05):
                    raise SystemExit(f"INVALID_SEGMENT_TIMING: chunk {chunk_index}, cue {cue_number}.")
                if not MIN_CONFIDENCE <= confidence <= 1:
                    raise SystemExit(f"LOW_OR_INVALID_CONFIDENCE: source line {source_index}.")
                absolute_start = segment_start + local_start
                absolute_end = min(duration, segment_start + local_end)
                midpoint = (absolute_start + absolute_end) / 2
                if midpoint >= core_start and (midpoint < core_end or chunk_index == chunks):
                    cues.append({
                        "source_line_index": source_index,
                        "start_seconds": absolute_start,
                        "end_seconds": absolute_end,
                        "confidence": confidence,
                    })

    cues.sort(key=lambda cue: cue["source_line_index"])
    indexes = [cue["source_line_index"] for cue in cues]
    if indexes != list(range(1, len(source_lines) + 1)):
        raise SystemExit(
            f"SOURCE_LYRIC_COVERAGE_MISMATCH: expected {len(source_lines)} exact lines, aligned {len(indexes)}."
        )
    cues.sort(key=lambda cue: (cue["start_seconds"], cue["end_seconds"]))
    normalized = []
    prior_end = -1.0
    for index, cue in enumerate(cues, 1):
        start, end = cue["start_seconds"], cue["end_seconds"]
        if start < prior_end - 0.15 or end <= start or end > duration + 0.05 or end - start > 12:
            raise SystemExit(f"INVALID_MERGED_TIMING: source line {cue['source_line_index']}.")
        normalized.append({
            "index": index,
            "source_line_index": cue["source_line_index"],
            "start_seconds": round(start, 3),
            "end_seconds": round(min(end, duration), 3),
            "text": source_lines[cue["source_line_index"] - 1],
            "confidence": cue["confidence"],
        })
        prior_end = end

    OUTPUT.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"[^A-Za-z0-9]+", "_", str(entry.get("title", "track"))).strip("_")
    stem = f"{args.territory}_{int(entry['rank']):02d}_{slug}"
    lrc_path, srt_path = OUTPUT / f"{stem}.lrc", OUTPUT / f"{stem}.srt"
    aligned_text_path = OUTPUT / f"{stem}.aligned.txt"
    evidence_path = OUTPUT / f"{stem}.alignment.json"
    if any(path.exists() for path in (lrc_path, srt_path, aligned_text_path, evidence_path)):
        raise SystemExit("ALIGNMENT_OUTPUT_EXISTS: refusing to overwrite existing evidence or output.")
    lrc_path.write_text(
        "\n".join(lrc_time(cue["start_seconds"]) + cue["text"] for cue in normalized) + "\n",
        encoding="utf-8",
    )
    srt_path.write_text(
        "\n\n".join(
            f"{cue['index']}\n{srt_time(cue['start_seconds'])} --> {srt_time(cue['end_seconds'])}\n{cue['text']}"
            for cue in normalized
        ) + "\n",
        encoding="utf-8",
    )
    aligned_text_path.write_text("\n".join(cue["text"] for cue in normalized) + "\n", encoding="utf-8")
    generated_at = datetime.now(timezone.utc).isoformat()
    evidence = {
        "status": "UNVERIFIED",
        "provider": "google_genai",
        "model": receipts[0]["model"],
        "generated_at": generated_at,
        "request_receipts": receipts,
        "track": {key: entry.get(key) for key in ("territory", "rank", "artist", "title", "chart_week")},
        "audio_sha256": audio_hash,
        "audio_probe": audio_probe,
        "source_lyrics_file": str(source_text_path.relative_to(ROOT)),
        "source_lyrics_sha256": source_hash,
        "source_provenance_file": str(source_evidence_path.relative_to(ROOT)),
        "source_provenance_sha256": sha256(source_evidence_path),
        "aligned_lyrics_file": str(aligned_text_path.relative_to(ROOT)),
        "aligned_lyrics_sha256": sha256(aligned_text_path),
        "lyrics_lrc_file": str(lrc_path.relative_to(ROOT)),
        "lyrics_sha256": sha256(lrc_path),
        "lyrics_srt_file": str(srt_path.relative_to(ROOT)),
        "srt_sha256": sha256(srt_path),
        "language": language,
        "coverage": coverage,
        "cues": normalized,
        "verification_state": "AWAITING_INDEPENDENT_LYRICS_SCRUTINY_AND_OWNER_LISTENING",
    }
    evidence_path.write_text(json.dumps(evidence, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    entry["lyrics_file"] = str(lrc_path.relative_to(ROOT))
    entry["srt_file"] = str(srt_path.relative_to(ROOT))
    entry["aligned_lyrics_text_file"] = str(aligned_text_path.relative_to(ROOT))
    entry["lyrics_text_sha256"] = source_hash
    entry["lyric_alignment"] = {
        "status": "UNVERIFIED",
        "method": "gemini_source_lyric_audio_alignment",
        "provider": "google_genai",
        "model": receipts[0]["model"],
        "audio_sha256": audio_hash,
        "source_lyrics_sha256": source_hash,
        "lyrics_sha256": sha256(lrc_path),
        "srt_sha256": sha256(srt_path),
        "evidence_file": str(evidence_path.relative_to(ROOT)),
        "awaiting": ["independent_lyrics_scrutiny", "owner_listening_review"],
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": "GEMINI_SOURCE_LYRIC_ALIGNMENT_CREATED_UNVERIFIED",
        "territory": args.territory,
        "rank": entry["rank"],
        "source_lines": len(source_lines),
        "aligned_lines": len(normalized),
        "audio_sha256": audio_hash,
        "source_lyrics_sha256": source_hash,
        "lrc": entry["lyrics_file"],
        "srt": entry["srt_file"],
        "evidence": entry["lyric_alignment"]["evidence_file"],
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
