#!/usr/bin/env python3
"""Generate one genuinely song-specific animated GIF per KoalaTV track via Gemini + ComfyUI.

No procedural/Pillow fallback is permitted. Existing GIFs are never reused.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.koalatv_offline_top10 import select_top10

BASE = ROOT / "production" / "music_lyric_videos"
ASSETS = BASE / "assets" / "song_backgrounds"
EVIDENCE = ASSETS / "evidence"
GEMINI_MODEL = os.environ.get("AION_GEMINI_FREE_MODEL", "gemini-2.5-flash")
NEGATIVE_PROMPT = (
    "generic abstract gradient, repeated stock scene, album cover imitation, "
    "artist likeness, copied music video, copyrighted character, text, logo, watermark, "
    "lyrics, title lettering, unrelated imagery, static frame"
)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def http_json(url: str, payload: dict | None = None, timeout: int = 60) -> dict:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"},
        method="GET" if payload is None else "POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def generate_song_prompt(entry: dict, api_key: str) -> str:
    fields = {
        "chart_artist": entry.get("artist"),
        "chart_track_title": entry.get("title"),
        "chart": entry.get("chart"),
        "territory": entry.get("territory"),
        "rank": entry.get("rank"),
        "chart_week": entry.get("chart_week"),
        "official_chart_source": entry.get("source_url"),
        "verified_genre": entry.get("genre") or entry.get("verified_genre") or "unknown",
        "verified_mood": entry.get("mood") or entry.get("verified_mood") or "unknown",
        "verified_themes": entry.get("themes") or entry.get("verified_themes") or "unknown",
        "verified_tempo": entry.get("tempo") or entry.get("verified_tempo") or "unknown",
    }
    instruction = (
        "Create a highly specific visual direction for ONE original animated lyric-video "
        "background. Use the chart artist/title only to distinguish this track and infer "
        "visual ideas cautiously; do not imitate the artist, album art, existing music video, "
        "or copyrighted characters. Use only verified genre/mood/themes/tempo fields; when "
        "unknown, make a restrained visual interpretation of the title without claiming it "
        "represents actual lyrics. Return ONLY a detailed image/video-generation prompt for "
        "a distinctive 16:9 cinematic scene, 960x540 or larger, seamless animated loop, "
        "clear subject and setting, coherent motion, lyric-safe low-detail centre, no text, "
        "logos, watermarks or people resembling real artists. It must be visibly different "
        "from a generic gradient/orb background and from other songs."
    )
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        + urllib.parse.quote(GEMINI_MODEL, safe="-._")
        + ":generateContent?key=" + urllib.parse.quote(api_key, safe="")
    )
    result = http_json(url, {
        "contents": [{"role": "user", "parts": [{
            "text": instruction + "\n\nVERIFIED TRACK METADATA:\n"
                    + json.dumps(fields, ensure_ascii=False, sort_keys=True)
        }]}],
        "generationConfig": {"temperature": 0.85, "maxOutputTokens": 700},
    })
    parts = result.get("candidates", [{}])[0].get("content", {}).get("parts", [])
    prompt = "\n".join(str(part.get("text", "")) for part in parts).strip()
    if len(prompt) < 80:
        raise RuntimeError("Gemini returned no sufficiently detailed song-specific visual prompt.")
    return prompt


def render_comfyui_gif(prompt: str, workflow_template: dict, comfy_url: str,
                       model_id: str, output_prefix: str) -> tuple[bytes, str]:
    serialized = json.dumps(workflow_template, ensure_ascii=False)
    required = ("{{PROMPT}}", "{{NEGATIVE_PROMPT}}", "{{OUTPUT_PREFIX}}", "{{MODEL_ID}}")
    missing = [marker for marker in required if marker not in serialized]
    if missing:
        raise RuntimeError("ComfyUI API workflow is missing required placeholders: " + ", ".join(missing))
    replacements = {
        "{{PROMPT}}": prompt,
        "{{NEGATIVE_PROMPT}}": NEGATIVE_PROMPT,
        "{{OUTPUT_PREFIX}}": output_prefix,
        "{{MODEL_ID}}": model_id,
    }
    for marker, value in replacements.items():
        escaped = json.dumps(value, ensure_ascii=False)[1:-1]
        serialized = serialized.replace(marker, escaped)
    if any(marker in serialized for marker in required):
        raise RuntimeError("Unresolved ComfyUI workflow placeholders remain.")
    workflow = json.loads(serialized)
    base = comfy_url.rstrip("/")
    queued = http_json(base + "/prompt", {"prompt": workflow}, timeout=90)
    prompt_id = queued.get("prompt_id")
    if not prompt_id:
        raise RuntimeError("ComfyUI did not return a prompt_id: " + json.dumps(queued)[:1000])

    history = None
    for _ in range(240):
        time.sleep(2)
        try:
            result = http_json(base + "/history/" + urllib.parse.quote(str(prompt_id), safe=""), timeout=30)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
            continue
        history = result.get(str(prompt_id))
        if history and history.get("outputs"):
            break
    if not history or not history.get("outputs"):
        raise RuntimeError("ComfyUI generation timed out or returned no output nodes.")

    gif_outputs = []
    for node in history["outputs"].values():
        for key in ("gifs", "images", "videos"):
            for item in node.get(key, []) if isinstance(node, dict) else []:
                filename = str(item.get("filename", ""))
                if filename.lower().endswith(".gif"):
                    gif_outputs.append(item)
    if not gif_outputs:
        raise RuntimeError("ComfyUI workflow produced no GIF file; configure an animated GIF output node.")
    output = gif_outputs[0]
    query = urllib.parse.urlencode({
        "filename": output["filename"],
        "subfolder": output.get("subfolder", ""),
        "type": output.get("type", "output"),
    })
    request = urllib.request.Request(base + "/view?" + query)
    with urllib.request.urlopen(request, timeout=90) as response:
        gif_bytes = response.read()
    if not gif_bytes:
        raise RuntimeError("ComfyUI returned an empty GIF.")
    return gif_bytes, str(prompt_id)


def validate_gif(data: bytes) -> tuple[int, int, int, int]:
    import io
    from PIL import Image
    with Image.open(io.BytesIO(data)) as gif:
        if gif.format != "GIF":
            raise ValueError("ComfyUI output is not an animated GIF.")
        frames, width, height = int(gif.n_frames), *gif.size
        duration_ms = 0
        for index in range(frames):
            gif.seek(index)
            gif.convert("RGB").load()
            duration_ms += int(gif.info.get("duration", 0))
    if frames < 2 or duration_ms < 1000:
        raise ValueError("GIF must contain at least two decoded frames and one second of motion.")
    if width < 640 or height < 360 or not 1.6 <= width / height <= 1.9:
        raise ValueError("GIF must be at least 640x360 and landscape 16:9-safe.")
    return frames, width, height, duration_ms


def main() -> int:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    comfy_url = os.environ.get("AION_COMFYUI_URL", "").strip()
    model_id = os.environ.get("AION_COMFYUI_MODEL_ID", "").strip()
    workflow_b64 = os.environ.get("AION_COMFYUI_WORKFLOW_JSON_B64", "").strip()
    missing = [name for name, value in (
        ("GEMINI_API_KEY", api_key), ("AION_COMFYUI_URL", comfy_url),
        ("AION_COMFYUI_MODEL_ID", model_id),
        ("AION_COMFYUI_WORKFLOW_JSON_B64", workflow_b64),
    ) if not value]
    if missing:
        return write_blocked("FREE_BACKGROUND_GENERATION_NOT_CONFIGURED",
                             "Missing required GitHub secrets/environment: " + ", ".join(missing))
    try:
        workflow_template = json.loads(base64.b64decode(workflow_b64, validate=True))
        if not isinstance(workflow_template, dict):
            raise ValueError("ComfyUI API workflow must be a JSON object.")
    except Exception as exc:
        return write_blocked("INVALID_COMFYUI_WORKFLOW", str(exc))

    manifest_path = BASE / "weekly_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    entries = select_top10(manifest.get("entries", []), "both")
    ASSETS.mkdir(parents=True, exist_ok=True)
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    failures, generated, seen_hashes, seen_prompts = [], 0, {}, set()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")

    for entry in entries:
        # A failed fresh generation must never silently fall back to a previous GIF.
        entry["background_file"] = ""
        entry.pop("background_generation", None)
        label = "{}-{:02d}-{}".format(
            entry["territory"], int(entry["rank"]),
            re.sub(r"[^a-z0-9]+", "-", entry["title"].lower()).strip("-")[:48],
        )
        try:
            prompt = generate_song_prompt(entry, api_key)
            prompt_key = hashlib.sha256(prompt.casefold().encode("utf-8")).hexdigest()
            if prompt_key in seen_prompts:
                raise RuntimeError("Gemini returned a duplicate visual prompt for another song.")
            seen_prompts.add(prompt_key)
            prefix = re.sub(r"[^A-Za-z0-9_-]+", "_", label) + "_" + stamp
            gif_bytes, comfy_prompt_id = render_comfyui_gif(
                prompt, workflow_template, comfy_url, model_id, prefix
            )
            frames, width, height, duration_ms = validate_gif(gif_bytes)
            digest = sha256_bytes(gif_bytes)
            if digest in seen_hashes:
                raise RuntimeError(
                    "ComfyUI returned byte-identical GIF already assigned to "
                    + seen_hashes[digest] + "; duplicate backgrounds are prohibited."
                )
            seen_hashes[digest] = label
            target = ASSETS / (prefix + "_" + digest[:12] + ".gif")
            target.write_bytes(gif_bytes)
            evidence_path = EVIDENCE / (prefix + ".json")
            record = {
                "track": {k: entry.get(k) for k in (
                    "territory", "rank", "artist", "title", "chart", "chart_week"
                )},
                "provider": "comfyui",
                "model": model_id,
                "prompt_provider": "gemini",
                "prompt_model": GEMINI_MODEL,
                "prompt": prompt,
                "visual_relevance": (
                    "Song-specific visual prompt derived from the verified track metadata; "
                    "see prompt and evidence. No chart artwork or artist likeness was copied."
                ),
                "comfyui_prompt_id": comfy_prompt_id,
                "gif_path": str(target.relative_to(ROOT)),
                "sha256": digest,
                "frame_count": frames,
                "width": width,
                "height": height,
                "duration_ms": duration_ms,
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "paid_api_used": False,
            }
            evidence_path.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n",
                                     encoding="utf-8")
            entry["background_file"] = str(target.relative_to(ROOT))
            entry["background_generation"] = {
                "provider": "comfyui",
                "model": model_id,
                "prompt_provider": "gemini",
                "prompt_model": GEMINI_MODEL,
                "generated_at": record["generated_at"],
                "prompt": prompt,
                "visual_relevance": record["visual_relevance"],
                "response_evidence": str(evidence_path.relative_to(ROOT)),
                "frame_count": frames,
                "sha256": digest,
                "status": "GENERATED_AND_VERIFIED",
            }
            generated += 1
            print("SONG_SPECIFIC_GIF_GENERATED", label, digest, comfy_prompt_id)
        except Exception as exc:
            failures.append({"track": label, "error": f"{type(exc).__name__}: {exc}"})
            print("SONG_SPECIFIC_GIF_BLOCKED", label, str(exc))

    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
                             encoding="utf-8")
    report = {
        "status": "GENERATED_AND_UNIQUE" if generated == len(entries) and not failures
                  else "PARTIAL_OR_BLOCKED",
        "provider": "comfyui",
        "prompt_provider": "gemini",
        "generated_count": generated,
        "unique_hash_count": len(seen_hashes),
        "target_count": len(entries),
        "failures": failures,
        "paid_api_used": False,
    }
    (BASE / "LATEST_BACKGROUND_GENERATION_RUN.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if generated == len(entries) and not failures else 2


def write_blocked(status: str, reason: str) -> int:
    BASE.mkdir(parents=True, exist_ok=True)
    report = {
        "status": status, "generated_count": 0, "target_count": 20,
        "failures": [{"error": reason}], "paid_api_used": False,
    }
    (BASE / "LATEST_BACKGROUND_GENERATION_RUN.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, indent=2))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
