#!/usr/bin/env python3
"""Generate an unverified, audio-grounded LRC/SRT transcript with Gemini for one Top-10 chart."""
from __future__ import annotations
import argparse
import base64
import hashlib
import json
import math
import os
import re
import subprocess
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in __import__("sys").path:
    __import__("sys").path.insert(0, str(ROOT))
from scripts.music_lyric_video_pipeline import safe_audio_asset

BASE = ROOT / "production" / "music_lyric_videos"
MANIFEST = BASE / "weekly_manifest.json"
OUTPUT = BASE / "assets" / "gemini_lyrics"
ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
CHUNK_SECONDS = 36.0
OVERLAP_SECONDS = 2.0
MIN_CONFIDENCE = 0.80


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def lrc_time(seconds: float) -> str:
    return f"[{int(seconds // 60):02d}:{seconds % 60:05.2f}]"


def srt_time(seconds: float) -> str:
    ms = round(seconds * 1000)
    hours, ms = divmod(ms, 3_600_000)
    minutes, ms = divmod(ms, 60_000)
    seconds, ms = divmod(ms, 1000)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d},{ms:03d}"


def probe(path: Path) -> float:
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,codec_name",
         "-of", "json", str(path)], capture_output=True, text=True, check=True, timeout=30
    )
    data = json.loads(result.stdout)
    streams = [s for s in data.get("streams", []) if s.get("codec_type") == "audio"]
    duration = float(data.get("format", {}).get("duration") or 0)
    if len(streams) != 1 or streams[0].get("codec_name") != "mp3" or not 120 <= duration <= 600:
        raise ValueError("Audio must be one MP3 stream with duration between 120 and 600 seconds.")
    return duration


