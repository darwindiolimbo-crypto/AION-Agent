import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import publish_music_videos as publisher


class MusicPublisherTests(unittest.TestCase):
    def test_empty_release_queue_never_attempts_upload(self):
        with tempfile.TemporaryDirectory() as directory:
            queue = Path(directory) / "release_queue.json"
            queue.write_text(json.dumps({"releases": []}), encoding="utf-8")
            report = Path(directory) / "report.json"
            with patch.object(publisher, "REPORT", report), \
                 patch.object(publisher, "upload_video_file") as upload:
                self.assertEqual(publisher.run(queue), 2)
            upload.assert_not_called()
            self.assertEqual(json.loads(report.read_text())["status"], "NO_APPROVED_RELEASES")

    def test_missing_release_authorization_blocks_before_upload(self):
        release = {
            "chart_week": "2026-11-28",
            "territory": "philippines",
            "rank": 1,
            "artist": "Artist",
            "track_title": "Track",
            "release_authorized": False,
        }
        manifest = {
            "entries": [{
                "chart_week": "2026-11-28",
                "territory": "philippines",
                "rank": 1,
                "artist": "Artist",
                "title": "Track",
            }]
        }
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            queue = root / "queue.json"
            queue.write_text(json.dumps({"releases": [release]}), encoding="utf-8")
            ledger = root / "ledger.json"
            report = root / "report.json"
            with patch.object(publisher, "MANIFEST", root / "manifest.json"), \
                 patch.object(publisher, "read_json", side_effect=[
                     {"releases": [release]}, manifest, {"version": 1, "events": []}
                 ]), \
                 patch.object(publisher, "LEDGER", ledger), \
                 patch.object(publisher, "REPORT", report), \
                 patch.object(publisher, "upload_video_file") as upload:
                self.assertEqual(publisher.run(queue), 2)
            upload.assert_not_called()
            result = json.loads(report.read_text())
            self.assertEqual(result["outcomes"][0]["status"], "blocked")
            self.assertIn("release_authorized", result["outcomes"][0]["error"])

    def test_original_release_matches_creative_work_not_chart_recording(self):
        manifest = {"entries": [{
            "chart_week": "2026-11-28", "territory": "global", "rank": 1,
            "artist": "Original chart artist", "title": "Chart song title",
            "creative_work": {
                "is_original": True, "artist": "KoalaTV Original",
                "title": "Paper Skies GL01",
            },
        }]}
        release = {
            "release_type": "original", "chart_week": "2026-11-28",
            "territory": "global", "rank": 1,
            "artist": "KoalaTV Original", "track_title": "Paper Skies GL01",
        }
        self.assertIs(publisher.find_manifest_entry(manifest, release), manifest["entries"][0])

    def test_non_chart_and_test_releases_are_rejected_before_upload(self):
        release = {
            "release_type": "non_chart_cc0",
            "release_authorized": True,
            "artist": "Artist",
            "track_title": "Track",
        }
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            queue = root / "queue.json"
            queue.write_text(json.dumps({"releases": [release]}), encoding="utf-8")
            report = root / "report.json"
            with patch.object(publisher, "MANIFEST", root / "manifest.json"), \
                 patch.object(publisher, "LEDGER", root / "ledger.json"), \
                 patch.object(publisher, "REPORT", report), \
                 patch.object(publisher, "upload_video_file") as upload:
                self.assertEqual(publisher.run(queue), 2)
            upload.assert_not_called()
            result = json.loads(report.read_text())
            self.assertEqual(result["outcomes"][0]["status"], "blocked")
            self.assertIn("chart-only", result["outcomes"][0]["error"])


if __name__ == "__main__":
    unittest.main()
