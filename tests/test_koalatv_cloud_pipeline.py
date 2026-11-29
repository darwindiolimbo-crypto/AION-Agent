import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image
from koalatv_cloud_pipeline import build_episode, review, due_episodes


class KoalaTVCloudPipelineTests(unittest.TestCase):
    def test_episode_has_four_original_scenes_and_metadata_marker(self):
        from datetime import date
        episode = build_episode(date(2026, 11, 29), 2)
        self.assertEqual(len(episode.scenes), 4)
        self.assertIn("[AION_EPISODE_ID:2026-11-29-E2]", episode.description)
        self.assertIn("© KoalaTV 2026", episode.description)
        self.assertIn("All rights reserved", episode.description)
        self.assertEqual(episode.category_id, "1")
        self.assertTrue(all(scene["narration"] for scene in episode.scenes))

    def test_four_hash_bound_reviewers_approve_exact_video_and_thumbnail(self):
        from datetime import date
        episode = build_episode(date(2026, 11, 29), 1)
        with tempfile.TemporaryDirectory() as temp:
            video = Path(temp) / "episode.mp4"
            video.write_bytes(b"fake rendered mp4 bytes" * 100)
            thumb = Path(temp) / "thumbnail.jpg"
            Image.new("RGB", (1280, 720), "skyblue").save(thumb, "JPEG")
            (Path(temp) / "av_sync_report.json").write_text(
                '{"status":"passed","scene_checks":[],"final_video_check":{"status":"passed"}}',
                encoding="utf-8",
            )
            approval = review(episode, video, thumb)
            self.assertEqual(approval["status"], "approved")
            self.assertEqual(set(approval["approvals"].values()), {"approved"})
            self.assertEqual(len(approval["file_sha256"]), 64)
            self.assertEqual(len(approval["metadata_sha256"]), 64)
            thumb.write_bytes(thumb.read_bytes() + b"tampered")
            from modules.departments.metadata_workflow import validate_agent_approval
            with self.assertRaisesRegex(ValueError, "thumbnail"):
                validate_agent_approval(
                    approval, video, episode.title, episode.description,
                    episode.category_id, episode.tags, thumbnail_path=thumb
                )

    def test_short_has_distinct_metadata_and_own_hash_bound_approval(self):
        from datetime import date
        from koalatv_cloud_pipeline import build_short_episode
        episode = build_episode(date(2026, 11, 29), 1)
        short = build_short_episode(episode)
        self.assertIn("#Shorts", short.title)
        self.assertIn("[AION_SHORT_ID:2026-11-29-E1-S1]", short.description)
        self.assertIn("© KoalaTV 2026", short.description)
        self.assertNotEqual(short.description, episode.description)
        self.assertNotEqual(short.title, episode.title)
        with tempfile.TemporaryDirectory() as temp:
            video = Path(temp) / "short.mp4"
            video.write_bytes(b"fake vertical short video bytes" * 100)
            cover = Path(temp) / "short_cover.jpg"
            Image.new("RGB", (720, 1280), "skyblue").save(cover, "JPEG")
            (Path(temp) / "av_sync_report.json").write_text(
                '{"status":"passed","scene_checks":[],"final_video_check":{"status":"passed"}}',
                encoding="utf-8",
            )
            approval = review(short, video, cover)
            self.assertEqual(approval["status"], "approved")
            self.assertEqual(set(approval["approvals"].values()), {"approved"})
            self.assertEqual(approval["file_sha256"], __import__("hashlib").sha256(video.read_bytes()).hexdigest())

    def test_due_schedule_catches_up_two_daily_slots(self):
        # 20:00 Manila on Nov 29; both Nov 29 slots and previous-day slots are due.
        due = due_episodes(datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc))
        self.assertIn(("2026-11-29", 1), [(d.isoformat(), s) for d, s in due])
        self.assertIn(("2026-11-29", 2), [(d.isoformat(), s) for d, s in due])


if __name__ == "__main__":
    unittest.main()
