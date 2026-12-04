import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import publish_music_videos as publisher
from modules.departments.metadata_workflow import (
    REQUIRED_APPROVERS,
    file_digest,
    metadata_digest,
    validate_music_release_approval,
)


class MusicPublisherTests(unittest.TestCase):
    def test_explicit_upload_initiation_4xx_is_rejected_not_uncertain(self):
        self.assertTrue(publisher.is_definitive_upload_rejection(
            'RuntimeError: YouTube upload initiation 400: {"error":{"reason":"uploadLimitExceeded"}}'
        ))
        self.assertTrue(publisher.is_definitive_upload_rejection(
            "RuntimeError: YouTube upload initiation 403: forbidden"
        ))
        self.assertFalse(publisher.is_definitive_upload_rejection(
            "TimeoutError: connection timed out during upload initiation"
        ))
        self.assertFalse(publisher.is_definitive_upload_rejection(
            "RuntimeError: YouTube upload initiation 503: service unavailable"
        ))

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

    def test_music_release_approval_requires_all_hash_bound_assets_and_distinct_reviewers(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            names = {
                "video": "video.mp4",
                "audio": "audio.wav",
                "lyrics_lrc": "lyrics.lrc",
                "lyrics_srt": "lyrics.srt",
                "background_jpg": "background.jpg",
                "thumbnail": "thumbnail.jpg",
            }
            paths = {}
            for key, name in names.items():
                path = root / name
                path.write_bytes((key + "-verified-bytes").encode("utf-8"))
                paths[key] = path
            asset_hashes = {key: file_digest(path) for key, path in paths.items()}
            title, description, category_id, tags = (
                "Original Song", "KoalaTV original release", "10", ["KoalaTV Original"]
            )
            thumbnail_brief = "Song-specific thumbnail reviewed against the track concept."
            metadata_hash = metadata_digest(
                title, description, category_id, tags,
                thumbnail_sha256=asset_hashes["thumbnail"],
                thumbnail_brief=thumbnail_brief,
            )
            approvals = {}
            for index, role in enumerate(sorted(REQUIRED_APPROVERS), 1):
                approvals[role] = {
                    "status": "approved",
                    "approver_role": role,
                    "reviewer_id": f"independent-reviewer-{index}",
                    "reviewed_at": "2026-12-03T00:00:00Z",
                    "independent": True,
                    "notes": f"{role} reviewed the exact original release package.",
                    "asset_sha256": asset_hashes,
                    "metadata_sha256": metadata_hash,
                }
            record = {
                "schema_version": 2,
                "status": "approved",
                "asset_sha256": asset_hashes,
                "metadata_sha256": metadata_hash,
                "thumbnail_brief": thumbnail_brief,
                "approvals": approvals,
            }
            result = validate_music_release_approval(
                record, paths, title, description, category_id, tags
            )
            self.assertEqual(result["reviewer_count"], 4)
            paths["audio"].write_bytes(b"changed after review")
            with self.assertRaisesRegex(ValueError, "asset_sha256"):
                validate_music_release_approval(
                    record, paths, title, description, category_id, tags
                )

    def test_music_release_approval_rejects_missing_independent_reviewer(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            paths = {}
            for key in (
                "video", "audio", "lyrics_lrc", "lyrics_srt",
                "background_jpg", "thumbnail",
            ):
                path = root / key
                path.write_bytes(b"asset")
                paths[key] = path
            asset_hashes = {key: file_digest(path) for key, path in paths.items()}
            thumbnail_brief = "Reviewed song-specific thumbnail."
            metadata_hash = metadata_digest(
                "Title", "Description", "10", [],
                thumbnail_sha256=asset_hashes["thumbnail"],
                thumbnail_brief=thumbnail_brief,
            )
            record = {
                "schema_version": 2,
                "status": "approved",
                "asset_sha256": asset_hashes,
                "metadata_sha256": metadata_hash,
                "thumbnail_brief": thumbnail_brief,
                "approvals": {},
            }
            with self.assertRaisesRegex(ValueError, "Missing independent approvals"):
                validate_music_release_approval(
                    record, paths, "Title", "Description", "10", []
                )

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
