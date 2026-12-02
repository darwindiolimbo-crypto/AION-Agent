#!/usr/bin/env python3
"""Offline FFmpeg renderer for KoalaTV weekly Top 10 lyric videos.

All video assembly runs locally in the GitHub Actions Ubuntu runner. It makes no
video-generation API calls and never uploads. Audio, timed LRC lyrics and
background artwork must already exist under the production assets directory.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.music_lyric_video_pipeline import (  # noqa: E402
    BASE,
    render_entry,
    validate_entry,
)

OUTPUT = BASE / "rendered_offline_top10"
EXPECTED_PER_TERRITORY = 10
TERRITORIES = ("global", "philippines")


def select_top10(entries: list, territory: str) -> list:
    """Select chart ranks 1–10; 'both' means ten per territory (twenty total)."""
    selected = []
    territories = TERRITORIES if territory == "both" else (territory,)
    for region in territories:
        rows = [
            entry for entry in entries
            if isinstance(entry, dict)
            and entry.get("territory") == region
            and isinstance(entry.get("rank"), int)
            and 1 <= entry["rank"] <= EXPECTED_PER_TERRITORY
        ]
        rows.sort(key=lambda entry: entry["rank"])
        seen = set()
        for entry in rows:
            rank = entry["rank"]
            if rank not in seen:
                selected.append(entry)
                seen.add(rank)
    return selected


def selection_issues(entries: list, territory: str) -> list:
    """Report missing and duplicate chart ranks instead of silently filling gaps."""
    issues = []
    territories = TERRITORIES if territory == "both" else (territory,)
    for region in territories:
        ranks = [
            entry.get("rank") for entry in entries
            if isinstance(entry, dict) and entry.get("territory") == region
            and isinstance(entry.get("rank"), int)
            and 1 <= entry["rank"] <= EXPECTED_PER_TERRITORY
        ]
        missing = sorted(set(range(1, EXPECTED_PER_TERRITORY + 1)) - set(ranks))
        duplicates = sorted({rank for rank in ranks if ranks.count(rank) > 1})
        if missing or duplicates:
            details = []
            if missing:
                details.append("missing ranks: " + ", ".join(map(str, missing)))
            if duplicates:
                details.append("duplicate ranks: " + ", ".join(map(str, duplicates)))
            issues.append({"track": f"{region} Top 10 chart selection",
                           "reasons": details})
    return issues


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def run(territory: str, week: str | None = None) -> int:
    manifest_path = BASE / "weekly_manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Weekly manifest not found: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    entries = manifest.get("entries")
    if not isinstance(entries, list):
        raise ValueError("weekly_manifest.json must contain an entries array.")

    week_key = str(manifest.get("week_key") or date.today().strftime("%G-W%V"))
    selected = select_top10(entries, territory)
    territories = TERRITORIES if territory == "both" else (territory,)
    expected = EXPECTED_PER_TERRITORY * len(territories)
    output_dir = OUTPUT / (week or week_key)
    rendered, blocked, rights_pending = [], selection_issues(entries, territory), []

    for entry in selected:
        creative = entry.get("creative_work", {})
        label = (
            f"{creative.get('title')} — KoalaTV Original"
            if isinstance(creative, dict) and creative.get("is_original")
            else f"{entry.get('artist')} — {entry.get('title')}"
        )
        label = f"{entry.get('territory')} #{entry.get('rank')} {label}"
        production_errors = validate_entry(entry, include_rights=False)
        rights_errors = [
            error for error in validate_entry(entry, include_rights=True)
            if error not in production_errors
            and error.startswith((
                "master recording:", "composition/lyrics:",
                "lyrics/synchronization:", "artwork:", "original work ownership:",
            ))
        ]
        if rights_errors:
            rights_pending.append({"track": label, "reasons": rights_errors,
                                   "release_authorized": False})
        if production_errors:
            blocked.append({"track": label, "reasons": production_errors})
            continue
        try:
            item = render_entry(entry, output_dir / str(entry["territory"]))
            video_path = ROOT / item["video"]
            if not video_path.is_file() or video_path.stat().st_size <= 0:
                raise RuntimeError("Renderer returned without a non-empty MP4.")
            item["video_bytes"] = video_path.stat().st_size
            item["video_sha256_verified"] = _sha256(video_path)
            if item["video_sha256"] != item["video_sha256_verified"]:
                raise RuntimeError("MP4 SHA-256 did not match renderer evidence.")
            rendered.append(item)
        except Exception as exc:
            blocked.append({"track": label,
                            "reasons": [f"{type(exc).__name__}: {exc}"]})

    complete = len(rendered) == expected and not blocked
    report = {
        "week_key": week_key,
        "status": "TOP10_RENDERED_QA_PASSED_PENDING_RIGHTS_AND_HUMAN_REVIEW" if complete
                  else ("PARTIAL_RENDER_WITH_BLOCKERS" if rendered else "BLOCKED_NO_VIDEO_OUTPUT"),
        "renderer": "FFmpeg offline on GitHub-hosted Ubuntu",
        "territory_selection": territory,
        "target_count": expected,
        "selected_count": len(selected),
        "rendered_count": len(rendered),
        "blocked": blocked,
        "rights_pending": rights_pending,
        "publishing": "NOT_ATTEMPTED_BY_OFFLINE_RENDERER",
        "videos": rendered,
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / "offline_top10_report.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                           encoding="utf-8")
    latest = BASE / "LATEST_OFFLINE_TOP10_RUN.json"
    latest.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                      encoding="utf-8")

    # Prepare explicit, non-authorized review candidates. The queue is never
    # populated automatically and no candidate is eligible for upload here.
    candidates = []
    for video in rendered:
        candidates.append({
            "release_type": "original",
            "release_authorized": False,
            "chart_week": video.get("chart_week"),
            "territory": video.get("territory"),
            "rank": video.get("rank"),
            "artist": video.get("artist"),
            "track_title": video.get("title"),
            "video_path": video.get("video"),
            "thumbnail_path": video.get("thumbnail"),
            "title": f"{video.get('title')} | KoalaTV Original Lyric Video",
            "description": (
                "A KoalaTV Original instrumental with original timed lyrics and original artwork. "
                "This is not the chart-listed recording and does not use the chart artist's master "
                "recording or lyrics. The chart is identified only as a trend reference. "
                f"Trend reference: {video.get('chart')} rank {video.get('rank')}, "
                f"week {video.get('chart_week')}. Owner rights confirmation and independent "
                "release reviews are required before upload."
            ),
            "category_id": "10",
            "tags": ["KoalaTV Original", "Original Instrumental", "Lyric Video"],
            "privacy_status": None,
            "made_for_kids": None,
            "agent_approval": None,
            "status": "PENDING_OWNER_RIGHTS_CONFIRMATION_AND_INDEPENDENT_REVIEW",
        })
    (BASE / "original_release_candidates.json").write_text(json.dumps({
        "status": "PENDING_REVIEW_NOT_UPLOAD_AUTHORIZED",
        "target_count": expected,
        "rendered_count": len(candidates),
        "release_queue_modified": False,
        "releases": candidates,
    }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    report["release_candidates_file"] = str((BASE / "original_release_candidates.json").relative_to(ROOT))
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if complete else 2


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--territory", choices=("global", "philippines", "both"),
                        default="global",
                        help="Render one Top 10 chart, or both charts (20 videos total).")
    parser.add_argument("--week", default=None,
                        help="Optional output folder label; defaults to manifest week_key.")
    args = parser.parse_args()
    return run(args.territory, args.week)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"KOALATV_OFFLINE_RENDER_BLOCKED: {type(exc).__name__}: {exc}",
              file=sys.stderr)
        raise SystemExit(1)
