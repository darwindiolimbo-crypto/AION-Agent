#!/usr/bin/env python3
"""Generate song-specific GIF backgrounds with free Gemini text prompts + ComfyUI.

Gemini is used only for prompt writing. ComfyUI/open-source models produce the
actual animated GIF. No paid image/video API is called by this script.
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
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.ai_video_generator import (  # noqa: E402
    _replace, submit_workflow, wait_for_history, download_outputs,
)
from scripts.koalatv_offline_top10 import select_top10  # noqa: E402
from PIL import Image  # noqa: E402

BASE = ROOT / "production" / "music_lyric_videos"
ASSETS = BASE / "assets"
EVIDENCE = BASE / "background_generation_evidence"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def gemini_prompt(entry: dict, api_key: str, model: str) -> tuple[str, str]:
    facts = {
        "artist": entry.get("artist"),
        "title": entry.get("title"),
        "chart": entry.get("chart"),
        "territory": entry.get("territory"),
        "rank": entry.get("rank"),
        "chart_week": entry.get("chart_week"),
        "chart_source": entry.get("chart_evidence_url") or entry.get("source_url"),
    }
    instruction = (
        "Create a detailed original animated-background prompt for this exact chart song. "
        "Use only verifiable information in the supplied metadata and general knowledge. "
        "Do not invent lyrics, themes, genre, tempo, or artist biography. If meaning is unknown, "
        "base the concept only on safe, non-infringing interpretation of the title and mark "
        "uncertain details as unknown. Return exactly two sections: VISUAL_RELEVANCE and "
        "COMFYUI_PROMPT. The prompt must request a seamless animated 16:9 landscape scene, "
        "minimum 640x360, lyric-safe low-clutter center, no words/text/logos/watermarks, no "
        "album art, no artist likeness, no copyrighted characters, no music-video recreation, "
        "and no copied third-party imagery. Include composition, palette, scene, motion, and "
        "loop transition. This is a prompt only, not a claim that an image or GIF was generated. "
        "Song metadata: " + json.dumps(facts, ensure_ascii=False)
    )
    payload = json.dumps({
        "contents": [{"role": "user", "parts": [{"text": instruction}]}],
        "generationConfig": {"temperature": 0.6, "maxOutputTokens": 1200},
    }).encode("utf-8")
    request = Request(
        "https://generativelanguage.googleapis.com/v1beta/models/"
        + model + ":generateContent",
        data=payload,
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
    )
    with urlopen(request, timeout=90) as response:
        result = json.loads(response.read().decode("utf-8"))
    parts = [
        part.get("text", "")
        for candidate in result.get("candidates", [])
        for part in candidate.get("content", {}).get("parts", [])
        if isinstance(part, dict)
    ]
    answer = "\n".join(parts).strip()
    if "COMFYUI_PROMPT:" not in answer or "VISUAL_RELEVANCE:" not in answer:
        raise RuntimeError("Gemini response did not contain the required prompt sections.")
    visual = answer.split("VISUAL_RELEVANCE:", 1)[1].split("COMFYUI_PROMPT:", 1)[0].strip()
    prompt = answer.split("COMFYUI_PROMPT:", 1)[1].strip()
    if not prompt or not visual:
        raise RuntimeError("Gemini returned an empty visual prompt or relevance explanation.")
    return prompt, visual


def main() -> int:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    server = os.getenv("AION_COMFYUI_URL", "").strip().rstrip("/")
    model = os.getenv("AION_GEMINI_FREE_MODEL", "gemini-2.5-flash").strip()
    comfy_model = os.getenv("AION_COMFYUI_MODEL_ID", "").strip()
    workflow_b64 = os.getenv("AION_COMFYUI_WORKFLOW_JSON_B64", "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is missing; free Gemini text prompting cannot run.")
    if not server.startswith(("http://", "https://")):
        raise RuntimeError("AION_COMFYUI_URL is missing; configure a reachable free/self-hosted ComfyUI server.")
    if not comfy_model:
        raise RuntimeError("AION_COMFYUI_MODEL_ID is missing; record the exact installed open model.")
    if not workflow_b64:
        raise RuntimeError("AION_COMFYUI_WORKFLOW_JSON_B64 is missing; provide a ComfyUI API-format workflow.")
    workflow = json.loads(base64.b64decode(workflow_b64).decode("utf-8"))
    if not isinstance(workflow, dict) or "{{PROMPT}}" not in json.dumps(workflow):
        raise RuntimeError("ComfyUI workflow must be an API-format object containing {{PROMPT}}.")
    negative = (
        "text, letters, typography, logo, watermark, album cover, artist likeness, "
        "copyrighted character, copied music video, flicker, flashing, low resolution"
    )
    if "{{NEGATIVE_PROMPT}}" not in json.dumps(workflow):
        raise RuntimeError("ComfyUI workflow must contain {{NEGATIVE_PROMPT}} in its negative prompt node.")

    manifest_path = BASE / "weekly_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    entries = select_top10(manifest.get("entries", []), "both")
    ASSETS.mkdir(parents=True, exist_ok=True)
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    failures = []
    generated = 0

    for entry in entries:
        label = "{}-{:02d}-{}".format(
            entry["territory"], int(entry["rank"]),
            re.sub(r"[^a-z0-9]+", "-", entry["title"].lower()).strip("-")[:48],
        )
        try:
            prompt, relevance = gemini_prompt(entry, api_key, model)
            job = _replace(workflow, prompt, negative)
            prompt_id = submit_workflow(server, job, "aion-koalatv-" + label)
            outputs = wait_for_history(server, prompt_id, 1800, 3.0)
            temp_dir = EVIDENCE / (label + "-raw")
            saved = download_outputs(server, outputs, temp_dir)
            gifs = [Path(item["path"]) for item in saved
                    if item["kind"] == "gifs" and Path(item["path"]).suffix.lower() == ".gif"]
            if not gifs:
                raise RuntimeError("ComfyUI finished without a GIF output node; configure an animated GIF output.")
            source = gifs[0]
            target = ASSETS / (label + ".gif")
            target.write_bytes(source.read_bytes())
            with Image.open(target) as image:
                if image.format != "GIF" or image.n_frames < 2:
                    raise RuntimeError("ComfyUI output is not an animated GIF.")
                width, height = image.size
                duration = 0
                for frame in range(image.n_frames):
                    image.seek(frame)
                    image.convert("RGB").load()
                    duration += int(image.info.get("duration", 0))
                frames = image.n_frames
            if width < 640 or height < 360 or not 1.6 <= width / height <= 1.9 or duration < 1000:
                raise RuntimeError("GIF failed minimum size, landscape, or animation-duration checks.")
            evidence_path = EVIDENCE / (label + ".json")
            record = {
                "track": {k: entry.get(k) for k in ("territory", "rank", "artist", "title", "chart_week")},
                "gemini_prompt_provider": "gemini",
                "gemini_prompt_model": model,
                "gemini_prompt": prompt,
                "visual_relevance": relevance,
                "comfyui_prompt_id": prompt_id,
                "comfyui_model_id": comfy_model,
                "gif_path": str(target.relative_to(ROOT)),
                "gif_sha256": sha256(target),
                "frame_count": frames,
                "width": width,
                "height": height,
                "duration_ms": duration,
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "paid_api_used": False,
            }
            evidence_path.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            entry["background_file"] = str(target.relative_to(ROOT))
            entry["background_generation"] = {
                "provider": "comfyui",
                "model": comfy_model,
                "prompt_provider": "gemini",
                "prompt_model": model,
                "generated_at": record["generated_at"],
                "prompt": prompt,
                "visual_relevance": relevance,
                "response_evidence": str(evidence_path.relative_to(ROOT)),
                "frame_count": frames,
                "sha256": record["gif_sha256"],
                "status": "GENERATED_AND_VERIFIED",
            }
            generated += 1
            print("GIF_GENERATED", label, record["gif_sha256"])
        except Exception as exc:
            failures.append({"track": label, "error": "{}: {}".format(type(exc).__name__, exc)})
            print("GIF_BLOCKED", label, str(exc), file=sys.stderr)

    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    report = {
        "status": "GENERATED" if not failures and generated == 20 else "PARTIAL_OR_BLOCKED",
        "generated_count": generated,
        "target_count": 20,
        "failures": failures,
        "paid_api_used": False,
    }
    report_path = BASE / "LATEST_BACKGROUND_GENERATION_RUN.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if generated == 20 and not failures else 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print("KOALATV_BACKGROUND_GENERATION_BLOCKED: {}: {}".format(type(error).__name__, error),
              file=sys.stderr)
        raise SystemExit(2)
