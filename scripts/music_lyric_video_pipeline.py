"""Legacy manifest validator and LRC parser.

Local rendering is disabled. KoalaTV lyric videos must be edited/exported in
Microsoft Clipchamp free online editor; see scripts/build_clipchamp_handoff.py.
"""
from __future__ import annotations

import argparse
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "production" / "music_lyric_videos"
MANIFEST = BASE / "weekly_manifest.json"
ASSETS = BASE / "assets"
OUTPUT = BASE / "rendered"
EXPECTED = {"philippines": 10, "global": 10}
AUDIO_EXTS = {".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg"}
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}


def safe_asset(value: str, extensions: set[str]) -> Path:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Missing asset path.")
    path = (ROOT / value).resolve()
    if ASSETS.resolve() not in path.parents:
        raise ValueError("Asset paths must remain inside production/music_lyric_videos/assets.")
    if path.suffix.lower() not in extensions or not path.is_file() or path.stat().st_size == 0:
        raise ValueError(f"Missing, empty or unsupported asset: {value}")
    return path


def _permission_ok(permission, label, today):
    if not isinstance(permission, dict):
        return False, f"{label}: written permission record missing"
    evidence = permission.get("evidence_file")
    try:
        evidence_path = safe_asset(evidence, {".pdf", ".txt", ".md", ".eml"})
    except ValueError as exc:
        return False, f"{label}: {exc}"
    territory = str(permission.get("territory", "")).strip()
    term_end = str(permission.get("term_end", "")).strip()
    if not territory:
        return False, f"{label}: territory missing"
    try:
        if date.fromisoformat(term_end) < today:
            return False, f"{label}: permission term expired"
    except ValueError:
        return False, f"{label}: term_end must be YYYY-MM-DD"
    if permission.get("youtube_sync") is not True:
        return False, f"{label}: YouTube synchronization permission not confirmed"
    if permission.get("monetization") is not True:
        return False, f"{label}: monetization permission not confirmed"
    if not evidence_path.read_bytes().strip():
        return False, f"{label}: permission evidence file is empty"
    return True, ""


def validate_entry(entry, today=None):
    today = today or date.today()
    errors = []
    if not isinstance(entry, dict):
        return ["entry must be an object"]
    for field in ("artist", "title", "chart_week", "source_url"):
        if not str(entry.get(field, "")).strip():
            errors.append(f"{field} missing")
    if entry.get("territory") not in EXPECTED:
        errors.append("territory must be philippines or global")
    if not isinstance(entry.get("rank"), int) or not 1 <= entry["rank"] <= 10:
        errors.append("rank must be an integer from 1 to 10")
    try:
        if date.fromisoformat(str(entry.get("chart_week", ""))) > today:
            errors.append("chart_week cannot be in the future")
    except ValueError:
        errors.append("chart_week must be YYYY-MM-DD")
    url = urlparse(str(entry.get("source_url", "")))
    if url.scheme != "https" or not url.netloc:
        errors.append("source_url must be a verifiable HTTPS URL")

    rights = entry.get("rights", {})
    for key, label in (("master", "master recording"), ("composition", "composition/lyrics")):
        ok, reason = _permission_ok(rights.get(key) if isinstance(rights, dict) else None,
                                    label, today)
        if not ok:
            errors.append(reason)
    try:
        safe_asset(entry.get("audio_file"), AUDIO_EXTS)
    except ValueError as exc:
        errors.append(f"audio: {exc}")
    try:
        safe_asset(entry.get("lyrics_file"), {".lrc"})
    except ValueError as exc:
        errors.append(f"timed lyrics: {exc}")
    try:
        safe_asset(entry.get("background_file"), IMAGE_EXTS)
    except ValueError as exc:
        errors.append(f"background: {exc}")
    return errors


