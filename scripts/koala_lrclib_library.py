from __future__ import annotations

"""Weekly LRCLIB lookup for KoalaTV chart Top 10s.

The default mode indexes availability metadata only. --download-cleared retrieves
synced LRC text only when both master and composition rights are explicitly
CLEARED or PUBLIC_DOMAIN_VERIFIED. A database match is never treated as proof
that the lyrics are licensed or aligned to the supplied audio.
"""

import argparse
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "production" / "music_lyric_videos"
MANIFEST = BASE / "weekly_manifest.json"
OUT_DIR = BASE / "lyrics_library"
REPORT = OUT_DIR / "latest_library.json"
API = "https://lrclib.net"
USER_AGENT = "AION-Agent/1.0 (https://github.com/darwindiolimbo-crypto/AION-Agent)"
ALLOWED_RIGHTS = {"CLEARED", "PUBLIC_DOMAIN_VERIFIED"}


def normalize(value: Any) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(value or "").lower()).strip()


def request_json(url: str) -> Any:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code == 429:
            retry_after = exc.headers.get("Retry-After", "5")
            try:
                delay = min(max(float(retry_after), 1.0), 120.0)
            except ValueError:
                delay = 5.0
            time.sleep(delay)
            with urllib.request.urlopen(request, timeout=25) as response:
                return json.loads(response.read().decode("utf-8"))
        if exc.code == 404:
            return None
        raise


def rights_status(entry: dict[str, Any]) -> tuple[str, str]:
    rights = entry.get("rights") or {}
    master = str((rights.get("master") or {}).get("status", "NOT_ASSESSED"))
    composition = str((rights.get("composition") or {}).get("status", "NOT_ASSESSED"))
    return master, composition


def choose_match(entry: dict[str, Any], candidates: list[dict[str, Any]]) -> dict[str, Any] | None:
    title = normalize(entry.get("title"))
    artist = normalize(entry.get("artist"))
    duration = entry.get("audio_duration_seconds")
    matches = []
    for row in candidates:
        title_match = normalize(row.get("trackName")) == title
        artist_match = normalize(row.get("artistName")) == artist
        if not (title_match and artist_match):
            continue
        candidate_duration = row.get("duration")
        duration_delta = (
            abs(float(candidate_duration) - float(duration))
            if duration is not None and candidate_duration is not None
            else None
        )
        if duration_delta is not None and duration_delta > 5:
            continue
        matches.append((duration_delta if duration_delta is not None else 9999, row))
    return min(matches, key=lambda item: item[0])[1] if matches else None


def safe_slug(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")
    return slug[:70] or "track"


def lookup_entry(entry: dict[str, Any], download_cleared: bool) -> dict[str, Any]:
    title = str(entry.get("title") or "")
    artist = str(entry.get("artist") or "")
    query = urllib.parse.urlencode({"track_name": title, "artist_name": artist})
    search_url = f"{API}/api/v2/search?{query}"
    result: dict[str, Any] = {
        "territory": entry.get("territory"),
        "chart": entry.get("chart"),
        "chart_week": entry.get("chart_week"),
        "rank": entry.get("rank"),
        "artist": artist,
        "title": title,
        "source": "LRCLIB",
        "search_url": search_url,
        "status": "NOT_FOUND",
        "record_id": None,
        "has_synced_lyrics": False,
        "has_plain_lyrics": False,
        "has_word_sync": False,
        "rights": {},
        "download": "NOT_REQUESTED",
    }
    master, composition = rights_status(entry)
    result["rights"] = {"master": master, "composition": composition}
    candidates = request_json(search_url) or []
    match = choose_match(entry, candidates)
    if not match:
        result["status"] = "NOT_FOUND"
        return result

    result.update({
        "status": "MATCHED",
        "record_id": match.get("id"),
        "matched_track": match.get("trackName"),
        "matched_artist": match.get("artistName"),
        "matched_duration_seconds": match.get("duration"),
        "has_synced_lyrics": bool(match.get("hasSyncedLyrics")),
        "has_plain_lyrics": bool(match.get("hasPlainLyrics")),
        "has_word_sync": bool(match.get("hasWordSync")),
        "record_api_url": f"{API}/api/get/{match.get('id')}",
    })

    rights_clear = master in ALLOWED_RIGHTS and composition in ALLOWED_RIGHTS
    result["rights"]["lyrics_ingest_allowed"] = rights_clear
    if download_cleared and rights_clear and match.get("hasSyncedLyrics"):
        record = request_json(result["record_api_url"])
        synced = (record or {}).get("syncedLyrics")
        if isinstance(synced, str) and synced.strip():
            OUT_DIR.mkdir(parents=True, exist_ok=True)
            filename = (
                f"{entry.get('territory','chart')}_{int(entry.get('rank',0)):02d}_"
                f"{safe_slug(artist + '_' + title)}.lrc"
            )
            destination = OUT_DIR / filename
            destination.write_text(synced.rstrip() + "\n", encoding="utf-8")
            result["download"] = "SAVED_RIGHTS_CLEARED_LRC_CANDIDATE"
            result["lrc_file"] = str(destination.relative_to(ROOT))
            result["lrc_sha256"] = hashlib.sha256(destination.read_bytes()).hexdigest()
            result["alignment_status"] = "PENDING_AUDIO_BOUND_VERIFICATION"
        else:
            result["download"] = "NO_SYNCED_LYRICS_IN_RECORD"
    elif download_cleared and not rights_clear:
        result["download"] = "BLOCKED_RIGHTS_NOT_CLEARED"
    elif download_cleared and not match.get("hasSyncedLyrics"):
        result["download"] = "NO_SYNCED_LYRICS_IN_RECORD"
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--download-cleared",
        action="store_true",
        help="Retrieve synced LRC only for entries with both master and composition rights cleared.",
    )
    args = parser.parse_args()

    if not MANIFEST.is_file():
        raise SystemExit(f"Weekly manifest not found: {MANIFEST}")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    entries = manifest.get("entries")
    if not isinstance(entries, list):
        raise SystemExit("Weekly manifest entries must be a list")

    top10 = [
        row for row in entries
        if isinstance(row, dict) and isinstance(row.get("rank"), int) and 1 <= row["rank"] <= 10
    ]
    results = []
    for index, entry in enumerate(top10):
        try:
            results.append(lookup_entry(entry, args.download_cleared))
        except Exception as exc:
            results.append({
                "territory": entry.get("territory"),
                "rank": entry.get("rank"),
                "artist": entry.get("artist"),
                "title": entry.get("title"),
                "source": "LRCLIB",
                "status": "LOOKUP_ERROR",
                "error": str(exc)[:300],
            })
        if index < len(top10) - 1:
            time.sleep(0.35)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "week_key": manifest.get("week_key"),
        "source": "LRCLIB",
        "source_api": f"{API}/docs",
        "scope": "chart_top10_per_territory",
        "entry_count": len(results),
        "matched": sum(row.get("status") == "MATCHED" for row in results),
        "synced_available": sum(row.get("has_synced_lyrics") for row in results),
        "download_mode": "rights_cleared_only" if args.download_cleared else "metadata_only",
        "copyright_notice": (
            "LRCLIB availability is not a copyright licence. Lyrics are retrieved only "
            "when both master and composition rights are explicitly CLEARED or "
            "PUBLIC_DOMAIN_VERIFIED. A retrieved LRC remains pending audio-bound "
            "verification and human review."
        ),
        "entries": results,
    }
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"LRCLIB weekly index: {len(results)} chart entries; "
        f"{report['matched']} exact metadata matches; "
        f"{report['synced_available']} with synced lyrics."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
