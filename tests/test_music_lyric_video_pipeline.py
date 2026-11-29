import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from scripts import music_lyric_video_pipeline as pipeline


class MusicLyricPipelineTests(unittest.TestCase):
    def test_manifest_requires_ten_tracks_per_chart(self):
        result = pipeline.validate_manifest({"week_key": "2026-W48", "entries": []}, today=date(2026, 11, 29))
        errors = [error for item in result for error in item["errors"]]
        self.assertTrue(any("expected exactly 10 philippines" in x for x in errors))
        self.assertTrue(any("expected exactly 10 global" in x for x in errors))

    def test_manifest_detects_duplicate_recording(self):
        base = {
            "artist": "Artist", "title": "Track", "chart_week": "2026-11-23",
            "source_url": "https://example.com/chart", "rank": 1,
            "audio_file": "missing.mp3", "lyrics_file": "missing.lrc",
            "background_file": "missing.png", "rights": {},
        }
        entries = [
            dict(base, territory="philippines"),
            dict(base, territory="global", rank=2),
        ]
        result = pipeline.validate_manifest({"entries": entries}, today=date(2026, 11, 29))
        self.assertTrue(any("duplicate recording" in error for item in result for error in item["errors"]))

    def test_entry_blocks_missing_permissions_and_assets(self):
        entry = {
            "territory": "philippines", "rank": 1, "artist": "Artist", "title": "Track",
            "chart_week": "2026-11-23", "source_url": "https://example.com/chart",
            "rights": {}, "audio_file": "missing.mp3", "lyrics_file": "missing.lrc",
            "background_file": "missing.png",
        }
        errors = pipeline.validate_entry(entry, today=date(2026, 11, 29))
        self.assertTrue(any("master recording" in x for x in errors))
        self.assertTrue(any("composition/lyrics" in x for x in errors))
        self.assertTrue(any("audio:" in x for x in errors))
        self.assertTrue(any("timed lyrics:" in x for x in errors))

    def test_asset_path_cannot_escape_asset_directory(self):
        with self.assertRaisesRegex(ValueError, "inside"):
            pipeline.safe_asset("../../secrets.json", {".json"})

    def test_lrc_parser_reads_timestamped_lines(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test.lrc"
            path.write_text("[00:01.20]First line\n[00:03.50]Second line\n", encoding="utf-8")
            self.assertEqual(pipeline.parse_lrc(path), [(1.2, "First line"), (3.5, "Second line")])

    def test_lrc_parser_rejects_duplicate_timestamps(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "duplicate.lrc"
            path.write_text("[00:01.00]First\n[00:01.00]Second\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Duplicate or non-increasing"):
                pipeline.parse_lrc(path)

    def test_ass_renderer_includes_timed_lyrics_and_watermark(self):
        ass = pipeline._build_ass([(1.25, "First lyric"), (3.5, "Second lyric")],
                                  8.0, "Test Song", "Test Artist")
        self.assertIn("© KoalaTV 2026", ass)
        self.assertIn("0:00:01.25,0:00:03.50,Lyrics", ass)
        self.assertIn("0:00:03.50,0:00:08.00,Lyrics", ass)
        self.assertIn("Test Song", ass)
        self.assertIn("PlayResX: 1920", ass)

    def test_ass_escape_protects_format_control_characters(self):
        escaped = pipeline._ass_escape("{line}\\nnext")
        self.assertIn("\\{line\\}", escaped)
        self.assertIn("\\N", escaped)


if __name__ == "__main__":
    unittest.main()
