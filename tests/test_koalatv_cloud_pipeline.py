import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image
from koalatv_cloud_pipeline import build_episode, review, due_episodes, main


class KoalaTVCloudPipelineTests(unittest.TestCase):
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

    def test_retired_daily_episode_slots_are_never_dispatched(self):
        due = due_episodes(datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc))
        self.assertEqual(due, [])

    def test_legacy_pipeline_entrypoint_is_a_noop(self):
        self.assertEqual(main(), 0)


if __name__ == "__main__":
    unittest.main()
