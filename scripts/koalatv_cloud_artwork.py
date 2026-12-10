#!/usr/bin/env python3
"""Generate track-specific Gemini API artwork for KoalaTV chart tracks."""
from __future__ import annotations
import hashlib
import io
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "production" / "music_lyric_videos"
MANIFEST = BASE / "weekly_manifest.json"
ASSETS = BASE / "assets" / "gemini_artwork"

def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", value.casefold()).strip("_")[:48] or "track"


def cloud_inputs_ready(entry: dict) -> list[str]:
    blockers = []
    for field in ("audio_file", "lyrics_text_file", "lyrics_file", "srt_file"):
        value = entry.get(field)
        if not isinstance(value, str) or not value.strip():
            blockers.append(field + "_missing")
            continue
        path = (ROOT / value).resolve()
        try:
            path.relative_to(ROOT)
        except ValueError:
            blockers.append(field + "_not_in_cloud_workspace")
            continue
        if not path.is_file() or path.stat().st_size <= 0:
            blockers.append(field + "_not_available_in_cloud_workspace")
    alignment = entry.get("lyric_alignment") if isinstance(entry.get("lyric_alignment"), dict) else {}
    if alignment.get("status") != "VERIFIED":
        blockers.append("lyric_alignment_not_verified")
    return blockers


