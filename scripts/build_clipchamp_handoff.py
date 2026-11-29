"""Deprecated: Clipchamp handoffs are retired in favor of the FFmpeg renderer."""
from __future__ import annotations
import csv
import json
import re
from pathlib import Path
try:
    from scripts import music_lyric_video_pipeline as pipeline
except ModuleNotFoundError:
    import music_lyric_video_pipeline as pipeline

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "production" / "music_lyric_videos"
MANIFEST = BASE / "weekly_manifest.json"
OUTPUT = BASE / "clipchamp_handoff"

def slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.casefold()).strip("-")[:70] or "track"

def build_package(entry: dict, week_key: str, output_root: Path) -> dict:
    errors = pipeline.validate_entry(entry)
    if errors:
        return {"status": "BLOCKED", "artist": entry.get("artist", ""), "title": entry.get("title", ""), "errors": errors}
    audio = pipeline.safe_asset(entry["audio_file"], pipeline.AUDIO_EXTS)
    lyrics = pipeline.safe_asset(entry["lyrics_file"], {".lrc"})
    background = pipeline.safe_asset(entry["background_file"], pipeline.IMAGE_EXTS)
    rows = pipeline.parse_lrc(lyrics)
    folder = output_root / week_key / slug(f"{entry['artist']}-{entry['title']}")
    folder.mkdir(parents=True, exist_ok=True)
    timeline_path = folder / "timeline.csv"
    with timeline_path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.writer(handle)
        writer.writerow(["start_seconds", "lyric_text", "display_duration_hint_seconds"])
        for index, (start, lyric) in enumerate(rows):
            end = rows[index + 1][0] if index + 1 < len(rows) else ""
            writer.writerow([f"{start:.2f}", lyric, f"{end - start:.2f}" if end != "" else "end_of_track"])
    rights = entry["rights"]
    asset_map = {
        "artist": entry["artist"], "title": entry["title"], "chart_week": entry["chart_week"],
        "chart_source_url": entry["source_url"], "audio_file": str(audio.relative_to(ROOT)),
        "timed_lyrics_file": str(lyrics.relative_to(ROOT)),
        "background_artwork_file": str(background.relative_to(ROOT)),
        "master_permission_evidence": rights["master"]["evidence_file"],
        "composition_permission_evidence": rights["composition"]["evidence_file"],
        "copyright_watermark": "© KoalaTV 2026",
        "editor": "Microsoft Clipchamp free online editor", "editor_url": "https://app.clipchamp.com/",
        "export_status": "not_exported_requires_authorized_Clipchamp_session",
    }
    (folder / "asset_map.json").write_text(json.dumps(asset_map, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    brief = f"""# Clipchamp edit brief — {entry['title']}

- Artist: {entry['artist']}
- Chart: {entry['territory']} rank {entry['rank']} ({entry['chart_week']})
- Chart source: {entry['source_url']}
- Editor: Microsoft Clipchamp free online editor — https://app.clipchamp.com/
- Project format: vertical 9:16, 1080 × 1920.
- Audio: {asset_map['audio_file']}
- Background: {asset_map['background_artwork_file']}
- Timed lyric sheet: timeline.csv
- Required visible watermark on video and thumbnail: **© KoalaTV 2026**

## Assembly instructions
1. Open Clipchamp and create a new 9:16 portrait video.
2. Import only the listed cleared audio and artwork assets.
3. Place the background image across the full audio duration.
4. Add licensed lyric lines from timeline.csv at their exact start_seconds values. Use readable high-contrast text within mobile-safe margins.
5. Add artist and track title at the opening; use restrained transitions and no premium stock or paid effects.
6. Add a visible © KoalaTV 2026 watermark throughout the video and on the thumbnail.
7. Preview the complete video against the audio and correct every lyric timing mismatch.
8. Export using Clipchamp free export settings. Save the exported MP4 and thumbnail for Publisher review.

## Rights evidence
- Master permission: {rights['master']['evidence_file']}
- Composition/lyrics synchronization permission: {rights['composition']['evidence_file']}

**Status:** edit package prepared; this file is not a rendered MP4. A signed-in authorized Clipchamp browser session is required to edit/export. Do not report an export until the actual MP4 is supplied and verified.
"""
    (folder / "edit_brief.md").write_text(brief, encoding="utf-8")
    thumb = f"""# Thumbnail brief — {entry['title']}
Create an original 16:9 thumbnail in Clipchamp using only supplied/licensed artwork. Clearly show the title {entry['title']} and artist {entry['artist']}. Add visible © KoalaTV 2026. No premium stock, misleading claims or unlicensed imagery.
"""
    (folder / "thumbnail_brief.md").write_text(thumb, encoding="utf-8")
    return {"status": "CLIPCHAMP_PACKAGE_READY_NOT_EXPORTED", "artist": entry["artist"], "title": entry["title"],
            "territory": entry["territory"], "rank": entry["rank"], "package_dir": str(folder.relative_to(ROOT)),
            "timeline_rows": len(rows), "exported_mp4": False}

def run() -> int:
    raise RuntimeError(
        "Clipchamp handoffs are retired. Use "
        "python scripts/music_lyric_video_pipeline.py --render instead."
    )


if __name__ == "__main__":
    raise SystemExit(run())
