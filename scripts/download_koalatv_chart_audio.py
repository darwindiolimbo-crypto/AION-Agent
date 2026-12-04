#!/usr/bin/env python3
"""Download only explicitly authorized full-track MP3s listed in the weekly manifest.

This downloader never scrapes streaming services or infers source URLs. Each track
must carry a direct HTTPS download URL and a separate, independently verified
rights-evidence JSON file before any bytes are fetched.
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


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def contained_file(relative: str) -> Path:
    path = (ROOT / relative).resolve()
    if ROOT.resolve() not in path.parents or not path.is_file():
        raise ValueError(f"Rights evidence file missing or outside repository: {relative}")
    return path


def validate_evidence(entry: dict, evidence_path: Path, source_url: str) -> dict:
    evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
    if not isinstance(evidence, dict):
        raise ValueError("Rights evidence must be a JSON object.")
    expected = {
        "territory": entry.get("territory"),
        "rank": entry.get("rank"),
        "artist": entry.get("artist"),
        "title": entry.get("title"),
    }
    for key, value in expected.items():
        if evidence.get(key) != value:
            raise ValueError(f"Rights evidence does not match track field: {key}")
    if evidence.get("source_url") != source_url:
        raise ValueError("Rights evidence source_url does not match the direct download URL.")
    if evidence.get("download_authorized") is not True:
        raise ValueError("Rights evidence does not explicitly authorize downloading.")
    if evidence.get("youtube_sync_authorized") is not True:
        raise ValueError("Rights evidence does not explicitly authorize synchronization/publication on YouTube.")
    if not evidence.get("license_or_permission") or not evidence.get("terms_url"):
        raise ValueError("Rights evidence must identify the license/permission and its terms URL.")
    checked_at = str(evidence.get("checked_at", "")).strip()
    parsed = datetime.fromisoformat(checked_at.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("Rights evidence checked_at must include a timezone.")
    return evidence


def download(url: str, destination: Path) -> dict:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("audio_download_url must be a credential-free HTTPS URL.")
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "AION-KoalaTV-Authorized-Audio-Intake/1.0"},
    )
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
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a:0",
         "-show_entries", "stream=codec_name,duration", "-of", "json", str(destination)],
        capture_output=True, text=True, check=True, timeout=30,
    )
    info = json.loads(probe.stdout)
    streams = info.get("streams", [])
    if len(streams) != 1 or streams[0].get("codec_name") != "mp3":
        raise ValueError("FFprobe did not verify exactly one MP3 audio stream.")
    duration = float(streams[0].get("duration") or 0)
    if duration < 60:
        raise ValueError(f"MP3 duration {duration:.2f}s is too short for a full track.")
    return {"bytes": total, "duration_seconds": round(duration, 3), "sha256": sha256(destination)}


def main() -> int:
    if not MANIFEST.is_file():
        raise SystemExit(f"Missing weekly manifest: {MANIFEST}")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    entries = manifest.get("entries", [])
    selected = [e for e in entries if isinstance(e, dict) and e.get("territory") in {"global", "philippines"}]
    if len(selected) != 20:
        raise SystemExit(f"Expected 20 chart entries; found {len(selected)}.")
    errors, receipts = [], []
    output_root = BASE / "assets" / "licensed_audio"
    output_root.mkdir(parents=True, exist_ok=True)
    for entry in selected:
        identity = f'{entry.get("territory")}/{entry.get("rank")} {entry.get("artist")} - {entry.get("title")}'
        try:
            source_url = str(entry.get("audio_download_url", "")).strip()
            evidence_rel = str(entry.get("audio_rights_evidence_file", "")).strip()
            if not source_url or not evidence_rel:
                raise ValueError("Missing direct audio_download_url or audio_rights_evidence_file; no source will be guessed.")
            evidence_path = contained_file(evidence_rel)
            evidence = validate_evidence(entry, evidence_path, source_url)
            name = f'{entry["territory"]}_{int(entry["rank"]):02d}.mp3'
            target = output_root / name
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
            entry["audio_rights_evidence_file"] = evidence_rel
            entry["audio_license_or_permission"] = evidence["license_or_permission"]
            entry["audio_downloaded_at"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
            entry["audio_duration_seconds"] = metrics["duration_seconds"]
            receipts.append({"track": identity, "path": entry["audio_file"], **metrics})
        except Exception as exc:
            errors.append({"track": identity, "reason": f"{type(exc).__name__}: {exc}"})
    MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    report = {
        "checked_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "status": "DOWNLOADED_ALL_AUTHORIZED_MP3S" if len(receipts) == 20 and not errors else "BLOCKED_OR_PARTIAL_AUTHORIZED_AUDIO_INTAKE",
        "target_count": 20, "downloaded_count": len(receipts), "errors": errors,
        "downloads": receipts, "manifest_modified": bool(receipts),
        "source_policy": "direct HTTPS URLs only; independently verified download and YouTube synchronization permission required",
    }
    (BASE / "LATEST_AUTHORIZED_AUDIO_DOWNLOAD.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["status"] == "DOWNLOADED_ALL_AUTHORIZED_MP3S" else 2


if __name__ == "__main__":
    raise SystemExit(main())