def gemini_transcribe(wav: Path, entry: dict, segment_seconds: float, offset: float,
                      chunk: int, chunks: int) -> tuple[dict, dict]:
    key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not key:
        raise RuntimeError("GEMINI_SECRET_MISSING: GitHub Actions must provide GEMINI_API_KEY or GOOGLE_API_KEY.")
    if wav.stat().st_size > 19 * 1024 * 1024:
        raise RuntimeError("Gemini audio segment exceeds the inline request size limit.")
    model = os.getenv("AION_GEMINI_AUDIO_MODEL") or os.getenv("AION_GEMINI_MODEL") or "gemini-3.5-flash-lite"
    prompt = f"""Transcribe the actual vocals heard in this audio segment for a lyric-video subtitle file.
Track: {entry.get('artist')} — {entry.get('title')} ({entry.get('territory')} rank {entry.get('rank')}).
This is segment {chunk}/{chunks}, duration {segment_seconds:.3f} seconds, full-track offset {offset:.3f} seconds.
Return only words that are clearly audible in this recording. Do not use outside lyrics, guess missing words,
paraphrase, or invent lines. Preserve the original language, repetitions, and audible ad-libs.
Omit instrumental passages. If words are uncertain, place them in uncertain_cues and do not guess.
Use actual vocal onset/end timestamps relative to this segment; do not space cues evenly.
Return only JSON:
{{"language":"language name or unknown",
"cues":[{{"start_seconds":0.0,"end_seconds":2.4,"text":"exact audible words","confidence":0.95}}],
"uncertain_cues":[{{"start_seconds":1.0,"text":"uncertain phrase","reason":"...}}],
"coverage_notes":"what vocals or instrumental passage this segment contains"}}
All times must be between 0 and {segment_seconds:.3f}. No markdown."""
    payload = {"contents":[{"parts":[{"text":prompt},{"inline_data":{"mime_type":"audio/wav","data":base64.b64encode(wav.read_bytes()).decode("ascii")}}]}],
               "generationConfig":{"temperature":0.1,"responseMimeType":"application/json"}}
    request = urllib.request.Request(
        ENDPOINT.format(model=model) + "?key=" + urllib.parse.quote(key),
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type":"application/json"}, method="POST")
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=240) as response:
                body = json.loads(response.read().decode("utf-8"))
                receipt = {"provider":"google_genai","model":model,"http_status":getattr(response,"status",200),
                           "request_id":response.headers.get("x-goog-request-id"),
                           "generated_at":datetime.now(timezone.utc).isoformat()}
            break
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            if exc.code not in {500, 502, 503, 504} or attempt == 3:
                raise RuntimeError(f"Gemini audio transcription failed HTTP {exc.code}: {detail[:1000]}") from exc
            delay = 5 * (2 ** attempt)
            print(f"Gemini transient HTTP {exc.code}; retry {attempt + 1}/3 after {delay}s.", flush=True)
            time.sleep(delay)
    else:
        raise RuntimeError("Gemini audio transcription exhausted transient retries.")
    parts = body.get("candidates", [{}])[0].get("content", {}).get("parts", [])
    raw = "\n".join(p.get("text","") for p in parts if p.get("text"))
    if not raw:
        raise RuntimeError("Gemini returned an empty audio transcription.")
    result = json.loads(raw)
    if not isinstance(result, dict) or not isinstance(result.get("cues"), list):
        raise RuntimeError("Gemini response does not contain a cues array.")
    receipt["response_sha256"] = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return result, receipt


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--territory", required=True, choices=("global","philippines"))
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--rank", type=int)
    group.add_argument("--next", action="store_true")
    args = parser.parse_args()
    if args.rank is not None and not 1 <= args.rank <= 10:
        parser.error("--rank must be between 1 and 10.")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    entries = sorted((e for e in manifest.get("entries",[]) if e.get("territory")==args.territory),
                     key=lambda e:int(e.get("rank",999)))
    if args.next:
        entry = next((e for e in entries if (e.get("lyric_alignment") or {}).get("method") != "gemini_audio_transcription_alignment"), None)
        if entry is None:
            print(json.dumps({"status":"ALL_TRACKS_HAVE_GEMINI_LYRIC_PACKAGES","territory":args.territory}))
            return 0
    else:
        entry = next((e for e in entries if int(e.get("rank",0))==args.rank), None)
    if entry is None:
        raise SystemExit("Manifest entry not found.")
    audio = safe_audio_asset(entry.get("audio_file"))
    audio_hash = digest(audio)
    if str(entry.get("audio_sha256") or "").lower() != audio_hash:
        raise SystemExit("MP3_SHA256_MISMATCH: refusing to align against a different recording.")
    duration = probe(audio)
    chunk_count = math.ceil(duration / CHUNK_SECONDS)
    cues, receipts, coverage = [], [], []
    language = "unknown"
    with tempfile.TemporaryDirectory(prefix="aion_gemini_transcribe_") as temp:
        tmp = Path(temp)
        for number in range(1, chunk_count + 1):
            core_start = (number - 1) * CHUNK_SECONDS
            core_end = min(duration, number * CHUNK_SECONDS)
            start = max(0.0, core_start - OVERLAP_SECONDS)
            end = min(duration, core_end + OVERLAP_SECONDS)
            length = end - start
            wav = tmp / f"segment_{number:02d}.wav"
            subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-ss",f"{start:.3f}","-i",str(audio),
                            "-t",f"{length:.3f}","-vn","-ac","1","-ar","16000","-c:a","pcm_s16le","-f","wav",str(wav)],
                           capture_output=True,text=True,check=True,timeout=120)
            response, receipt = gemini_transcribe(wav,entry,length,start,number,chunk_count)
            receipts.append(receipt)
            language = response.get("language") or language
            notes = str(response.get("coverage_notes") or "")
            coverage.append({"chunk":number,"notes":notes})
            if not notes.strip():
                raise SystemExit(f"MISSING_COVERAGE_NOTES: chunk {number}.")
            if response.get("uncertain_cues"):
                raise SystemExit(f"LOW_CONFIDENCE_TRANSCRIPTION: chunk {number} contains uncertain words; no package approved.")
            if not response["cues"] and not any(tag in notes.casefold() for tag in ("instrumental","no vocals","no vocal","no singing")):
                raise SystemExit(f"EMPTY_TRANSCRIPTION_UNEXPLAINED: chunk {number}.")
            for cue_no, cue in enumerate(response["cues"],1):
                if not isinstance(cue,dict):
                    raise SystemExit(f"INVALID_CUE: chunk {number}, cue {cue_no}.")
                try:
                    local_start=float(cue.get("start_seconds")); local_end=float(cue.get("end_seconds"))
                    confidence=float(cue.get("confidence",0)); words=str(cue.get("text") or "").strip()
                except (TypeError,ValueError) as exc:
                    raise SystemExit(f"INVALID_CUE_FIELDS: chunk {number}, cue {cue_no}.") from exc
                if not words or not math.isfinite(local_start) or not math.isfinite(local_end) or local_start < 0 or local_end <= local_start or local_end > length + 0.05:
                    raise SystemExit(f"INVALID_CUE_TIMING_OR_TEXT: chunk {number}, cue {cue_no}.")
                if not MIN_CONFIDENCE <= confidence <= 1:
                    raise SystemExit(f"LOW_CONFIDENCE_CUE: chunk {number}, cue {cue_no}.")
                abs_start, abs_end = start + local_start, min(duration,start + local_end)
                midpoint=(abs_start+abs_end)/2
                if midpoint >= core_start and (midpoint < core_end or number == chunk_count):
                    cues.append({"start_seconds":abs_start,"end_seconds":abs_end,"text":words,"confidence":confidence})
    cues.sort(key=lambda x:(x["start_seconds"],x["end_seconds"]))
    normalized=[]; prior_end=-1.0
    for index,cue in enumerate(cues,1):
        start,end=cue["start_seconds"],cue["end_seconds"]
        if start < prior_end - 0.15 or end <= start or end > duration + 0.05 or end-start > 12:
            raise SystemExit(f"INVALID_MERGED_TIMING: cue {index}.")
        normalized.append({"index":index,"start_seconds":round(start,3),"end_seconds":round(min(end,duration),3),
                           "text":cue["text"],"confidence":cue["confidence"]})
        prior_end=end
    if not normalized:
        raise SystemExit("EMPTY_FULL_TRACK_TRANSCRIPTION: no vocal cues were returned.")
    OUTPUT.mkdir(parents=True,exist_ok=True)
    slug=re.sub(r"[^A-Za-z0-9]+","_",str(entry.get("title","track"))).strip("_")
    stem=f"{args.territory}_{int(entry['rank']):02d}_{slug}_audio_transcribed"
    lrc=OUTPUT/f"{stem}.lrc"; srt=OUTPUT/f"{stem}.srt"; text_path=OUTPUT/f"{stem}.lyrics.txt"; evidence_path=OUTPUT/f"{stem}.alignment.json"
    if any(p.exists() for p in (lrc,srt,text_path,evidence_path)):
        raise SystemExit("OUTPUT_EXISTS: refusing to overwrite an existing transcription package.")
    lrc.write_text("\n".join(lrc_time(c["start_seconds"])+c["text"] for c in normalized)+"\n",encoding="utf-8")
    srt.write_text("\n\n".join(f"{c['index']}\n{srt_time(c['start_seconds'])} --> {srt_time(c['end_seconds'])}\n{c['text']}" for c in normalized)+"\n",encoding="utf-8")
    text_path.write_text("\n".join(c["text"] for c in normalized)+"\n",encoding="utf-8")
    created=datetime.now(timezone.utc).isoformat()
    evidence={"status":"UNVERIFIED","provider":"google_genai","model":receipts[0]["model"],"generated_at":created,
              "request_receipts":receipts,"track":{k:entry.get(k) for k in ("territory","rank","artist","title","chart_week")},
              "audio_sha256":audio_hash,"audio_duration_seconds":duration,"aligned_lyrics_file":str(text_path.relative_to(ROOT)),
              "aligned_lyrics_sha256":digest(text_path),"lyrics_lrc_file":str(lrc.relative_to(ROOT)),"lyrics_sha256":digest(lrc),
              "lyrics_srt_file":str(srt.relative_to(ROOT)),"srt_sha256":digest(srt),"language":language,"coverage":coverage,
              "cues":normalized,"transcription_basis":"direct Gemini transcription of supplied MP3 audio",
              "verification_state":"AWAITING_OWNER_FULL_TRACK_LISTENING_REVIEW"}
    evidence_path.write_text(json.dumps(evidence,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    entry["lyrics_file"]=str(lrc.relative_to(ROOT)); entry["srt_file"]=str(srt.relative_to(ROOT))
    entry["aligned_lyrics_text_file"]=str(text_path.relative_to(ROOT))
    entry["lyric_alignment"]={"status":"UNVERIFIED","method":"gemini_audio_transcription_alignment","provider":"google_genai",
                              "model":receipts[0]["model"],"audio_sha256":audio_hash,"lyrics_sha256":digest(lrc),
                              "srt_sha256":digest(srt),"evidence_file":str(evidence_path.relative_to(ROOT)),
                              "awaiting":["owner_listening_review"]}
    MANIFEST.write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(json.dumps({"status":"GEMINI_AUDIO_TRANSCRIPTION_CREATED_UNVERIFIED","territory":args.territory,"rank":entry["rank"],
                      "cues":len(normalized),"audio_sha256":audio_hash,"lrc":entry["lyrics_file"],"srt":entry["srt_file"],
                      "evidence":entry["lyric_alignment"]["evidence_file"]},indent=2,ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
