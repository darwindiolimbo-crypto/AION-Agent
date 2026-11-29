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

    def test_due_schedule_catches_up_two_daily_slots(self):
        # 20:00 Manila on Nov 29; both Nov 29 slots and previous-day slots are due.
        due = due_episodes(datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc))
        self.assertIn(("2026-11-29", 1), [(d.isoformat(), s) for d, s in due])
        self.assertIn(("2026-11-29", 2), [(d.isoformat(), s) for d, s in due])


if __name__ == "__main__":
    unittest.main()


class KoalaSupervisorAuditTests(unittest.TestCase):
    def test_episode_rendition_requirements_match_owner_policy(self):
        from scripts.koalatv_supervisor import _expected_renditions
        self.assertEqual(_expected_renditions(1), ("shorts",))
        self.assertEqual(_expected_renditions(2), ("long", "shorts"))

    def test_upload_index_keeps_episode_two_renditions_separate(self):
        from scripts.koalatv_supervisor import _index_uploads_by_rendition
        uploads = [
            {"snippet": {"description": "[AION_EPISODE_ID:2026-11-29-E2]\n[AION_RENDITION:long]", "resourceId": {"videoId": "long-id"}}},
            {"snippet": {"description": "[AION_EPISODE_ID:2026-11-29-E2]\n[AION_RENDITION:shorts]", "resourceId": {"videoId": "short-id"}}},
        ]
        indexed = _index_uploads_by_rendition(uploads)
        self.assertEqual(indexed["2026-11-29-E2"], {"long": "long-id", "shorts": "short-id"})

    def test_legacy_upload_marker_is_never_mistaken_for_shorts(self):
        from scripts.koalatv_supervisor import _index_uploads_by_rendition
        uploads = [{"snippet": {"description": "[AION_EPISODE_ID:2026-11-29-E1]", "resourceId": {"videoId": "legacy-id"}}}]
        indexed = _index_uploads_by_rendition(uploads)
        self.assertEqual(indexed["2026-11-29-E1"], {"long": "legacy-id"})

    def test_legacy_primary_id_does_not_satisfy_episode_one_shorts(self):
        from scripts.koalatv_supervisor import _resolve_rendition_video_id
        self.assertIsNone(_resolve_rendition_video_id({"video_id": "old-id"}, "shorts", 1, {}))
        self.assertEqual(_resolve_rendition_video_id({"video_id": "old-id"}, "long", 2, {}), "old-id")

    def test_weekly_cadence_field_is_recognized(self):
        from scripts.koalatv_supervisor import _weekly_tasks
        tasks = [
            {"id": 4, "week_key": "2026-W48", "cadence": "weekly", "schedule": "Monday 08:30 Asia/Manila"},
            {"id": 5, "week_key": "2026-W48", "schedule": "daily"},
            {"id": 6, "week_key": "2026-W47", "cadence": "weekly"},
        ]
        self.assertEqual([task["id"] for task in _weekly_tasks(tasks, "2026-W48")], [4])
