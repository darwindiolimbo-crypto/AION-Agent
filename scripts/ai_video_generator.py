#!/usr/bin/env python3
"""Free, self-hosted ComfyUI video generation adapter for AION.

Uses ComfyUI's documented HTTP API and an exported API-format workflow. No paid
video API is called. The operator supplies the ComfyUI server and model workflow.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

VIDEO_KEYS = ("videos", "gifs")
IMAGE_KEY = "images"


def _replace(value, prompt: str, negative: str):
    if isinstance(value, dict):
        return {k: _replace(v, prompt, negative) for k, v in value.items()}
    if isinstance(value, list):
        return [_replace(v, prompt, negative) for v in value]
    if isinstance(value, str):
        return value.replace("{{PROMPT}}", prompt).replace("{{NEGATIVE_PROMPT}}", negative)
    return value


def _request(url: str, data=None, timeout=60):
    headers = {"Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            return response.read()
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:1000]
        raise RuntimeError(f"ComfyUI HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Cannot reach ComfyUI server: {exc.reason}") from exc


def submit_workflow(server: str, workflow: dict, client_id: str):
    payload = json.dumps({"prompt": workflow, "client_id": client_id}).encode()
    response = json.loads(_request(server + "/prompt", payload).decode("utf-8"))
    prompt_id = response.get("prompt_id")
    if not prompt_id:
        raise RuntimeError("ComfyUI did not return a prompt_id: " + json.dumps(response)[:1000])
    return prompt_id


def wait_for_history(server: str, prompt_id: str, timeout_seconds: int, poll_seconds: float):
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        raw = _request(server + "/history/" + urllib.parse.quote(prompt_id, safe=""))
        history = json.loads(raw.decode("utf-8"))
        record = history.get(prompt_id)
        if record:
            status = record.get("status", {})
            if status.get("status_str") == "error" or status.get("completed") is False and status.get("messages"):
                raise RuntimeError("ComfyUI workflow failed: " + json.dumps(status)[:1500])
            outputs = record.get("outputs")
            if outputs:
                return outputs
        time.sleep(poll_seconds)
    raise TimeoutError(f"ComfyUI job {prompt_id} did not finish within {timeout_seconds}s.")


def validate_animated_gif(raw: bytes, *, expected_ratio=16 / 9, ratio_tolerance=0.04) -> dict:
    """Reject stills, renamed MP4s and wrongly shaped GIF files."""
    if not isinstance(raw, bytes) or not raw.startswith((b"GIF87a", b"GIF89a")):
        raise RuntimeError("ComfyUI output is not a GIF file (invalid GIF signature).")
    try:
        from PIL import Image
        with Image.open(io.BytesIO(raw)) as image:
            if image.format != "GIF":
                raise RuntimeError("ComfyUI output signature and decoded format do not match GIF.")
            frame_count = int(getattr(image, "n_frames", 1))
            width, height = image.size
            if frame_count < 2:
                raise RuntimeError("ComfyUI GIF is not animated; at least two frames are required.")
            if width <= 0 or height <= 0:
                raise RuntimeError("ComfyUI GIF has invalid dimensions.")
            ratio = width / height
            if abs(ratio - expected_ratio) > ratio_tolerance:
                raise RuntimeError(
                    f"ComfyUI GIF must be 16:9; received {width}x{height} ({ratio:.4f})."
                )
            for frame_index in range(frame_count):
                image.seek(frame_index)
                image.convert("RGB").load()
    except ImportError as exc:
        raise RuntimeError("Pillow is required to inspect every ComfyUI GIF frame.") from exc
    except OSError as exc:
        raise RuntimeError(f"ComfyUI GIF failed full-frame decoding: {exc}") from exc
    return {
        "format": "GIF",
        "frame_count": frame_count,
        "width": width,
        "height": height,
        "aspect_ratio": round(ratio, 6),
        "sha256": hashlib.sha256(raw).hexdigest(),
    }


def download_outputs(server: str, outputs: dict, output_dir: Path, *,
                     require_gif=False, track_key=""):
    output_dir.mkdir(parents=True, exist_ok=True)
    candidates = []
    for node_id, node_output in outputs.items():
        for key in (*VIDEO_KEYS, IMAGE_KEY):
            for item in node_output.get(key, []) or []:
                filename = str(item.get("filename", ""))
                if not filename or Path(filename).name != filename:
                    raise RuntimeError("ComfyUI returned an unsafe output filename.")
                if require_gif and Path(filename).suffix.casefold() != ".gif":
                    continue
                candidates.append((node_id, key, item, filename))

    if require_gif and len(candidates) != 1:
        raise RuntimeError(
            "A song-specific ComfyUI workflow must emit exactly one GIF; "
            f"received {len(candidates)} GIF candidates."
        )

    saved = []
    for node_id, key, item, filename in candidates:
        query = urllib.parse.urlencode({
            "filename": filename,
            "subfolder": item.get("subfolder", ""),
            "type": item.get("type", "output"),
        })
        raw = _request(server + "/view?" + query, timeout=180)
        gif_info = validate_animated_gif(raw) if require_gif else None
        safe_track_key = re.sub(r"[^A-Za-z0-9_-]+", "-", track_key).strip("-")
        target_name = f"{safe_track_key}_{filename}" if require_gif else filename
        target = output_dir / target_name
        if target.exists():
            raise RuntimeError(f"Refusing to overwrite an existing ComfyUI output: {target_name}")
        target.write_bytes(raw)
        if target.stat().st_size == 0:
            raise RuntimeError(f"ComfyUI returned an empty output: {filename}")
        saved.append({
            "node_id": str(node_id),
            "kind": key,
            "path": str(target),
            "bytes": target.stat().st_size,
            **(gif_info or {}),
        })
    if require_gif:
        if not saved:
            raise RuntimeError("ComfyUI completed without a valid song-specific animated GIF output.")
    elif not any(item["kind"] in VIDEO_KEYS for item in saved):
        raise RuntimeError("Workflow completed but produced no video/gif output. Configure a video output node.")
    return saved


def run(args):
    server = (args.server or os.getenv("AION_COMFYUI_URL", "")).strip().rstrip("/")
    if not server.startswith(("http://", "https://")):
        raise ValueError("Set --server or AION_COMFYUI_URL to your ComfyUI HTTP endpoint.")
    workflow_path = Path(args.workflow)
    workflow = json.loads(workflow_path.read_text(encoding="utf-8"))
    if not isinstance(workflow, dict) or not workflow:
        raise ValueError("Workflow must be a non-empty ComfyUI API-format JSON object.")
    serialized = json.dumps(workflow)
    if "{{PROMPT}}" not in serialized:
        raise ValueError("Workflow must include {{PROMPT}} in a text-encoder prompt field.")
    if args.negative_prompt and "{{NEGATIVE_PROMPT}}" not in serialized:
        raise ValueError("Add {{NEGATIVE_PROMPT}} to the negative text-encoder field.")
    workflow = _replace(workflow, args.prompt, args.negative_prompt)
    prompt_id = submit_workflow(server, workflow, args.client_id)
    outputs = wait_for_history(server, prompt_id, args.timeout, args.poll)
    saved = download_outputs(
        server,
        outputs,
        Path(args.output_dir),
        require_gif=args.require_gif,
        track_key=args.track_key,
    )
    report = {
        "status": "GIF_GENERATED_AND_VERIFIED" if args.require_gif else "VIDEO_GENERATED",
        "backend": "ComfyUI self-hosted open-source models",
        "prompt_id": prompt_id,
        "track_key": args.track_key or None,
        "prompt_sha256": hashlib.sha256(args.prompt.encode("utf-8")).hexdigest(),
        "outputs": saved,
        "paid_api_used": False,
    }
    report_path = Path(args.output_dir) / "aion_video_generation.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prompt", required=True)
    parser.add_argument("--negative-prompt", default="")
    parser.add_argument("--workflow", required=True, help="ComfyUI API-format workflow JSON")
    parser.add_argument("--server", default="")
    parser.add_argument("--client-id", default="aion-agent")
    parser.add_argument("--output-dir", default="production/ai_video/generated")
    parser.add_argument("--require-gif", action="store_true",
                        help="Require a real multi-frame 16:9 GIF output; reject MP4/stills.")
    parser.add_argument("--track-key", default="",
                        help="Unique territory/rank/title key used to namespace the GIF filename.")
    parser.add_argument("--timeout", type=int, default=1800)
    parser.add_argument("--poll", type=float, default=3.0)
    args = parser.parse_args()
    if args.timeout < 30 or args.poll <= 0:
        parser.error("--timeout must be >=30 and --poll must be >0")
    if args.require_gif and not args.track_key.strip():
        parser.error("--track-key is required with --require-gif")
    return run(args)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"AION_VIDEO_GENERATION_BLOCKED: {type(exc).__name__}: {exc}", file=sys.stderr)
        raise SystemExit(1)