def main() -> int:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    entries = manifest.get("entries", [])
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model = os.getenv("AION_IMAGE_MODEL", "imagen-3.0-generate-002").strip()
    ASSETS.mkdir(parents=True, exist_ok=True)
    outcomes = []
    eligible = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        input_blockers = cloud_inputs_ready(entry)
        if input_blockers:
            outcomes.append({
                "track": f"{entry.get('artist')} — {entry.get('title')}",
                "status": "BLOCKED_INPUTS",
                "blockers": input_blockers,
            })
            continue
        eligible.append(entry)
    if eligible and not api_key:
        raise SystemExit("GEMINI_API_KEY is required for cloud artwork generation; no fallback artwork is permitted.")
    if eligible:
        from google import genai
        from google.genai import types
        client = genai.Client(api_key=api_key)
        for entry in eligible:
            identity = f"{entry['territory']}_{entry['rank']:02d}_{slug(entry['artist'])}_{slug(entry['title'])}"
            image_rel = f"production/music_lyric_videos/assets/gemini_artwork/{identity}.jpg"
            evidence_rel = f"production/music_lyric_videos/assets/gemini_artwork/{identity}.evidence.json"
            image_path = ROOT / image_rel
            evidence_path = ROOT / evidence_rel
            if image_path.exists() or evidence_path.exists():
                try:
                    existing = json.loads(evidence_path.read_text(encoding="utf-8"))
                    receipt = existing.get("request_receipt")
                    track = existing.get("track")
                    reusable = (
                        image_path.is_file()
                        and evidence_path.is_file()
                        and existing.get("provider") == "gemini_api"
                        and existing.get("image_path") == image_rel
                        and existing.get("sha256") == sha256(image_path.read_bytes())
                        and isinstance(track, dict)
                        and all(track.get(key) == entry.get(key) for key in ("territory", "rank", "artist", "title", "chart_week"))
                        and isinstance(receipt, dict)
                        and receipt.get("provider") == "google_genai"
                        and receipt.get("http_status") == 200
                        and bool(receipt.get("model"))
                        and bool(receipt.get("generated_at"))
                        and bool(existing.get("prompt"))
                        and bool(existing.get("generated_at"))
                    )
                    if reusable:
                        entry["background_file"] = image_rel
                        entry["background_generation"] = {
                            "status": "GENERATED_AND_VERIFIED", "provider": "gemini_image",
                            "model": receipt["model"], "generated_at": existing["generated_at"],
                            "prompt": existing["prompt"], "visual_relevance": existing.get("visual_relevance"),
                            "response_evidence": evidence_rel, "sha256": existing["sha256"],
                        }
                        outcomes.append({"track": identity, "status": "REUSED_VERIFIED_ARTWORK", "sha256": existing["sha256"]})
                        continue
                except (OSError, ValueError, json.JSONDecodeError):
                    pass
                outcomes.append({
                    "track": identity,
                    "status": "EXISTING_ARTWORK_REQUIRES_REVIEW",
                    "error": "An existing artwork or evidence file is incomplete or fails Gemini provenance/hash/track checks; it was preserved and not overwritten.",
                })
                continue
            prompt = (
                f"Create original, cinematic 16:9 lyric-video background artwork inspired by the broad emotional theme "
                f"of the song {entry['title']} by {entry['artist']}. Make a visually rich, elegant scene, "
                "strong composition with a calm uncluttered center/lower third for readable lyric overlays, "
                "no text, no lettering, no logos, no watermarks, no album-cover imitation, no recognizable "
                "celebrity likenesses, and no copyrighted characters. This is an original visual interpretation."
            )
            try:
                response = client.models.generate_images(
                    model=model, prompt=prompt,
                    config=types.GenerateImagesConfig(number_of_images=1, output_mime_type="image/jpeg", aspect_ratio="16:9"),
                )
                if not getattr(response, "generated_images", None):
                    raise RuntimeError("Gemini image API returned no generated image.")
                raw = response.generated_images[0].image.image_bytes
                if not raw:
                    raise RuntimeError("Gemini image API returned empty image bytes.")
                with Image.open(io.BytesIO(raw)) as image:
                    image.verify()
                with Image.open(io.BytesIO(raw)) as image:
                    image = image.convert("RGB")
                    if image.width < 1280 or image.height < 720 or not 1.6 <= image.width / image.height <= 1.9:
                        raise RuntimeError(f"Generated artwork dimensions are unsuitable: {image.width}x{image.height}")
                    buffer = io.BytesIO()
                    image.save(buffer, format="JPEG", quality=94, optimize=True)
                    image_bytes = buffer.getvalue()
                digest = sha256(image_bytes)
                generated_at = datetime.now(timezone.utc).isoformat()
                receipt = {
                    "provider": "google_genai", "model": model, "http_status": 200,
                    "generated_at": generated_at,
                    "response_id": getattr(response, "response_id", None),
                }
                evidence = {
                    "provider": "gemini_api", "generated_at": generated_at, "prompt": prompt,
                    "visual_relevance": f"Original scene based on the broad theme of {entry['title']} by {entry['artist']}",
                    "image_path": image_rel, "sha256": digest, "track": {
                        key: entry.get(key) for key in ("territory", "rank", "artist", "title", "chart_week")
                    },
                    "request_receipt": receipt,
                }
                image_path.parent.mkdir(parents=True, exist_ok=True)
                image_path.write_bytes(image_bytes)
                evidence_path.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                entry["background_file"] = image_rel
                entry["background_generation"] = {
                    "status": "GENERATED_AND_VERIFIED", "provider": "gemini_image", "model": model,
                    "generated_at": generated_at, "prompt": prompt,
                    "visual_relevance": evidence["visual_relevance"],
                    "response_evidence": evidence_rel, "sha256": digest,
                }
                outcomes.append({"track": identity, "status": "GENERATED_AND_VERIFIED", "sha256": digest})
            except Exception as exc:
                outcomes.append({"track": identity, "status": "GENERATION_FAILED", "error": f"{type(exc).__name__}: {exc}"})
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    completed = sum(x["status"] in {"GENERATED_AND_VERIFIED", "REUSED_VERIFIED_ARTWORK"} for x in outcomes)
    incomplete = len(outcomes) - completed
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "provider": "gemini_api", "model": model,
        "eligible_tracks": len(eligible),
        "generated": sum(x["status"] == "GENERATED_AND_VERIFIED" for x in outcomes),
        "reused": sum(x["status"] == "REUSED_VERIFIED_ARTWORK" for x in outcomes),
        "blocked_inputs": sum(x["status"] == "BLOCKED_INPUTS" for x in outcomes),
        "existing_artwork_requires_review": sum(x["status"] == "EXISTING_ARTWORK_REQUIRES_REVIEW" for x in outcomes),
        "failed": sum(x["status"] == "GENERATION_FAILED" for x in outcomes),
        "status": "ARTWORK_PREPARATION_COMPLETE" if outcomes and incomplete == 0 else "ARTWORK_PREPARATION_INCOMPLETE",
        "outcomes": outcomes,
    }
    report_path = BASE / "LATEST_CLOUD_ARTWORK_RUN.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "ARTWORK_PREPARATION_COMPLETE" else 2


if __name__ == "__main__":
    raise SystemExit(main())
