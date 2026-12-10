#!/usr/bin/env python3
"""Download exact HTTPS MP3 source URLs listed in the weekly manifest.

This downloader never scrapes streaming services, searches for songs, or infers
source URLs. It validates transport, file integrity, MP3 codec and full-track
duration. Copyright status is evaluated by YouTube after upload, not pre-classified
by this intake script.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import tempfile
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "production" / "music_lyric_videos"
MANIFEST = BASE / "weekly_manifest.json"
MAX_BYTES = 80 * 1024 * 1024
MIN_BYTES = 100_000
MIN_DURATION_SECONDS = 120.0
MAX_DURATION_SECONDS = 600.0


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def inspect_mp3(path: Path) -> dict:
    probe = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration:stream=codec_type,codec_name,duration",
            "-of", "json", str(path),
        ],
        capture_output=True, text=True, check=True, timeout=30,
    )
    info = json.loads(probe.stdout)
    streams = [
        item for item in info.get("streams", [])
        if item.get("codec_type") == "audio"
    ]
    if len(streams) != 1 or streams[0].get("codec_name") != "mp3":
        raise ValueError("FFprobe did not verify exactly one MP3 audio stream.")
    duration = float(info.get("format", {}).get("duration") or streams[0].get("duration") or 0)
    if not MIN_DURATION_SECONDS <= duration <= MAX_DURATION_SECONDS:
        raise ValueError(
            f"MP3 duration {duration:.2f}s is outside the full-track range "
            f"{MIN_DURATION_SECONDS:.0f}–{MAX_DURATION_SECONDS:.0f}s."
        )
    return {"bytes": path.stat().st_size, "duration_seconds": round(duration, 3), "sha256": sha256(path)}


def download(url: str, destination: Path) -> dict:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("audio_download_url must be a credential-free HTTPS URL.")
    request = urllib.request.Request(url, headers={"User-Agent": "AION-KoalaTV-Audio-Intake/1.0"})
    with urllib.request.urlopen(request, timeout=45) as response:
        final = urllib.parse.urlparse(response.geturl())
        if final.scheme != "https":
            raise ValueError("Download redirected away from HTTPS; refusing the file.")
        content_type = response.headers.get_content_type().lower()
        if content_type not in {"audio/mpeg", "audio/mp3", "application/octet-stream"}:
            raise ValueError(f"Unexpected download content type: {content_type}")
        length = response.headers.get("Content-Length")
        if length and int(length) > MAX_BYTES:
            raise ValueError("MP3 exceeds the 80 MiB download limit.")
        total = 0
        with destination.open("wb") as output:
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > MAX_BYTES:
                    raise ValueError("MP3 exceeded the 80 MiB download limit.")
                output.write(chunk)
    if total < MIN_BYTES:
        raise ValueError(f"Downloaded file is too small to be a full track ({total} bytes).")
    with destination.open("rb") as stream:
        head = stream.read(4)
    if not (head.startswith(b"ID3") or (len(head) >= 2 and head[0] == 0xFF and (head[1] & 0xE0) == 0xE0)):
        raise ValueError("Downloaded bytes do not have an MP3 ID3/frame-sync signature.")
    metrics = inspect_mp3(destination)
    metrics["bytes"] = total
    return metrics


def main() -> int:
    if not MANIFEST.is_file():
        raise SystemExit(f"Missing weekly manifest: {MANIFEST}")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    entries = manifest.get("entries", [])
    selected = [e for e in entries if isinstance(e, dict) and e.get("territory") in {"global", "philippines"}]
    if len(selected) != 20:
        raise SystemExit(f"Expected 20 chart entries; found {len(selected)}.")
    errors, receipts = [], []
    output_root = BASE / "assets" / "chart_audio"
    output_root.mkdir(parents=True, exist_ok=True)
    for entry in selected:
        identity = f'{entry.get("territory")}/{entry.get("rank")} {entry.get("artist")} - {entry.get("title")}'
        try:
            source_url = str(entry.get("audio_download_url", "")).strip()
            if not source_url:
                raise ValueError("Missing exact audio_download_url in the manifest; no source URL will be guessed.")
            name = f'{entry["territory"]}_{int(entry["rank"]):02d}.mp3'
            target = output_root / name
            if target.exists():
                metrics = inspect_mp3(target)
                expected_hash = str(entry.get("audio_sha256") or "").lower()
                if expected_hash and expected_hash != metrics["sha256"]:
                    raise ValueError("An existing chart audio file has a different SHA-256; refusing to overwrite it.")
                entry["audio_file"] = str(target.relative_to(ROOT))
                entry["audio_sha256"] = metrics["sha256"]
                entry["audio_duration_seconds"] = metrics["duration_seconds"]
                entry["audio_source_url"] = source_url
                receipts.append({"track": identity, "path": entry["audio_file"], "reused_existing": True, **metrics})
                continue
            fd, temp_name = tempfile.mkstemp(prefix=f".{name}.", suffix=".part", dir=output_root)
            os.close(fd)
            temp = Path(temp_name)
            try:
                metrics = download(source_url, temp)
                temp.replace(target)
            finally:
                temp.unlink(missing_ok=True)
            entry["audio_file"] = str(target.relative_to(ROOT))
            entry["audio_sha256"] = metrics["sha256"]
            entry["audio_source_url"] = source_url
            entry["audio_downloaded_at"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
            entry["audio_duration_seconds"] = metrics["duration_seconds"]
            receipts.append({"track": identity, "path": entry["audio_file"], **metrics})
        except Exception as exc:
            errors.append({"track": identity, "reason": f"{type(exc).__name__}: {exc}"})
    MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    report = {
        "checked_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "status": "AUDIO_INTAKE_COMPLETE" if len(receipts) == 20 and not errors else "BLOCKED_OR_PARTIAL_AUDIO_INTAKE",
        "target_count": 20,
        "present_count": len(receipts),
        "downloaded_count": sum(not item.get("reused_existing") for item in receipts),
        "reused_existing_count": sum(bool(item.get("reused_existing")) for item in receipts),
        "errors": errors,
        "downloads": receipts,
        "manifest_modified": bool(receipts),
        "source_policy": "exact direct HTTPS URLs already present in the manifest; no URL discovery, scraping or substitution; technical integrity checks only; YouTube evaluates copyright after upload",
    }
    (BASE / "LATEST_CHART_AUDIO_DOWNLOAD.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["status"] == "AUDIO_INTAKE_COMPLETE" else 2


if __name__ == "__main__":
    raise SystemExit(main())