def validate_manifest(data, today=None):
    if not isinstance(data, dict):
        raise ValueError("Weekly manifest must be a JSON object.")
    entries = data.get("entries")
    if not isinstance(entries, list):
        raise ValueError("Manifest entries must be a list.")
    counts = {territory: 0 for territory in EXPECTED}
    ranks = {territory: set() for territory in EXPECTED}
    recordings = set()
    results = []
    for index, entry in enumerate(entries, 1):
        errors = validate_entry(entry, today=today)
        territory = entry.get("territory") if isinstance(entry, dict) else None
        if territory in EXPECTED:
            counts[territory] += 1
            rank = entry.get("rank")
            if rank in ranks[territory]:
                errors.append(f"duplicate {territory} chart rank {rank}")
            ranks[territory].add(rank)
        identity = (str(entry.get("artist", "")).strip().casefold(),
                    str(entry.get("title", "")).strip().casefold()) if isinstance(entry, dict) else None
        if identity and all(identity):
            if identity in recordings:
                errors.append("duplicate recording across weekly lists")
            recordings.add(identity)
        results.append({"index": index, "entry": entry, "errors": errors})
    for territory, count in EXPECTED.items():
        if counts[territory] != count:
            results.append({"index": 0, "entry": {"territory": territory},
                            "errors": [f"expected exactly 10 {territory} tracks; found {counts[territory]}"]})
        if ranks[territory] != set(range(1, 11)):
            results.append({"index": 0, "entry": {"territory": territory},
                            "errors": [f"{territory} ranks must cover 1 through 10"]})
    return results


def parse_lrc(path):
    rows = []
    pattern = re.compile(r"\[(\d{1,2}):(\d{2})(?:\.(\d{1,2}))?\](.*)")
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        match = pattern.match(line.strip())
        if not match:
            continue
        minutes, seconds, fraction, lyric = match.groups()
        hundredths = int((fraction or "0").ljust(2, "0")[:2])
        timestamp = int(minutes) * 60 + int(seconds) + hundredths / 100
        lyric = lyric.strip()
        if lyric:
            rows.append((timestamp, lyric))
    rows.sort(key=lambda item: item[0])
    if not rows:
        raise ValueError(f"No timestamped lyric lines found in {path.name}.")
    return rows


def render_entry(entry, out_dir):
    raise RuntimeError("Local rendering is disabled. Use Microsoft Clipchamp free online editor only.")


def run(render=False):
    if render:
        raise RuntimeError("Local rendering is disabled. Use scripts/build_clipchamp_handoff.py and Microsoft Clipchamp only.")
    BASE.mkdir(parents=True, exist_ok=True)
    if not MANIFEST.exists():
        template = {"week_key": date.today().strftime("%G-W%V"), "entries": []}
        MANIFEST.write_text(json.dumps(template, indent=2) + "\n", encoding="utf-8")
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    results = validate_manifest(data)
    blocked = [item for item in results if item["errors"]]
    summary = [
        "# Weekly lyric-video production run",
        "",
        f"**Week:** {data.get('week_key', 'missing')}",
        f"**Target:** 20 videos (10 Philippines + 10 global)",
        f"**Manifest entries:** {len(data.get('entries', []))}",
        f"**Blocked validation records:** {len(blocked)}",
        "",
    ]
    for item in blocked:
        name = f"Entry {item['index']}" if item["index"] else str(item["entry"].get("territory", "Manifest"))
        summary.append(f"## {name}")
        summary.extend(f"- BLOCKED: {reason}" for reason in item["errors"])
    rendered = []
    if not blocked and render:
        for item in results:
            rendered.append(render_entry(item["entry"], OUTPUT / data["week_key"]))
    elif not blocked:
        summary.append("Local rendering is disabled. Use the Clipchamp-ready package builder; actual editor/export requires an authorized Clipchamp session.")
    if rendered:
        summary += ["", f"**Rendered videos:** {len(rendered)}", ""]
        handoff = {"week_key": data["week_key"], "target": 20, "videos": rendered}
        (OUTPUT / data["week_key"] / "publisher_handoff.json").write_text(
            json.dumps(handoff, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
    else:
        summary += ["", "**Rendered videos:** 0", "**Publishing:** Not performed."]
    status_path = BASE / "LATEST_RUN.md"
    status_path.write_text("\n".join(summary) + "\n", encoding="utf-8")
    print("\n".join(summary))
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--render", action="store_true", help="Deprecated and disabled; lyric videos must use Clipchamp.")
    args = parser.parse_args()
    raise SystemExit(run(render=args.render))
