import json
import tempfile
import unittest
from pathlib import Path

from scripts.prepare_music_release_queue import prepare, POST_UPLOAD_REVIEWER


class PrepareMusicReleaseQueueTests(unittest.TestCase):
    def test_new_candidates_are_never_authorized_by_queue_preparation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            candidates = root / "candidates.json"
            queue = root / "queue.json"
            report = root / "report.json"
            item = {
                "release_type": "chart", "chart_week": "2026-11-28",
                "territory": "global", "rank": 1, "artist": "Chart Artist",
                "track_title": "Chart Song", "video_path": "video.mp4",
                "thumbnail_path": "cover.png", "title": "Chart Artist - Chart Song | KoalaTV Lyric Video",
                "description": "Authorized chart recording lyric video; rights verified separately.",
                "release_authorized": False,
            }
            candidates.write_text(json.dumps({"releases": [item]}), encoding="utf-8")
            queue.write_text(json.dumps({"version": 1, "releases": []}), encoding="utf-8")
            self.assertEqual(prepare(candidates, queue, report), 0)
            result = json.loads(queue.read_text(encoding="utf-8"))["releases"][0]
            self.assertIs(result["release_authorized"], False)
            self.assertIsNone(result["agent_approval"])
            self.assertEqual(result["publisher_status"], "PENDING_HASH_BOUND_INDEPENDENT_APPROVALS")
            self.assertEqual(
                result["review_requests"],
                {
                    "seo_specialist": "PENDING",
                    "story_editor": "PENDING",
                    "audience_growth_agent": "PENDING",
                    "child_safety_reviewer": "PENDING",
                },
            )
            self.assertEqual(result["rights_validation_source"], "weekly_manifest.json")
            self.assertEqual(result["post_upload_review"]["agent"], POST_UPLOAD_REVIEWER)
            self.assertEqual(result["post_upload_review"]["status"], "PENDING")
            self.assertEqual(json.loads(report.read_text())["uploads_attempted"], 0)

    def test_idempotent_and_downgrades_authorization_without_schema_two_approval(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            candidates, queue, report = root / "c.json", root / "q.json", root / "r.json"
            item = {
                "release_type": "original", "chart_week": "2026-11-28",
                "territory": "global", "rank": 1, "artist": "KoalaTV Original",
                "track_title": "Song", "video_path": "v.mp4", "thumbnail_path": "t.png",
                "title": "Song", "description": "Chart recording.",
            }
            candidates.write_text(json.dumps({"releases": [item]}))
            previously_authorized = dict(
                item,
                release_authorized=True,
                agent_approval={"status": "approved"},
                rights_validation_source="weekly_manifest.json",
            )
            queue.write_text(json.dumps({"releases": [previously_authorized]}))
            self.assertEqual(prepare(candidates, queue, report), 0)
            result = json.loads(queue.read_text())["releases"]
            self.assertEqual(len(result), 1)
            self.assertIs(result[0]["release_authorized"], False)
            self.assertEqual(result[0]["publisher_status"], "PENDING_HASH_BOUND_INDEPENDENT_APPROVALS")
            self.assertEqual(json.loads(report.read_text())["added_to_review_queue"], 0)


if __name__ == "__main__":
    unittest.main()
