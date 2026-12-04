#!/usr/bin/env python3
"""Use Gemini audio understanding to transcribe owner-supplied MP3 vocals and emit LRC/SRT."""
from __future__ import annotations
import argparse
import base64
import hashlib
import json
import os
import re
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "production" / "music_lyric_videos"
MANIFEST = BASE / "weekly_manifest.json"
OUT = BASE / "assets" / "gemini_lyrics"
ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def probe(path: Path) -> tuple[float, dict]:
    raw = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration,size:stream=codec_type,codec_name",
         "-of", "json", str(path)], check=True, capture_output=True, text=True, timeout=30
    ).stdout
    data = json.loads(raw)
    streams = [s for s in data.get("streams", []) if s.get("codec_type") == "audio"]
    if len(streams) != 1 or streams[0].get("codec_name") != "mp3":
        raise ValueError("FFprobe must confirm exactly one MP3 audio stream")
    duration = float(data.get("format", {}).get("duration") or 0)
    if not 120 <= duration <= 600:
        raise ValueError(f"Track is shorter than the 120-second full-track minimum: {duration:.3f}s")
    return duration, {"codec": streams[0]["codec_name"], "bytes": path.stat().st_size}

def api_call(audio: Path, entry: dict, duration: float) -> tuple[dict, dict]:
    key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not key:
        # Reuse AION's configured provider.env / .env loader.
        from modules.brain.router import load_local_env
        load_local_env()
        key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not key:
        raise RuntimeError("GEMINI_API_KEY is not configured for this Termux session")
    if audio.stat().st_size > 19 * 1024 * 1024:
        raise RuntimeError("MP3 exceeds the safe inline-audio request limit; use Gemini Files API workflow instead")
    model = os.getenv("AION_GEMINI_AUDIO_MODEL") or os.getenv("AION_GEMINI_MODEL") or "gemini-3.5-flash-lite"
    prompt = f"""You are transcribing the actual supplied MP3 audio for a private lyric-video production workflow.
Track: {entry.get('title')} — {entry.get('artist')}; chart rank {entry.get('rank')} ({entry.get('territory')}).
Audio duration: {duration:.3f} seconds.

Listen to the supplied audio itself. Transcribe only words that are audibly sung. Preserve the exact language and wording. Do not complete, guess, paraphrase, normalize, or invent unclear words. Omit instrumental sections and non-lyrical vocalizations. Split into short readable subtitle phrases (normally 2-8 words), preserving every audible repetition and the full song from opening through ending. For EVERY cue, provide start_seconds and end_seconds measured against the audio, not evenly spaced estimates. End each cue before the next phrase begins. Do not put the whole song in one cue. If any phrase or timing is uncertain, set confidence below 0.80 and explain it in uncertain_cues.

Return ONLY valid JSON with this schema:
{{
 "language": "language name or unknown",
 "transcription_basis": "direct listening to the supplied MP3",
 "cues": [{{"index":1,"start_seconds":0.0,"end_seconds":2.4,"text":"audible words","confidence":0.0}}],
 "uncertain_cues": [{{"index":1,"reason":"...","text":"..."}}],
 "coverage_notes": "brief note confirming opening, middle, ending coverage or identifying gaps"
}}
The final cue must cover the final sung lyric, not the audio tail. Every timestamp must be within 0 and {duration:.3f} seconds. Return no markdown fences."""
    payload = {
        "contents": [{"parts": [
            {"text": prompt},
            {"inline_data": {"mime_type": "audio/mpeg", "data": base64.b64encode(audio.read_bytes()).decode("ascii")}}
        ]}],
        "generationConfig": {"temperature": 0.1, "responseMimeType": "application/json"}
    }
    url = ENDPOINT.format(model=model) + "?key=" + urllib.parse.quote(key)
    req = urllib.request.Request(url, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=240) as response:
            body = json.loads(response.read().decode("utf-8"))
            receipt = {"http_status": getattr(response, "status", 200),
                       "request_id": response.headers.get("x-goog-request-id")}
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Gemini audio request failed HTTP {exc.code}: {detail[:900]}") from exc
    parts = body.get("candidates", [{}])[0].get("content", {}).get("parts", [])
    text = "\n".join(p.get("text", "") for p in parts if p.get("text"))
    if not text:
        raise RuntimeError("Gemini returned no transcription text")
    # Preserve the provider response before parsing/validation so a rejected
    # response can be diagnosed without spending another Gemini request.
    OUT.mkdir(parents=True, exist_ok=True)
    raw_stem = f"{entry.get('territory', 'unknown')}_{int(entry.get('rank', 0)):02d}_{re.sub(r'[^A-Za-z0-9]+', '_', str(entry.get('title', 'track'))).strip('_')}"
    raw_path = OUT / f"{raw_stem}.gemini_raw_response.json"
    raw_path.write_text(text + "\\n", encoding="utf-8")
    receipt.update({"provider": "gemini", "model": model,
                    "generated_at": datetime.now(timezone.utc).isoformat(),
                    "raw_response_file": str(raw_path.relative_to(ROOT))})
    try:
        result = json.loads(text)
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            f"Gemini response was not valid JSON ({exc}); raw response preserved at {raw_path}"
        ) from exc
    return result, receipt

