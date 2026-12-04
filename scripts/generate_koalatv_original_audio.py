#!/usr/bin/env python3
"""Generate original weekly KoalaTV vocals using a self-hosted ACE-Step 1.5 server.

No hosted ACE Music API, paid provider, instrumental fallback, template lyrics,
or synthetic timestamps are permitted. Gemini must first provide original lyrics
and a track-bound music prompt/evidence package.
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import ipaddress
import json
import math
import os
import re
import sys
import urllib.parse
import wave
import io
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from modules.brain.router import request_json
from scripts.koalatv_offline_top10 import selection_plan

BASE = ROOT / "production" / "music_lyric_videos"
MANIFEST = BASE / "weekly_manifest.json"
AUDIO_ROOT = BASE / "assets" / "original_audio"
REPORT = BASE / "LATEST_ORIGINAL_AUDIO_GENERATION_RUN.json"
DEFAULT_MIN_DURATION = 150.0
DEFAULT_MAX_DURATION = 240.0
MAX_LYRICS_CHARS = 12000


def utc_stamp() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def track_key(entry: dict) -> str:
    raw = f"{entry.get('territory','unknown')}-{entry.get('rank','0')}-{entry.get('title','track')}"
    return re.sub(r"[^A-Za-z0-9_-]+", "-", raw).strip("-").lower()[:90]


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def safe_repo_file(value: str, label: str) -> Path:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} is missing from the manifest.")
    path = (ROOT / value).resolve()
    if ROOT.resolve() not in path.parents or not path.is_file() or path.stat().st_size <= 0:
        raise ValueError(f"{label} must be a non-empty file inside the repository.")
    return path


def local_provider_config() -> dict:
    mode = os.getenv("AION_ACE_STEP_MODE", "").strip().casefold()
    server = os.getenv("AION_ACE_STEP_URL", "").strip().rstrip("/")
    model_id = os.getenv("AION_ACE_STEP_MODEL_ID", "").strip()
    license_name = os.getenv("AION_ACE_STEP_MODEL_LICENSE", "").strip()
    license_url = os.getenv("AION_ACE_STEP_MODEL_LICENSE_URL", "").strip()

    if mode != "local":
        raise ValueError("AION_ACE_STEP_MODE must be exactly 'local'; cloud/hosted generation is disabled.")
    parsed = urllib.parse.urlparse(server)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError("AION_ACE_STEP_URL must be the reachable self-hosted ACE-Step / OpenRouter endpoint.")
    hostname = parsed.hostname.casefold()
    if parsed.scheme == "http":
        is_private_endpoint = hostname in {"localhost"} or hostname.endswith(".local")
        try:
            address = ipaddress.ip_address(hostname)
            is_private_endpoint = address.is_private or address.is_loopback
        except ValueError:
            pass
        if not is_private_endpoint:
            raise ValueError("Non-local ACE-Step endpoints must use HTTPS; plain HTTP is allowed only for loopback/private hosts.")
    blocked_hosts = ("acemusic.ai", "acestep.io")
    if any(hostname == host or hostname.endswith("." + host) for host in blocked_hosts):
        raise ValueError("Hosted ACE Music endpoints are blocked; use a self-hosted local ACE-Step 1.5 server.")
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("ACE-Step URL must not embed credentials, query strings or fragments.")
    if not model_id:
        raise ValueError("AION_ACE_STEP_MODEL_ID must explicitly name the locally installed model.")
    if license_name.casefold() != "mit":
        raise ValueError("Only the verified MIT-licensed local ACE-Step model is permitted in this free-first pipeline.")
    if not license_url.startswith("https://github.com/ACE-Music/ACE-Step-1.5/"):
        raise ValueError("License evidence must reference the official ACE-Music/ACE-Step-1.5 repository.")
    return {
        "mode": mode,
        "server_url": server,
        "model_id": model_id,
        "model_license": license_name,
        "model_license_url": license_url,
    }


def validate_track_prompt(entry: dict) -> tuple[str, str, Path, dict]:
    lyrics_path = safe_repo_file(entry.get("lyrics_file"), "Original lyrics file")
    lyrics = lyrics_path.read_text(encoding="utf-8").strip()
    if len(lyrics) < 500 or len(lyrics) > MAX_LYRICS_CHARS:
        raise ValueError("Original lyrics must be 500–12000 characters for a full-length song.")
    if lyrics.count("\n") < 3:
        raise ValueError("Original lyrics must contain structured verse/chorus line breaks.")

    prompt = str(entry.get("music_prompt", "")).strip()
    if len(prompt) < 100:
        raise ValueError("A Gemini-authored, song-specific music_prompt is missing or too short.")
    if str(entry.get("music_prompt_provider", "")).casefold() != "gemini":
        raise ValueError("music_prompt_provider must be gemini.")
    evidence_value = entry.get("music_prompt_evidence_file")
    evidence_path = safe_repo_file(evidence_value, "Gemini music prompt evidence")
    evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
    if not isinstance(evidence, dict):
        raise ValueError("Gemini music prompt evidence must be a JSON object.")
    if str(evidence.get("prompt_provider", evidence.get("provider", ""))).casefold() != "gemini":
        raise ValueError("Music prompt evidence does not identify Gemini as prompt provider.")
    if str(evidence.get("model", "")).strip() == "":
        raise ValueError("Music prompt evidence must include the Gemini model.")
    generated_at = str(evidence.get("generated_at", "")).strip()
    try:
        parsed_time = datetime.fromisoformat(generated_at.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("Gemini music prompt evidence needs an ISO 8601 generated_at timestamp.") from exc
    if parsed_time.tzinfo is None:
        raise ValueError("Gemini music prompt timestamp must include a timezone.")
    if evidence.get("music_prompt", evidence.get("prompt")) != prompt:
        raise ValueError("Manifest music prompt differs from Gemini's evidence file.")
    lyrics_hash = file_sha256(lyrics_path)
    if evidence.get("lyrics_sha256") != lyrics_hash:
        raise ValueError("Gemini prompt evidence is not bound to the current original lyrics SHA-256.")
    for field in ("territory", "rank", "artist", "title", "chart_week"):
        if str(evidence.get(field, "")) != str(entry.get(field, "")):
            raise ValueError(f"Gemini music prompt evidence does not match this track field: {field}.")
    originality = evidence.get("originality_attestation")
    if not isinstance(originality, dict) or originality.get("original_lyrics") is not True:
        raise ValueError("Gemini evidence must explicitly attest original lyrics, not chart/third-party lyrics.")
    return lyrics, prompt, evidence_path, evidence


def extract_wav(response: dict) -> bytes:
    choices = response.get("choices") if isinstance(response, dict) else None
    if not isinstance(choices, list) or len(choices) != 1:
        raise RuntimeError("ACE-Step response must contain exactly one completion choice.")
    message = choices[0].get("message", {}) if isinstance(choices[0], dict) else {}
    audio_items = message.get("audio") if isinstance(message, dict) else None
    if not isinstance(audio_items, list) or len(audio_items) != 1:
        raise RuntimeError("ACE-Step must return exactly one generated audio item.")
    audio_url = audio_items[0].get("audio_url", {}) if isinstance(audio_items[0], dict) else {}
    data_url = audio_url.get("url") if isinstance(audio_url, dict) else None
    if not isinstance(data_url, str) or "," not in data_url:
        raise RuntimeError("ACE-Step response did not include an inline audio data URL.")
    header, encoded = data_url.split(",", 1)
    if header.casefold() not in {
        "data:audio/wav;base64",
        "data:audio/x-wav;base64",
    }:
        raise RuntimeError(f"ACE-Step returned unsupported audio encoding: {header[:80]}. WAV PCM is required.")
    try:
        raw = base64.b64decode(encoded, validate=True)
    except (ValueError, binascii.Error) as exc:
        raise RuntimeError("ACE-Step returned invalid base64 audio bytes.") from exc
    if not raw.startswith(b"RIFF") or raw[8:12] != b"WAVE":
        raise RuntimeError("ACE-Step audio data is not a RIFF/WAVE file.")
    return raw


def inspect_wav(raw: bytes) -> dict:
    try:
        with wave.open(io.BytesIO(raw), "rb") as wav:
            channels = wav.getnchannels()
            sample_rate = wav.getframerate()
            sample_width = wav.getsampwidth()
            frame_count = wav.getnframes()
            compression = wav.getcomptype()
            if compression != "NONE":
                raise RuntimeError("Only uncompressed PCM WAV audio is accepted.")
            if channels not in {1, 2}:
                raise RuntimeError(f"Audio must be mono or stereo, not {channels} channels.")
            if sample_rate < 22050:
                raise RuntimeError(f"Sample rate must be at least 22050 Hz, not {sample_rate}.")
            if sample_width not in {2, 3, 4}:
                raise RuntimeError(f"Only 16/24/32-bit PCM WAV is accepted, not {sample_width * 8}-bit.")
            duration = frame_count / sample_rate if sample_rate else 0
            if duration < DEFAULT_MIN_DURATION or duration > DEFAULT_MAX_DURATION:
                raise RuntimeError(
                    f"Audio duration {duration:.2f}s is outside the required 150–240 seconds."
                )
            raw_audio = wav.readframes(frame_count)
    except (wave.Error, EOFError) as exc:
        raise RuntimeError(f"ACE-Step WAV failed decoding/header validation: {exc}") from exc

    bytes_per_sample = sample_width
    sample_count = frame_count * channels
    expected_bytes = sample_count * bytes_per_sample
    if len(raw_audio) != expected_bytes or sample_count == 0:
        raise RuntimeError("WAV frame count and PCM payload length do not match.")

    full_scale = float((1 << (sample_width * 8 - 1)) - 1)
    sum_squares = 0.0
    sum_samples = 0
    peak = 0
    max_silence_frames = 0
    current_silence_frames = 0

    # Iterate interleaved PCM frames without loading audio libraries or silently
    # resampling/re-encoding the generated source.
    for frame_index in range(frame_count):
        frame_offset = frame_index * channels * bytes_per_sample
        frame_peak = 0
        for channel in range(channels):
            offset = frame_offset + channel * bytes_per_sample
            chunk = raw_audio[offset:offset + bytes_per_sample]
            sample = int.from_bytes(chunk, byteorder="little", signed=True)
            magnitude = abs(sample)
            peak = max(peak, magnitude)
            frame_peak = max(frame_peak, magnitude)
            sum_squares += sample * sample
            sum_samples += 1
        if frame_peak <= full_scale * 0.001:
            current_silence_frames += 1
            max_silence_frames = max(max_silence_frames, current_silence_frames)
        else:
            current_silence_frames = 0

    peak_linear = peak / full_scale
    rms_linear = math.sqrt(sum_squares / max(1, sum_samples)) / full_scale
    # Calculate DC per channel with a separate bounded PCM pass.
    channel_sums = [0] * channels
    for frame_index in range(frame_count):
        frame_offset = frame_index * channels * bytes_per_sample
        for channel in range(channels):
            offset = frame_offset + channel * bytes_per_sample
            channel_sums[channel] += int.from_bytes(
                raw_audio[offset:offset + bytes_per_sample],
                byteorder="little",
                signed=True,
            )
    dc_offset = max(abs(total / frame_count / full_scale) for total in channel_sums)
    peak_dbfs = 20 * math.log10(max(peak_linear, 1e-12))
    rms_dbfs = 20 * math.log10(max(rms_linear, 1e-12))
    max_silence_seconds = max_silence_frames / sample_rate

    failures = []
    if peak_linear > (10 ** (-1.0 / 20)):
        failures.append(f"sample peak {peak_dbfs:.2f} dBFS exceeds -1.0 dBFS")
    if not (-28.0 <= rms_dbfs <= -7.0):
        failures.append(f"RMS {rms_dbfs:.2f} dBFS is outside -28 to -7 dBFS")
    if dc_offset > 0.01:
        failures.append(f"DC offset {dc_offset:.5f} exceeds 0.01")
    if max_silence_seconds >= 2.5:
        failures.append(f"unexplained near-silence run {max_silence_seconds:.2f}s is >= 2.5s")

    return {
        "duration_seconds": round(duration, 3),
        "channels": channels,
        "sample_rate": sample_rate,
        "sample_width_bits": sample_width * 8,
        "sample_peak_dbfs": round(peak_dbfs, 3),
        "rms_dbfs": round(rms_dbfs, 3),
        "dc_offset": round(dc_offset, 6),
        "max_near_silence_seconds": round(max_silence_seconds, 3),
        "technical_checks": "PASSED" if not failures else "FAILED",
        "technical_failures": failures,
        "human_listening_review": "PENDING",
        "distortion_free": None,
        "clipping_free": None,
    }


def build_payload(model_id: str, prompt: str, lyrics: str, language: str,
                  duration: int, seed: int) -> dict:
    payload = {
        "model": model_id,
        "messages": [{"role": "user", "content": prompt}],
        "modalities": ["audio"],
        "stream": False,
        "task_type": "text2music",
        "thinking": True,
        "temperature": 0.85,
        "top_p": 0.9,
        "use_cot_caption": True,
        "use_cot_language": True,
        "use_cot_metas": False,
        "audio_config": {
            "format": "wav",
            "duration": duration,
            "vocal_language": language,
            "instrumental": False,
        },
        "lyrics": lyrics,
    }
    if seed >= 0:
        payload["seed"] = seed
    return payload


def write_report(report: dict) -> None:
    BASE.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))


def main() -> int:
    report = {
        "checked_at": utc_stamp(),
        "status": "BLOCKED",
        "provider": "ACE-Step 1.5 (self-hosted local inference)",
        "provider_mode": "local",
        "paid_api_used": False,
        "target_count": 20,
        "generated_count": 0,
        "technical_checks_passed": 0,
        "technical_checks_failed": 0,
        "human_listening_reviews_pending": 0,
        "files_created": [],
        "failures": [],
        "manifest_modified": False,
    }
    try:
        config = local_provider_config()
    except ValueError as exc:
        report.update({
            "status": "BLOCKED_LOCAL_ACE_STEP_NOT_CONFIGURED",
            "reason": str(exc),
        })
        write_report(report)
        return 2
    report["model_id"] = config["model_id"]
    report["model_license"] = config["model_license"]
    report["model_license_url"] = config["model_license_url"]
    report["server_url_host"] = urllib.parse.urlparse(config["server_url"]).hostname

    try:
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        entries = manifest.get("entries", []) if isinstance(manifest, dict) else []
        selected, replacements, selection_blockers = selection_plan(entries, "both")
    except (OSError, json.JSONDecodeError, AttributeError, TypeError, ValueError) as exc:
        report.update({"status": "BLOCKED_INVALID_MANIFEST", "reason": f"{type(exc).__name__}: {exc}"})
        write_report(report)
        return 2
    report["deduplication_replacements"] = replacements
    report["selection_blockers"] = selection_blockers
    if len(selected) != 20 or selection_blockers:
        report.update({"status": "BLOCKED_TOP20_SELECTION_INVALID", "selected_count": len(selected)})
        write_report(report)
        return 2

    prompts, prompt_errors = {}, []
    for entry in selected:
        key = track_key(entry)
        try:
            prompts[key] = validate_track_prompt(entry)
        except Exception as exc:
            prompt_errors.append({
                "track": f"{entry.get('territory')}#{entry.get('rank')} {entry.get('artist')} - {entry.get('title')}",
                "reason": f"{type(exc).__name__}: {exc}",
            })
    if prompt_errors:
        report.update({
            "status": "BLOCKED_ORIGINAL_LYRICS_OR_GEMINI_PROMPTS_MISSING",
            "prompt_errors": prompt_errors,
            "selected_count": len(selected),
        })
        write_report(report)
        return 2

    AUDIO_ROOT.mkdir(parents=True, exist_ok=True)
    outputs, failures = [], []
    for entry in selected:
        key = track_key(entry)
        lyrics, music_prompt, evidence_path, evidence = prompts[key]
        relative_path = f"production/music_lyric_videos/assets/original_audio/{key}.wav"
        target = ROOT / relative_path

        previous = entry.get("audio_generation")
        expected_lyrics_hash = file_sha256(ROOT / entry["lyrics_file"])
        expected_prompt_hash = hashlib.sha256(music_prompt.encode("utf-8")).hexdigest()
        if target.is_file() and isinstance(previous, dict):
            try:
                existing_raw = target.read_bytes()
                existing_hash = hashlib.sha256(existing_raw).hexdigest()
                provenance_matches = (
                    existing_hash == previous.get("sha256")
                    and previous.get("lyrics_sha256") == expected_lyrics_hash
                    and previous.get("music_prompt_sha256") == expected_prompt_hash
                    and previous.get("model_id") == config["model_id"]
                    and previous.get("mode") == "local"
                    and previous.get("provider") == "ACE-Step 1.5 (self-hosted local inference)"
                )
                if provenance_matches:
                    metrics = inspect_wav(existing_raw)
                    if metrics["technical_checks"] == "PASSED":
                        outputs.append({
                            "track": key, "path": relative_path, "sha256": existing_hash,
                            **metrics, "reused_verified_existing_file": True,
                        })
                        report["generated_count"] += 1
                        report["technical_checks_passed"] += 1
                        report["human_listening_reviews_pending"] += 1
                        continue
            except Exception:
                pass

        if target.exists():
            failures.append({
                "track": key,
                "reason": "Audio output path already exists without a matching verified manifest hash; preserved and not overwritten.",
                "existing_path": relative_path,
            })
            continue

        try:
            duration = int(entry.get("target_duration_seconds", 180))
            if not DEFAULT_MIN_DURATION <= duration <= DEFAULT_MAX_DURATION:
                raise ValueError("target_duration_seconds must be 150–240.")
            language = str(entry.get("vocal_language", "")).strip()
            if not language:
                raise ValueError("vocal_language must be explicitly set for original singing.")
            seed = int(entry.get("audio_seed", -1))
            payload = build_payload(
                config["model_id"], music_prompt, lyrics, language, duration, seed
            )
            headers = {"Content-Type": "application/json", "Accept": "application/json"}
            local_token = os.getenv("AION_ACE_STEP_LOCAL_API_KEY", "").strip()
            if local_token:
                headers["Authorization"] = f"Bearer {local_token}"
            response, request_meta = request_json(
                config["server_url"] + "/v1/chat/completions",
                headers,
                payload,
                retries=0,
                timeout=1200,
            )
            raw = extract_wav(response)
            metrics = inspect_wav(raw)
            target.write_bytes(raw)
            digest = hashlib.sha256(raw).hexdigest()
            generation = {
                "status": (
                    "TECHNICALLY_VERIFIED_PENDING_HUMAN_LISTENING"
                    if metrics["technical_checks"] == "PASSED"
                    else "TECHNICAL_QA_FAILED"
                ),
                "provider": "ACE-Step 1.5 (self-hosted local inference)",
                "mode": "local",
                "model_id": config["model_id"],
                "model_license": config["model_license"],
                "model_license_url": config["model_license_url"],
                "request_id": (
                    request_meta.get("request_id")
                    or response.get("id")
                    or response.get("request_id")
                ),
                "http_status": request_meta.get("http_status"),
                "generated_at": utc_stamp(),
                "duration_requested_seconds": duration,
                "vocal_language": language,
                "lyrics_sha256": expected_lyrics_hash,
                "music_prompt_sha256": expected_prompt_hash,
                "gemini_prompt_evidence_file": str(evidence_path.relative_to(ROOT)),
                "gemini_prompt_model": evidence.get("model"),
                "sha256": digest,
                **metrics,
                "paid_api_used": False,
            }
            outputs.append({
                "track": key,
                "path": relative_path,
                "sha256": digest,
                **metrics,
            })
            entry["audio_file"] = relative_path
            entry["audio_generation"] = generation
            report["generated_count"] += 1
            if metrics["technical_checks"] == "PASSED":
                report["technical_checks_passed"] += 1
                report["human_listening_reviews_pending"] += 1
            else:
                report["technical_checks_failed"] += 1
        except Exception as exc:
            failures.append({
                "track": key,
                "reason": f"{type(exc).__name__}: {exc}",
            })

    if report["generated_count"] or any(
        isinstance(entry.get("audio_generation"), dict) for entry in selected
    ):
        MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        report["manifest_modified"] = True
    report["files_created"] = outputs
    report["failures"] = failures
    report["status"] = (
        "GENERATED_20_PENDING_HUMAN_LISTENING"
        if report["generated_count"] == 20
        and report["technical_checks_failed"] == 0
        and not failures
        else "PARTIAL_OR_BLOCKED"
    )
    write_report(report)
    return 0 if report["status"] == "GENERATED_20_PENDING_HUMAN_LISTENING" else 2


if __name__ == "__main__":
    raise SystemExit(main())
