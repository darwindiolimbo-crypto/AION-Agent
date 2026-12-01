import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from scripts import music_lyric_video_pipeline as pipeline


class MusicLyricPipelineTests(unittest.TestCase):
    def test_manifest_accepts_partial_catchup_slate(self):
        result = pipeline.validate_manifest({"week_key": "2026-W48", "entries": []}, today=date(2026, 11, 29))
        manifest_errors = [error for item in result if item["index"] == 0 for error in item["errors"]]
        self.assertEqual(manifest_errors, [])

    def test_manifest_rejects_more_than_ten_tracks_per_chart(self):
        entries = [
            {"territory": "philippines", "rank": (index % 10) + 1,
             "artist": f"Artist {index}", "title": f"Track {index}",
             "chart_week": "2026-11-23", "source_url": "https://example.com/chart"}
            for index in range(11)
        ]
        result = pipeline.validate_manifest({"entries": entries}, today=date(2026, 11, 29))
        errors = [error for item in result if item["index"] == 0 for error in item["errors"]]
        self.assertTrue(any("maximum 10 philippines tracks allowed" in x for x in errors))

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


    def test_missing_monetization_grant_does_not_block_permitted_upload(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            assets = root / "production" / "music_lyric_videos" / "assets"
            assets.mkdir(parents=True)
            for name, content in (("master.txt", "license"), ("composition.txt", "license"),
                                  ("audio.mp3", "audio"), ("lyrics.lrc", "[00:01.00]line"),
                                  ("background.png", "image")):
                (assets / name).write_text(content, encoding="utf-8")
            permission = {
                "evidence_file": "production/music_lyric_videos/assets/master.txt",
                "territory": "Worldwide", "term_end": "2099-12-31",
                "youtube_sync": True, "monetization": False, "derivative_edits": True,
            }
            entry = {
                "territory": "philippines", "rank": 1, "artist": "Artist", "title": "Track",
                "chart_week": "2026-11-23", "source_url": "https://example.com/chart",
                "rights": {"master": permission, "composition": dict(permission,
                    evidence_file="production/music_lyric_videos/assets/composition.txt")},
                "audio_file": "production/music_lyric_videos/assets/audio.mp3",
                "lyrics_file": "production/music_lyric_videos/assets/lyrics.lrc",
                "background_file": "production/music_lyric_videos/assets/background.png",
            }
            with patch.object(pipeline, "ROOT", root), patch.object(pipeline, "ASSETS", assets):
                self.assertEqual(pipeline.validate_entry(entry, today=date(2026, 11, 29)), [])
                status = pipeline.monetization_rights_status(entry)
            self.assertFalse(status["channel_monetization_permitted"])
            self.assertTrue(status["copyright_owner_revenue_share_may_be_available"])

    def test_permission_requires_derivative_edit_rights(self):
        import tempfile
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            assets = root / "production" / "music_lyric_videos" / "assets"
            assets.mkdir(parents=True)
            for name, content in (("master.txt", "license"), ("composition.txt", "license"),
                                  ("audio.mp3", "audio"), ("lyrics.lrc", "[00:01.00]line"),
                                  ("background.png", "image")):
                (assets / name).write_text(content, encoding="utf-8")
            permission = {
                "evidence_file": "production/music_lyric_videos/assets/master.txt",
                "territory": "Worldwide", "term_end": "2099-12-31",
                "youtube_sync": True, "monetization": True, "derivative_edits": False,
            }
            entry = {
                "territory": "philippines", "rank": 1, "artist": "Artist", "title": "Track",
                "chart_week": "2026-11-23", "source_url": "https://example.com/chart",
                "rights": {"master": permission, "composition": dict(permission,
                    evidence_file="production/music_lyric_videos/assets/composition.txt")},
                "audio_file": "production/music_lyric_videos/assets/audio.mp3",
                "lyrics_file": "production/music_lyric_videos/assets/lyrics.lrc",
                "background_file": "production/music_lyric_videos/assets/background.png",
            }
            with patch.object(pipeline, "ROOT", root), patch.object(pipeline, "ASSETS", assets):
                errors = pipeline.validate_entry(entry, today=date(2026, 11, 29))
            self.assertTrue(any("derivative-edit permission not confirmed" in x for x in errors))


if __name__ == "__main__":
    unittest.main()