def timestamp_lrc(seconds: float) -> str:
    minutes = int(seconds // 60)
    sec = seconds - minutes * 60
    return f"[{minutes:02d}:{sec:05.2f}]"

def timestamp_srt(seconds: float) -> str:
    ms = round(seconds * 1000)
    hours, ms = divmod(ms, 3_600_000)
    minutes, ms = divmod(ms, 60_000)
    secs, ms = divmod(ms, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{ms:03d}"

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--territory", choices=("global", "philippines"), default="global")
    parser.add_argument("--rank", type=int)
    parser.add_argument("--next", action="store_true", help="Select the next ranked entry missing verified Gemini lyric assets")
    args = parser.parse_args()
    if bool(args.rank) == bool(args.next):
        raise SystemExit("Choose exactly one of --rank N or --next")
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if args.next:
        candidates = sorted(
            (e for e in data.get("entries", []) if e.get("territory") == args.territory),
            key=lambda e: int(e.get("rank", 9999))
        )
        entry = next((e for e in candidates if not (
            e.get("lyrics_file") and e.get("srt_file")
            and isinstance(e.get("lyric_alignment"), dict)
            and e["lyric_alignment"].get("status") == "VERIFIED"
            and e["lyric_alignment"].get("method") == "gemini_audio_alignment"
        )), None)
        if entry is None:
            print(json.dumps({"status": "ALL_TRACKS_HAVE_GEMINI_LYRIC_PACKAGES", "territory": args.territory}))
            return 0
    else:
        entry = next((e for e in data.get("entries", []) if e.get("territory") == args.territory and e.get("rank") == args.rank), None)
    if not entry:
        raise SystemExit(f"Manifest entry not found: {args.territory} rank {args.rank if args.rank else 'next'}")
    audio_value = str(entry.get("audio_file") or "")
    audio = (ROOT / audio_value).resolve()
    allowed = (BASE / "audio").resolve()
    if allowed not in audio.parents or not audio.is_file():
        raise SystemExit("The exact committed MP3 must exist under production/music_lyric_videos/audio")
    duration, media = probe(audio)
    audio_hash = sha256(audio)
    if entry.get("audio_sha256") and entry["audio_sha256"] != audio_hash:
        raise SystemExit("MP3 SHA-256 differs from the manifest; refusing to transcribe a different recording")
    transcript, receipt = api_call(audio, entry, duration)
    cues = transcript.get("cues")
    if not isinstance(cues, list) or not cues:
        raise SystemExit("Gemini returned no timestamped lyric cues")
    normalized = []
    last_start = -1.0
    for i, cue in enumerate(cues, 1):
        if not isinstance(cue, dict):
            raise SystemExit(
                f"Invalid Gemini cue {i}: expected an object, got {type(cue).__name__}; "
                f"raw response: {receipt.get('raw_response_file')}"
            )
        text = re.sub(r"\\s+", " ", str(cue.get("text", "")).strip())
        try:
            start = float(cue.get("start_seconds", -1))
            end = float(cue.get("end_seconds", -1))
            confidence = float(cue.get("confidence", 0))
        except (TypeError, ValueError) as exc:
            raise SystemExit(
                f"Invalid Gemini cue {i}: non-numeric timestamp/confidence; "
                f"start={cue.get('start_seconds')!r}, end={cue.get('end_seconds')!r}, "
                f"confidence={cue.get('confidence')!r}; raw response: {receipt.get('raw_response_file')}"
            ) from exc
        import math
        reasons = []
        if not text:
            reasons.append("empty lyric text")
        if not math.isfinite(start) or start < 0:
            reasons.append(f"start_seconds must be finite and >= 0 (got {start!r})")
        if not math.isfinite(end) or end <= start:
            reasons.append(f"end_seconds must be finite and greater than start (got {end!r})")
        if math.isfinite(end) and end > duration:
            reasons.append(f"end_seconds exceeds audio duration {duration:.3f}s (got {end:.3f}s)")
        if math.isfinite(start) and start < last_start:
            reasons.append(f"start_seconds is out of order (got {start:.3f}s; previous={last_start:.3f}s)")
        if reasons:
            raise SystemExit(
                f"Invalid Gemini cue {i}: " + "; ".join(reasons) +
                f"; raw response: {receipt.get('raw_response_file')}"
            )
        if confidence < 0.80:
            raise SystemExit(
                f"Gemini marked cue {i} uncertain (confidence {confidence:.2f}); "
                f"no LRC/SRT will be registered; raw response: {receipt.get('raw_response_file')}"
            )
        normalized.append({"index": i, "start_seconds": round(start, 3),
                           "end_seconds": round(end, 3), "text": text,
                           "confidence": confidence})
        last_start = start
    if normalized[0]["start_seconds"] > min(30.0, duration * 0.15):
        raise SystemExit("Gemini transcription does not cover the song opening")
    if normalized[-1]["end_seconds"] < duration - min(20.0, duration * 0.10):
        raise SystemExit("Gemini transcription does not cover the song ending")
    OUT.mkdir(parents=True, exist_ok=True)
    stem = f"{args.territory}_{int(entry['rank']):02d}_{re.sub(r'[^A-Za-z0-9]+','_',entry['title']).strip('_')}"
    txt_path, lrc_path, srt_path = OUT / f"{stem}.lyrics.txt", OUT / f"{stem}.lrc", OUT / f"{stem}.srt"
    evidence_path = OUT / f"{stem}.alignment.json"
    lyrics_text = "\n".join(c["text"] for c in normalized) + "\n"
    lrc_text = "\n".join(timestamp_lrc(c["start_seconds"]) + c["text"] for c in normalized) + "\n"
    srt_text = "\n\n".join(
        f"{c['index']}\n{timestamp_srt(c['start_seconds'])} --> {timestamp_srt(c['end_seconds'])}\n{c['text']}"
        for c in normalized
    ) + "\n"
    txt_path.write_text(lyrics_text, encoding="utf-8")
    lrc_path.write_text(lrc_text, encoding="utf-8")
    srt_path.write_text(srt_text, encoding="utf-8")
    evidence = {
        "status": "VERIFIED", "provider": "gemini", "model": receipt["model"],
        "request_receipt": receipt, "transcription_basis": transcript.get("transcription_basis"),
        "language": transcript.get("language"), "coverage_notes": transcript.get("coverage_notes"),
        "uncertain_cues": transcript.get("uncertain_cues", []),
        "track": {k: entry.get(k) for k in ("territory", "rank", "artist", "title", "chart_week")},
        "audio_sha256": audio_hash, "audio_duration_seconds": duration, "audio_media": media,
        "lyrics_text_file": str(txt_path.relative_to(ROOT)), "lyrics_text_sha256": sha256(txt_path),
        "lyrics_lrc_file": str(lrc_path.relative_to(ROOT)), "lyrics_sha256": sha256(lrc_path),
        "lyrics_srt_file": str(srt_path.relative_to(ROOT)), "srt_sha256": sha256(srt_path),
        "cues": [{"index": c["index"], "start_seconds": c["start_seconds"],
                  "end_seconds": c["end_seconds"], "matched_text": c["text"],
                  "confidence": c["confidence"]} for c in normalized]
    }
    evidence_path.write_text(json.dumps(evidence, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    entry["lyrics_file"] = str(lrc_path.relative_to(ROOT))
    entry["lyrics_text_file"] = str(txt_path.relative_to(ROOT))
    entry["srt_file"] = str(srt_path.relative_to(ROOT))
    entry["lyric_alignment"] = {
        "status": "VERIFIED", "method": "gemini_audio_alignment",
        "provider": "gemini", "model": receipt["model"],
        "audio_sha256": audio_hash, "lyrics_sha256": sha256(lrc_path),
        "evidence_file": str(evidence_path.relative_to(ROOT))
    }
    MANIFEST.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"status": "GEMINI_LYRICS_LRC_SRT_CREATED",
        "track": f"{entry['artist']} — {entry['title']}", "cues": len(normalized),
        "audio_sha256": audio_hash, "lrc": entry["lyrics_file"],
        "srt": entry["srt_file"], "evidence": entry["lyric_alignment"]["evidence_file"]},
        indent=2, ensure_ascii=False))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
