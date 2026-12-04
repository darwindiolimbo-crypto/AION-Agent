from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

from modules.aion_memory import AionMemory

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "production" / "music_lyric_videos"
MANIFEST_PATH = BASE / "weekly_manifest.json"
REPORT_PATH = BASE / "rendered" / "2026-W49" / "render_report.json"


def audit_lyric_blockers(
    manifest_path: Path = MANIFEST_PATH,
    report_path: Path = REPORT_PATH,
    db_path: str = "memory/aion_canonical.db",
) -> dict[str, Any]:
    """Read-only audit of lyric manifest blockers logged to AionMemory without fabricating data."""
    today = date.today()
    summary: dict[str, Any] = {
        "audit_date": today.isoformat(),
        "manifest_exists": manifest_path.exists(),
        "report_exists": report_path.exists(),
        "total_entries": 0,
        "future_chart_week_count": 0,
        "path_or_missing_asset_count": 0,
        "unverified_alignment_count": 0,
    }

    if manifest_path.exists():
        payload = json.loads(manifest_path.read_text(encoding="utf-8"))
        entries = payload.get("entries", []) if isinstance(payload, dict) else payload
        if isinstance(entries, list):
            summary["total_entries"] = len(entries)
            for entry in entries:
                if not isinstance(entry, dict):
                    continue
                cw_raw = str(entry.get("chart_week") or "").strip()
                try:
                    if cw_raw and date.fromisoformat(cw_raw) > today:
                        summary["future_chart_week_count"] += 1
                except ValueError:
                    summary["future_chart_week_count"] += 1

                audio_val = str(entry.get("audio_file") or "").strip()
                if not audio_val or not (ROOT / audio_val).is_file():
                    summary["path_or_missing_asset_count"] += 1

                align = entry.get("lyric_alignment")
                if not isinstance(align, dict) or align.get("status") != "VERIFIED":
                    summary["unverified_alignment_count"] += 1

    memory = AionMemory(db_path=db_path)
    memory.remember(
        tier="handoff",
        namespace="production",
        key="lyric_lane_blocker_audit",
        content=(
            f"Lyric audit ({today.isoformat()}): {summary['total_entries']} entries, "
            f"{summary['future_chart_week_count']} chart_week issues, "
            f"{summary['path_or_missing_asset_count']} audio/path issues, "
            f"{summary['unverified_alignment_count']} unverified alignments. "
            "No synthetic lyrics or spoofed alignment records generated."
        ),
        importance=8,
        metadata=summary,
        ttl_hours=48,
    )
    return summary
