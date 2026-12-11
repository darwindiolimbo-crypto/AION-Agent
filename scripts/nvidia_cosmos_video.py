#!/usr/bin/env python3
"""Generate one real video scene with NVIDIA's hosted Cosmos3-Nano API.

This adapter deliberately uses the published NVIDIA API Catalog endpoint only.
It never substitutes another provider and never treats a text response as a video.
"""
from __future__ import annotations

import argparse
import base64
import binascii
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ENDPOINT = os.environ.get("NVIDIA_COSMOS_ENDPOINT", "").strip() or "https://ai.api.nvidia.com/v1/cosmos/nvidia/cosmos3-nano"
MAX_PROMPT = 20_000


def fail(message: str, code: int = 1) -> None:
    print(f"ERROR: {message}", file=sys.stderr)
    raise SystemExit(code)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prompt", required=True, help="Scene prompt sent to Cosmos3-Nano")
    parser.add_argument("--output", required=True, help="Destination MP4 path")
    parser.add_argument("--resolution", choices=("256_16_9", "480_16_9", "720_16_9"), default="480_16_9")
    parser.add_argument("--frames", type=int, default=25, help="Frame count; NVIDIA documents 25 as the minimum")
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--steps", type=int, default=35)
    parser.add_argument("--guidance-scale", type=float, default=6.0)
    parser.add_argument("--flow-shift", type=float, default=10.0)
    parser.add_argument("--timeout", type=int, default=900)
    return parser.parse_args()


def get_nvidia_api_key() -> str:
    """Extract one NVIDIA API token from the configured secret.

    This tolerates a secret value that accidentally contains a pasted curl
    command, while ensuring that only the nvapi token is sent as the bearer
    credential. It never prints or persists the secret value.
    """
    raw = os.environ.get("NVIDIA_API_KEY", "").strip()
    if not raw:
        fail("NVIDIA_API_KEY is not configured in the job environment.")

    matches = re.findall(r"(?<![A-Za-z0-9_-])nvapi-[A-Za-z0-9_-]{20,}(?![A-Za-z0-9_-])", raw)
    unique = list(dict.fromkeys(matches))
    if len(unique) != 1:
        fail(
            "NVIDIA_API_KEY must contain exactly one recognizable nvapi- token. "
            "No request was sent; update the GitHub Actions secret with one NVIDIA API key."
        )
    return unique[0]


def main() -> None:
    args = parse_args()
    api_key = get_nvidia_api_key()
    prompt = args.prompt.strip()
    if not prompt or len(prompt) > MAX_PROMPT:
        fail(f"Prompt must contain 1-{MAX_PROMPT} characters.")
    tier_max = {"256_16_9": 397, "480_16_9": 297, "720_16_9": 197}[args.resolution]
    if args.frames < 25 or args.frames > tier_max:
        fail(f"Frame count for {args.resolution} must be between 25 and {tier_max}, per NVIDIA model limits.")
    if not 1 <= args.fps <= 60:
        fail("FPS must be between 1 and 60.")
    if not 1 <= args.steps <= 100:
        fail("Inference steps must be between 1 and 100.")

    payload = {
        "model_mode": "text2video",
        "prompt": prompt,
        "num_inference_steps": args.steps,
        "guidance_scale": args.guidance_scale,
        "flow_shift": args.flow_shift,
        "fps": args.fps,
        "resolution": args.resolution,
        "num_frames": args.frames,
    }
    request = urllib.request.Request(
        ENDPOINT,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    print(f"Calling NVIDIA Cosmos3-Nano endpoint: {ENDPOINT}")
    try:
        with urllib.request.urlopen(request, timeout=args.timeout) as response:
            status = response.status
            raw = response.read()
    except urllib.error.HTTPError as exc:
        body = exc.read(4000).decode("utf-8", errors="replace")
        if exc.code == 404:
            fail(
                "NVIDIA returned HTTP 404 for the documented Cosmos3-Nano route. "
                "The request reached the documented route, but NVIDIA returned a plain-text 404. This is consistent "
                "with missing Public API Endpoints permission or Cosmos3-Nano model provisioning for this "
                "NVIDIA organization. Verify the account entitlement with NVIDIA Build support, or set "
                "NVIDIA_COSMOS_ENDPOINT to the exact endpoint URL supplied by NVIDIA for a provisioned deployment. "
                "The request schema and key are not treated as proven faulty by this response; no provider fallback was attempted. "
                f"Response: {body}"
            )
        if exc.code in (401, 403):
            fail(f"NVIDIA authentication/authorization failed (HTTP {exc.code}); verify key validity and model access. {body}")
        if exc.code == 429:
            fail(f"NVIDIA rate limit/quota reached (HTTP 429). Retry only after the published limit resets. {body}")
        fail(f"NVIDIA API returned HTTP {exc.code}: {body}")
    except (TimeoutError, urllib.error.URLError) as exc:
        fail(f"NVIDIA API connection failed or timed out: {exc}")

    if status != 200:
        fail(f"Unexpected NVIDIA HTTP status: {status}")
    try:
        result = json.loads(raw)
    except json.JSONDecodeError as exc:
        fail(f"NVIDIA returned non-JSON content: {exc}")
    encoded = result.get("b64_video")
    if not isinstance(encoded, str) or not encoded:
        fail("NVIDIA returned no b64_video field; no MP4 was created.")
    try:
        video = base64.b64decode(encoded, validate=True)
    except (ValueError, binascii.Error) as exc:
        fail(f"NVIDIA b64_video was not valid base64: {exc}")
    if len(video) < 1024 or video[4:8] != b"ftyp":
        fail("Decoded response is not a recognizable MP4 (missing ISO BMFF ftyp signature).")

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(video)
    digest = hashlib.sha256(video).hexdigest()
    receipt = {
        "provider": "NVIDIA",
        "model": "nvidia/cosmos3-nano",
        "endpoint": ENDPOINT,
        "mode": "text2video",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "prompt": prompt,
        "resolution": args.resolution,
        "num_frames": args.frames,
        "fps": args.fps,
        "num_inference_steps": args.steps,
        "output_file": str(output),
        "size_bytes": len(video),
        "sha256": digest,
        "http_status": status,
        "response_media_field": "b64_video",
        "verified_mp4_container_signature": True,
    }
    receipt_path = output.with_suffix(".nvidia-receipt.json")
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "video_created", "output": str(output), "bytes": len(video), "sha256": digest, "receipt": str(receipt_path)}, indent=2))


if __name__ == "__main__":
    main()
