#!/usr/bin/env python3
"""Generate the 20 weekly KoalaTV song-specific GIF backgrounds with ComfyUI.

Prompts must be prepared by Gemini and saved with matching evidence in the
weekly manifest. This script never falls back to Pillow/procedural graphics.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.ai_video_generator import (
    _replace,
    download_outputs,
    submit_workflow,
    validate_animated_gif,
    wait_for_history,
)
from scripts.koalatv_offline_top10 import selection_plan

BASE = ROOT / "production" / "music_lyric_videos"
MANIFEST = BASE / "weekly_manifest.json"
ASSETS = BASE / "assets" / "song_backgrounds"
REPORT = BASE / "LATEST_COMFYUI_BACKGROUND_GENERATION_RUN.json"
NEGATIVE_PROMPT = (
    "static image, still frame, text, lyrics, captions, logo, watermark, "
    "album cover, artist likeness, copyrighted character, existing music video frame, "
    "generic stock footage, visualizer-only equalizer, low resolution, distortion, flicker"
)


def utc_stamp() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def track_key(entry: dict) -> str:
    raw = f"{entry.get('territory','unknown')}-{entry.get('rank','0')}-{entry.get('title','track')}"
    return re.sub(r"[^A-Za-z0-9_-]+", "-", raw).strip("-").lower()[:90]


def safe_evidence_path(value: str) -> Path:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("background_prompt_evidence_file is missing.")
    path = (ROOT / value).resolve()
    if ROOT.resolve() not in path.parents or not path.is_file():
        raise ValueError("Gemini prompt evidence must be an existing repository file.")
    return path


def safe_asset_path(value: str, label: str) -> Path:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} is missing from the weekly manifest.")
    path = (ROOT / value).resolve()
    if ROOT.resolve() not in path.parents or not path.is_file() or path.stat().st_size <= 0:
        raise ValueError(f"{label} must be a non-empty file inside the repository.")
    return path


def validate_gemini_prompt(entry: dict) -> tuple[str, Path, dict]:
    prompt = str(entry.get("background_prompt", "")).strip()
    if len(prompt) < 80:
        raise ValueError("Gemini-authored song-specific background_prompt is missing or too short.")
    if str(entry.get("background_prompt_provider", "")).casefold() != "gemini":
        raise ValueError("background_prompt_provider must be gemini.")
    evidence_path = safe_evidence_path(entry.get("background_prompt_evidence_file"))
    audio_path = safe_asset_path(entry.get("audio_file"), "Original vocal audio")
    lyrics_path = safe_asset_path(entry.get("lyrics_file"), "Original lyrics")
    audio_sha256 = hashlib.sha256(audio_path.read_bytes()).hexdigest()
    lyrics_sha256 = hashlib.sha256(lyrics_path.read_bytes()).hexdigest()
    evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
    if not isinstance(evidence, dict):
        raise ValueError("Gemini background prompt evidence must be a JSON object.")
    if str(evidence.get("prompt_provider", evidence.get("provider", ""))).casefold() != "gemini":
        raise ValueError("Prompt evidence does not identify Gemini as the prompt provider.")
    if evidence.get("prompt") != prompt:
        raise ValueError("Manifest background prompt does not match its Gemini evidence file.")
    if str(evidence.get("source_basis", "")).casefold() != "original_vocal_audio_and_lyrics":
        raise ValueError("Gemini prompt must be grounded in the actual original vocal audio and lyrics.")
    if evidence.get("audio_sha256") != audio_sha256:
        raise ValueError("Gemini prompt evidence is not bound to the current original audio SHA-256.")
    if evidence.get("lyrics_sha256") != lyrics_sha256:
        raise ValueError("Gemini prompt evidence is not bound to the current original lyrics SHA-256.")
    for key in ("territory", "rank", "artist", "title", "chart_week"):
        if str(evidence.get(key, "")) != str(entry.get(key, "")):
            raise ValueError(f"Gemini prompt evidence is not bound to this track field: {key}.")
    model = str(evidence.get("model", "")).strip()
    generated_at = str(evidence.get("generated_at", "")).strip()
    if not model or not generated_at:
        raise ValueError("Gemini prompt evidence must include model and generated_at.")
    try:
        parsed_time = datetime.fromisoformat(generated_at.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("Gemini prompt evidence generated_at must be an ISO 8601 timestamp.") from exc
    if parsed_time.tzinfo is None:
        raise ValueError("Gemini prompt evidence generated_at must include a timezone.")
    return prompt, evidence_path, evidence


def load_workflow() -> tuple[dict, str]:
    encoded = os.getenv("AION_COMFYUI_WORKFLOW_JSON_B64", "").strip()
    workflow_file = os.getenv("AION_COMFYUI_WORKFLOW_FILE", "").strip()
    if encoded:
        try:
            raw = base64.b64decode(encoded, validate=True)
            workflow = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError(f"AION_COMFYUI_WORKFLOW_JSON_B64 is invalid: {exc}") from exc
    elif workflow_file:
        path = (ROOT / workflow_file).resolve()
        if ROOT.resolve() not in path.parents or not path.is_file():
            raise ValueError("AION_COMFYUI_WORKFLOW_FILE must point to a repository workflow JSON file.")
        raw = path.read_bytes()
        workflow = json.loads(raw.decode("utf-8"))
    else:
        raise ValueError("Set AION_COMFYUI_WORKFLOW_JSON_B64 or AION_COMFYUI_WORKFLOW_FILE.")
    if not isinstance(workflow, dict) or not workflow:
        raise ValueError("ComfyUI workflow must be a non-empty API-format JSON object.")
    serialized = json.dumps(workflow, ensure_ascii=False)
    if "{{PROMPT}}" not in serialized or "{{NEGATIVE_PROMPT}}" not in serialized:
        raise ValueError("ComfyUI workflow must contain both {{PROMPT}} and {{NEGATIVE_PROMPT}} placeholders.")
    workflow_sha256 = hashlib.sha256(raw).hexdigest()
    return workflow, workflow_sha256


def write_report(report: dict) -> None:
    BASE.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))


def main() -> int:
    base_report = {
        "checked_at": utc_stamp(),
        "provider": "comfyui",
        "prompt_provider": "gemini",
        "paid_api_used": False,
        "comfyui_used": False,
        "target_count": 20,
        "generated_count": 0,
        "verified_count": 0,
        "files_created": [],
        "failures": [],
        "manifest_modified": False,
    }
    server = os.getenv("AION_COMFYUI_URL", "").strip().rstrip("/")
    if not server.startswith(("http://", "https://")):
        base_report.update({
            "status": "BLOCKED_COMFYUI_NOT_CONFIGURED",
            "reason": "AION_COMFYUI_URL must be an authenticated/reachable ComfyUI HTTP endpoint.",
        })
        write_report(base_report)
        return 2

    try:
        workflow_template, workflow_sha256 = load_workflow()
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        base_report.update({"status": "BLOCKED_COMFYUI_WORKFLOW_NOT_CONFIGURED", "reason": str(exc)})
        write_report(base_report)
        return 2

    if not MANIFEST.is_file():
        base_report.update({"status": "BLOCKED_MANIFEST_MISSING", "reason": str(MANIFEST)})
        write_report(base_report)
        return 2
    try:
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        entries = manifest.get("entries", []) if isinstance(manifest, dict) else []
        selected, replacements, selection_blockers = selection_plan(entries, "both")
    except (OSError, json.JSONDecodeError, AttributeError, TypeError, ValueError) as exc:
        base_report.update({"status": "BLOCKED_MANIFEST_INVALID", "reason": str(exc)})
        write_report(base_report)
        return 2

    base_report["deduplication_replacements"] = replacements
    base_report["selection_blockers"] = selection_blockers
    if len(selected) != 20 or selection_blockers:
        base_report.update({
            "status": "BLOCKED_INVALID_TOP20_SELECTION",
            "selected_count": len(selected),
        })
        write_report(base_report)
        return 2

    prompts, prompt_errors, prompt_hashes = {}, [], set()
    for entry in selected:
        key = track_key(entry)
        try:
            prompt_record = validate_gemini_prompt(entry)
            prompt = prompt_record[0]
            prompt_hash = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
            if prompt_hash in prompt_hashes:
                raise ValueError("This song reuses another entry's background prompt; every track needs its own prompt.")
            prompt_hashes.add(prompt_hash)
            prompts[key] = prompt_record
        except Exception as exc:
            prompt_errors.append({
                "track": f"{entry.get('territory')}#{entry.get('rank')} {entry.get('artist')} - {entry.get('title')}",
                "reason": f"{type(exc).__name__}: {exc}",
            })
    if prompt_errors:
        base_report.update({
            "status": "BLOCKED_GEMINI_PROMPTS_MISSING_OR_UNVERIFIED",
            "prompt_errors": prompt_errors,
            "selected_count": len(selected),
        })
        write_report(base_report)
        return 2

    existing_hashes = set()
    for entry in selected:
        generation = entry.get("background_generation")
        if isinstance(generation, dict):
            digest = str(generation.get("sha256", ""))
            if digest:
                existing_hashes.add(digest)

    ASSETS.mkdir(parents=True, exist_ok=True)
    outputs, failures = [], []
    for entry in selected:
        key = track_key(entry)
        prompt, evidence_path, evidence = prompts[key]
        try:
            workflow = _replace(workflow_template, prompt, NEGATIVE_PROMPT)
            prompt_id = submit_workflow(server, workflow, "aion-koalatv-weekly-top20")
            history_outputs = wait_for_history(
                server,
                prompt_id,
                int(os.getenv("AION_COMFYUI_TIMEOUT_SECONDS", "1800")),
                float(os.getenv("AION_COMFYUI_POLL_SECONDS", "3")),
            )
            saved = download_outputs(
                server,
                history_outputs,
                ASSETS,
                require_gif=True,
                track_key=key,
            )
            valid = []
            for output in saved:
                path = Path(output["path"])
                info = validate_animated_gif(path.read_bytes())
                digest = info["sha256"]
                if digest in existing_hashes:
                    raise RuntimeError("GIF bytes duplicate an existing song background; output rejected.")
                existing_hashes.add(digest)
                valid.append({**output, **info})
            if len(valid) != 1:
                raise RuntimeError(f"Exactly one unique GIF is required per track; received {len(valid)}.")
            output = valid[0]
            relative = str(Path(output["path"]).resolve().relative_to(ROOT.resolve()))
            generated_at = utc_stamp()
            entry["background_file"] = relative
            entry["background_prompt_provider"] = "gemini"
            entry["background_generation"] = {
                "status": "GENERATED_AND_VERIFIED",
                "provider": "comfyui",
                "comfyui_model_id": os.getenv("AION_COMFYUI_MODEL_ID") or "not_reported",
                "comfyui_prompt_id": prompt_id,
                "workflow_sha256": workflow_sha256,
                "prompt_provider": "gemini",
                "prompt_model": evidence["model"],
                "prompt_evidence_file": str(evidence_path.resolve().relative_to(ROOT.resolve())),
                "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
                "source_basis": "original_vocal_audio_and_lyrics",
                "audio_sha256": hashlib.sha256((ROOT / entry["audio_file"]).read_bytes()).hexdigest(),
                "lyrics_sha256": hashlib.sha256((ROOT / entry["lyrics_file"]).read_bytes()).hexdigest(),
                "sha256": output["sha256"],
                "frame_count": output["frame_count"],
                "width": output["width"],
                "height": output["height"],
                "aspect_ratio": output["aspect_ratio"],
                "generated_at": generated_at,
                "paid_api_used": False,
            }
            outputs.append({
                "track": key,
                "path": relative,
                "sha256": output["sha256"],
                "frame_count": output["frame_count"],
                "width": output["width"],
                "height": output["height"],
                "comfyui_prompt_id": prompt_id,
            })
            base_report["generated_count"] += 1
            base_report["comfyui_used"] = True
        except Exception as exc:
            failures.append({
                "track": key,
                "reason": f"{type(exc).__name__}: {exc}",
            })

    if base_report["generated_count"]:
        MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        base_report["manifest_modified"] = True
    base_report["files_created"] = outputs
    base_report["failures"] = failures
    base_report["verified_count"] = base_report["generated_count"]
    base_report["status"] = (
        "GENERATED_AND_VERIFIED"
        if base_report["generated_count"] == 20 and not failures
        else "PARTIAL_OR_BLOCKED"
    )
    write_report(base_report)
    return 0 if base_report["status"] == "GENERATED_AND_VERIFIED" else 2


if __name__ == "__main__":
    raise SystemExit(main())
