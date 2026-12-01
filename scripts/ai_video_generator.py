#!/usr/bin/env python3
"""Free, self-hosted ComfyUI video generation adapter for AION.

Uses ComfyUI's documented HTTP API and an exported API-format workflow. No paid
video API is called. The operator supplies the ComfyUI server and model workflow.
"""
from __future__ import annotations

import argparse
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


def download_outputs(server: str, outputs: dict, output_dir: Path):
    output_dir.mkdir(parents=True, exist_ok=True)
    saved = []
    for node_id, node_output in outputs.items():
        for key in (*VIDEO_KEYS, IMAGE_KEY):
            for item in node_output.get(key, []) or []:
                filename = str(item.get("filename", ""))
                if not filename or Path(filename).name != filename:
                    raise RuntimeError("ComfyUI returned an unsafe output filename.")
                query = urllib.parse.urlencode({
                    "filename": filename,
                    "subfolder": item.get("subfolder", ""),
                    "type": item.get("type", "output"),
                })
                raw = _request(server + "/view?" + query, timeout=180)
                target = output_dir / filename
                target.write_bytes(raw)
                if target.stat().st_size == 0:
                    raise RuntimeError(f"ComfyUI returned an empty output: {filename}")
                saved.append({
                    "node_id": str(node_id),
                    "kind": key,
                    "path": str(target),
                    "bytes": target.stat().st_size,
                })
    if not any(item["kind"] in VIDEO_KEYS for item in saved):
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
    saved = download_outputs(server, outputs, Path(args.output_dir))
    report = {
        "status": "VIDEO_GENERATED",
        "backend": "ComfyUI self-hosted open-source models",
        "prompt_id": prompt_id,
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
    parser.add_argument("--timeout", type=int, default=1800)
    parser.add_argument("--poll", type=float, default=3.0)
    args = parser.parse_args()
    if args.timeout < 30 or args.poll <= 0:
        parser.error("--timeout must be >=30 and --poll must be >0")
    return run(args)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"AION_VIDEO_GENERATION_BLOCKED: {type(exc).__name__}: {exc}", file=sys.stderr)
        raise SystemExit(1)
