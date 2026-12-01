import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import publish_music_videos as publisher
from modules.departments.metadata_workflow import metadata_digest


class MusicPublisherTests(unittest.TestCase):
    def _non_chart_release_fixture(self, root, human_review=True):
        video = root / "KoalaTV_Auld_Lang_Syne_Lyric_Video.mp4"
        thumbnail = root / "thumbnail.png"
        report_path = root / "PRODUCTION_COMPLETE.json"
        video.write_bytes(b"test video bytes for publisher gate")
        thumbnail.write_bytes(b"test thumbnail bytes")
        source = "https://commons.wikimedia.org/wiki/File:AuldLangSyne.ogg"
        source_sha1 = "1cf4acdffc1c85e3d3b0ef94be8922cec28c61e2"
        report_path.write_text(json.dumps({
            "status": "RENDERED_AND_VALIDATED",
            "recording_license": "CC0 1.0 Universal Public Domain Dedication",
            "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
            "recording_source": source,
            "audio_sha1_verified": source_sha1,
            "transcription": {"timing_confidence": "APPROXIMATE_REQUIRES_LISTENING_REVIEW"},
            "render": {
                "width": 1920, "height": 1080, "fps": 30,
                "audio_sample_rate": 48000, "video_codec": "h264",
                "audio_codec": "aac", "file_size_bytes": video.stat().st_size,
                "av_sync_and_audio_qc": {"status": "passed"},
            },
        }), encoding="utf-8")
        video_hash = publisher.file_digest(video)
        thumbnail_hash = publisher.file_digest(thumbnail)
        title = "Auld Lang Syne — KoalaTV CC0 Test"
        description = "Traditional public-domain song with a CC0 recording."
        category_id = "10"
        tags = ["auld lang syne", "public domain", "koalatv"]
        approval = {
            "status": "approved",
            "approvals": {
                "seo_specialist": "approved",
                "story_editor": "approved",
                "audience_growth_agent": "approved",
                "child_safety_reviewer": "approved",
            },
            "file_sha256": video_hash,
            "thumbnail_sha256": thumbnail_hash,
            "metadata_sha256": metadata_digest(
                title, description, category_id, tags,
                thumbnail_sha256=thumbnail_hash,
                thumbnail_brief="Readable traditional song thumbnail",
            ),
            "thumbnail_brief": "Readable traditional song thumbnail",
            "human_listening_review": human_review,
            "human_reviewed_file_sha256": video_hash if human_review else None,
            "human_reviewer": "authorized reviewer" if human_review else None,
        }
        release = {
            "release_type": "non_chart_cc0",
            "file_sha256": video_hash,
            "artist": "Bautsch",
            "track_title": "Auld Lang Syne",
            "title": title,
            "description": description,
            "category_id": category_id,
            "tags": tags,
            "video_path": video.name,
            "thumbnail_path": thumbnail.name,
            "production_report_path": report_path.name,
            "recording_source": source,
            "source_audio_sha1": source_sha1,
            "release_authorized": True,
            "privacy_status": "private",
            "made_for_kids": True,
            "agent_approval": approval,
        }
        return release

    def test_non_chart_cc0_release_requires_hash_bound_human_listening_review(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            release = self._non_chart_release_fixture(root, human_review=False)
            queue = root / "queue.json"
            queue.write_text(json.dumps({"releases": [release]}), encoding="utf-8")
            report = root / "publisher_report.json"
            ledger = root / "ledger.json"
            with patch.object(publisher, "ROOT", root), \
                 patch.object(publisher, "MANIFEST", root / "manifest.json"), \
                 patch.object(publisher, "LEDGER", ledger), \
                 patch.object(publisher, "REPORT", report), \
                 patch.object(publisher, "upload_video_file") as upload:
                self.assertEqual(publisher.run(queue), 0)
            upload.assert_not_called()
            result = json.loads(report.read_text())
            self.assertEqual(result["outcomes"][0]["status"], "blocked")
            self.assertIn("Human listening review", result["outcomes"][0]["error"])

    def test_non_chart_cc0_release_can_pass_only_with_all_hash_bound_approvals(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            release = self._non_chart_release_fixture(root, human_review=True)
            queue = root / "queue.json"
            queue.write_text(json.dumps({"releases": [release]}), encoding="utf-8")
            report = root / "publisher_report.json"
            ledger = root / "ledger.json"
            with patch.object(publisher, "ROOT", root), \
                 patch.object(publisher, "MANIFEST", root / "manifest.json"), \
                 patch.object(publisher, "LEDGER", ledger), \
                 patch.object(publisher, "REPORT", report), \
                 patch.object(publisher, "verify_upload_channel", return_value="UC123456789"), \
                 patch.object(publisher, "upload_video_file", return_value={"id": "abc12345678"}) as upload, \
                 patch.object(publisher, "upload_thumbnail_file"), \
                 patch.object(publisher, "verify_uploaded_visibility", return_value=True):
                self.assertEqual(publisher.run(queue), 0)
            upload.assert_called_once()
            result = json.loads(report.read_text())
            self.assertEqual(result["status"], "PUBLISHED")
            self.assertEqual(result["outcomes"][0]["video_id"], "abc12345678")

    def test_empty_release_queue_never_attempts_upload(self):
        with tempfile.TemporaryDirectory() as directory:
            queue = Path(directory) / "release_queue.json"
            queue.write_text(json.dumps({"releases": []}), encoding="utf-8")
            report = Path(directory) / "report.json"
            with patch.object(publisher, "REPORT", report), \
                 patch.object(publisher, "upload_video_file") as upload:
                self.assertEqual(publisher.run(queue), 0)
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
                self.assertEqual(publisher.run(queue), 0)
            upload.assert_not_called()
            result = json.loads(report.read_text())
            self.assertEqual(result["outcomes"][0]["status"], "blocked")
            self.assertIn("release_authorized", result["outcomes"][0]["error"])


if __name__ == "__main__":
    unittest.main()
