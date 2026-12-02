#!/usr/bin/env python3
"""Render a validated timeline through the WeVideo Video Creation API.

This is a server-side renderer integration, not browser automation and not a
YouTube publisher. It requires WEVIDEO_API_SECRET and a WeVideo API entitlement.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

API_BASE = "https://www.wevideo.com/api/5/public/videos"


def request(url: str, secret: str, *, payload: dict | None = None, timeout: int = 60):
    headers = {"Accept": "application/json", "Authorization": f"WEVSIMPLE {secret}"}
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST" if data else "GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            raw = response.read()
            if "json" in response.headers.get("Content-Type", "") or raw.lstrip().startswith(b"{"):
                return json.loads(raw.decode("utf-8"))
            return raw
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:1000]
        raise RuntimeError(f"WeVideo API HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"WeVideo API network error: {exc.reason}") from exc


def validate_timeline(path: Path) -> str:
    if not path.is_file() or path.stat().st_size == 0:
        raise ValueError(f"Timeline XML is missing or empty: {path}")
    xml_text = path.read_text(encoding="utf-8")
    if "<!DOCTYPE" in xml_text.upper() or "<!ENTITY" in xml_text.upper():
        raise ValueError("DOCTYPE and ENTITY declarations are not allowed in timeline XML.")
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        raise ValueError(f"Invalid timeline XML: {exc}") from exc
    if root.tag != "timeline":
        raise ValueError("Timeline root element must be <timeline>.")
    layers = root.find("layers")
    if layers is None or not list(layers):
        raise ValueError("Timeline must contain at least one non-empty <layer>.")
    for element in root.iter():
        source = element.attrib.get("src")
        if source:
            parsed = urllib.parse.urlparse(source)
            if parsed.scheme != "https" or not parsed.netloc:
                raise ValueError(f"Every media/font src must be publicly reachable HTTPS; invalid src on <{element.tag}>.")
    return xml_text


def download(url: str, target: Path, timeout: int = 180):
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or not parsed.netloc or parsed.username or parsed.password:
        raise ValueError("WeVideo returned an unsafe download URL.")
    req = urllib.request.Request(url, headers={"User-Agent": "AION-Agent/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            data = response.read()
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"WeVideo media download HTTP {exc.code}") from exc
    if not data:
        raise RuntimeError("WeVideo returned an empty media file.")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    return len(data), hashlib.sha256(data).hexdigest()


def run(args) -> int:
    secret = os.getenv("WEVIDEO_API_SECRET", "").strip()
    if not secret:
        raise RuntimeError("WEVIDEO_API_SECRET is not configured; no WeVideo request was made.")
    if args.timeout < 30 or args.poll <= 0:
        raise ValueError("--timeout must be >=30 and --poll must be >0.")
    xml_text = validate_timeline(Path(args.timeline_xml))
    payload = {
        "version": "1",
        "resolution": args.resolution,
        "fps": args.fps,
        "crf": args.crf,
        "content": xml_text,
    }
    submitted = request(API_BASE, secret, payload=payload)
    job_id = submitted.get("jobId") if isinstance(submitted, dict) else None
    if not job_id:
        raise RuntimeError("WeVideo did not return a jobId: " + json.dumps(submitted)[:1000])

    deadline = time.monotonic() + args.timeout
    status_payload = {}
    while time.monotonic() < deadline:
        status_payload = request(API_BASE + "/" + urllib.parse.quote(str(job_id), safe=""), secret)
        status = status_payload.get("status") if isinstance(status_payload, dict) else None
        if status == "COMPLETED":
            break
        if status == "FAILED":
            raise RuntimeError("WeVideo render failed: " + json.dumps(status_payload.get("errors") or status_payload.get("message"))[:1500])
        if status not in {"PROCESSING", None}:
            raise RuntimeError(f"WeVideo returned unexpected status {status!r}.")
        time.sleep(args.poll)
    else:
        raise TimeoutError(f"WeVideo job {job_id} did not complete within {args.timeout}s.")

    media_url = status_payload.get("url")
    if not media_url:
        raise RuntimeError("WeVideo marked the job COMPLETED but returned no MP4 URL.")
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    mp4_path = output_dir / f"wevideo_{job_id}.mp4"
    byte_count, digest = download(media_url, mp4_path)
    if mp4_path.suffix.lower() != ".mp4" or byte_count < 12 or mp4_path.read_bytes()[4:8] != b"ftyp":
        mp4_path.unlink(missing_ok=True)
        raise RuntimeError("Downloaded output does not have a valid MP4 ftyp signature.")

    thumbnail_path = None
    thumbnail_hash = None
    thumbnail_url = status_payload.get("thumbnailUrl")
    if thumbnail_url:
        thumbnail_path = output_dir / f"wevideo_{job_id}_thumbnail.jpg"
        _, thumbnail_hash = download(thumbnail_url, thumbnail_path)

    receipt = {
        "status": "RENDERED_UNVERIFIED",
        "provider": "WeVideo Video Creation API",
        "job_id": str(job_id),
        "resolution": args.resolution,
        "fps": args.fps,
        "mp4_path": str(mp4_path),
        "mp4_bytes": byte_count,
        "mp4_sha256": digest,
        "thumbnail_path": str(thumbnail_path) if thumbnail_path else None,
        "thumbnail_sha256": thumbnail_hash,
        "technical_qc": "PENDING",
        "full_playback_review": "PENDING",
        "youtube_upload": "NOT_ATTEMPTED",
        "signed_download_urls_saved": False,
    }
    receipt_path = output_dir / f"wevideo_{job_id}_receipt.json"
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2))
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timeline-xml", required=True, help="WeVideo timeline XML with HTTPS media sources")
    parser.add_argument("--output-dir", default="production/wevideo_exports")
    parser.add_argument("--resolution", default="1080p")
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--crf", type=int, default=20)
    parser.add_argument("--timeout", type=int, default=1800)
    parser.add_argument("--poll", type=float, default=5.0)
    args = parser.parse_args()
    if args.fps < 1 or args.fps > 60:
        parser.error("--fps must be between 1 and 60")
    if args.crf < 0 or args.crf > 51:
        parser.error("--crf must be between 0 and 51")
    return run(args)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"AION_WEVVIDEO_BLOCKED: {type(exc).__name__}: {exc}", file=sys.stderr)
        raise SystemExit(1)
