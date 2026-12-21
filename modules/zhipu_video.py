"""Zhipu BigModel CogVideoX-Flash asynchronous video generation adapter.

Uses the provider's documented video-generation and async-result endpoints.
No local slideshow fallback is permitted: failures are surfaced to the episode gate.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

BASE_URL = "https://open.bigmodel.cn/api/paas/v4"
GENERATE_URL = BASE_URL + "/videos/generations"


def _request(url: str, api_key: str, payload: dict | None = None, timeout: int = 90) -> dict:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {"Authorization": "Bearer " + api_key, "Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, headers=headers, method="GET" if data is None else "POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read()
    except urllib.error.HTTPError as error:
        detail = error.read(3000).decode("utf-8", "replace")
        raise RuntimeError(f"Zhipu video API HTTP {error.code}: {detail}") from error
    except (TimeoutError, urllib.error.URLError) as error:
        raise RuntimeError(f"Zhipu video API network failure: {error}") from error
    try:
        result = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as error:
        raise RuntimeError("Zhipu video API returned invalid JSON.") from error
    if not isinstance(result, dict):
        raise RuntimeError("Zhipu video API returned a non-object response.")
    if result.get("error"):
        raise RuntimeError("Zhipu video API error: " + json.dumps(result["error"], ensure_ascii=False)[:1800])
    return result


def _probe(path: Path) -> dict:
    if not shutil.which("ffprobe"):
        raise RuntimeError("ffprobe is required to verify generated AI footage.")
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration,size",
         "-show_entries", "stream=codec_type,codec_name,width,height", "-of", "json", str(path)],
        capture_output=True, text=True,
    )
    if result.returncode:
        raise RuntimeError("Generated video failed ffprobe: " + result.stderr[-1200:])
    data = json.loads(result.stdout)
    video = next((item for item in data.get("streams", []) if item.get("codec_type") == "video"), None)
    if not video:
        raise RuntimeError("Generated media contains no video stream.")
    duration = float(data.get("format", {}).get("duration") or 0)
    if duration < 4.5:
        raise RuntimeError(f"Generated clip is unexpectedly short ({duration:.2f}s).")
    return {"duration_seconds": round(duration, 3), "video_stream": video}


def generate_clip(
    prompt: str,
    output_path: str | Path,
    api_key: str | None = None,
    duration: int = 10,
    size: str = "1280x720",
    fps: int = 30,
    timeout_seconds: int = 2400,
) -> dict:
    """Generate and verify one clip. The provider currently accepts 5- or 10-second jobs."""
    key = (api_key or os.getenv("ZHIPU_API_KEY", "")).strip()
    if not key:
        raise RuntimeError("ZHIPU_API_KEY is missing; CogVideoX-Flash was not called.")
    prompt = " ".join(str(prompt).split())
    if not prompt:
        raise ValueError("Video prompt cannot be empty.")
    if len(prompt) > 512:
        prompt = prompt[:512].rsplit(" ", 1)[0]
    if duration not in (5, 10):
        raise ValueError("CogVideoX-Flash duration must be 5 or 10 seconds.")
    if size not in {"1280x720", "720x1280", "1024x1024"}:
        raise ValueError("Unsupported CogVideoX output size.")
    if fps not in (30, 60):
        raise ValueError("CogVideoX FPS must be 30 or 60.")

    request_id = "aion-" + uuid.uuid4().hex
    submitted = _request(GENERATE_URL, key, {
        "model": "cogvideox-flash",
        "prompt": prompt,
        "duration": duration,
        "size": size,
        "fps": fps,
        "request_id": request_id,
    })
    task_id = str(submitted.get("id") or "").strip()
    if not task_id:
        raise RuntimeError("CogVideoX-Flash submission returned no task ID: " + json.dumps(submitted)[:1200])

    deadline = time.monotonic() + timeout_seconds
    poll_interval = max(5, int(os.getenv("ZHIPU_VIDEO_POLL_SECONDS", "10")))
    final = submitted
    while time.monotonic() < deadline:
        status = str(final.get("task_status") or "").upper()
        if status in {"SUCCESS", "SUCCEEDED"}:
            break
        if status in {"FAIL", "FAILED", "TERMINATED"}:
            raise RuntimeError("CogVideoX-Flash task failed: " + json.dumps(final, ensure_ascii=False)[:1800])
        time.sleep(poll_interval)
        final = _request(BASE_URL + "/async-result/" + task_id, key, timeout=90)
    else:
        raise TimeoutError(f"CogVideoX-Flash task {task_id} did not finish within {timeout_seconds}s.")

    results = final.get("video_result") or []
    video_url = str(results[0].get("url") or "").strip() if results and isinstance(results[0], dict) else ""
    if not video_url.startswith("https://"):
        raise RuntimeError("CogVideoX-Flash completed without a valid HTTPS video_result URL.")

    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(video_url, headers={"User-Agent": "AION-Agent/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            content = response.read()
    except Exception as error:
        raise RuntimeError(f"Could not download CogVideoX result: {error}") from error
    if len(content) < 50_000:
        raise RuntimeError(f"CogVideoX result is too small to be a valid scene ({len(content)} bytes).")
    destination.write_bytes(content)
    probe = _probe(destination)
    digest = hashlib.sha256(content).hexdigest()
    return {
        "provider": "Zhipu AI",
        "model": "cogvideox-flash",
        "endpoint": GENERATE_URL,
        "task_id": task_id,
        "request_id": request_id,
        "task_status": str(final.get("task_status") or "SUCCESS"),
        "prompt": prompt,
        "requested_duration_seconds": duration,
        "size": size,
        "fps": fps,
        "output_file": str(destination),
        "bytes": len(content),
        "sha256": digest,
        **probe,
    }
