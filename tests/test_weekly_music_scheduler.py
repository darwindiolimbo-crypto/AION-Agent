import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from scripts import queue_weekly_music


class WeeklyMusicSchedulerTests(unittest.TestCase):
    def test_queues_one_assigned_weekly_task(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            task_file = root / "tasks.json"
            (root / "data").mkdir()
            task_file.write_text("[]", encoding="utf-8")
            (root / "data" / "active_task_scope.json").write_text(json.dumps({
                "pause_all_other_departments": False,
                "active_departments": ["weekly_music"],
                "allowed_task_ids": [],
            }), encoding="utf-8")
            with patch.object(queue_weekly_music, "ROOT", root), \
                 patch.object(queue_weekly_music, "TASKS", task_file), \
                 patch.object(queue_weekly_music, "datetime") as clock:
                clock.now.return_value = datetime(2026, 11, 30, 0, 30, tzinfo=timezone.utc)
                clock.side_effect = datetime
                queue_weekly_music.main()
                tasks = json.loads(task_file.read_text(encoding="utf-8"))
                self.assertEqual(len(tasks), 1)
                self.assertEqual(tasks[0]["department"], "weekly_music")
                self.assertEqual(tasks[0]["week_key"], "2026-W49")
                self.assertEqual(tasks[0]["assigned_agents"], [
                    "music_chart_researcher",
                    "music_rights_clearance",
                    "music_producer",
                    "lyric_video_producer",
                    "lyrics_source_agent",
                    "lyrics_audio_sync_agent",
                    "lyrics_scrutiny_agent",
                    "music_video_editor",
                    "gemini_monitor",
                    "aion_developer_repair",
                    "youtube_account_manager",
                    "youtube_copyright_guardian",
                    "youtube_publisher",
                    "seo_specialist",
                    "story_editor",
                    "audience_growth_agent",
                    "child_safety_reviewer",
                    "task_completion_auditor",
                ])

    def test_strict_owner_scope_does_not_create_a_new_weekly_task(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            task_file = root / "tasks.json"
            (root / "data").mkdir()
            task_file.write_text("[]", encoding="utf-8")
            (root / "data" / "active_task_scope.json").write_text(json.dumps({
                "pause_all_other_departments": True,
                "active_departments": ["weekly_music"],
                "allowed_task_ids": [4],
            }), encoding="utf-8")
            with patch.object(queue_weekly_music, "ROOT", root), \
                 patch.object(queue_weekly_music, "TASKS", task_file):
                queue_weekly_music.main()
            self.assertEqual(json.loads(task_file.read_text(encoding="utf-8")), [])

    def test_does_not_duplicate_same_week(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            task_file = root / "tasks.json"
            (root / "data").mkdir()
            task_file.write_text(json.dumps([{
                "id": 4, "department": "weekly_music",
                "week_key": datetime.now(timezone.utc).strftime("%G-W%V"),
                "status": "pending",
            }]), encoding="utf-8")
            (root / "data" / "active_task_scope.json").write_text(json.dumps({
                "pause_all_other_departments": False,
                "active_departments": ["weekly_music"],
                "allowed_task_ids": [],
            }), encoding="utf-8")
            with patch.object(queue_weekly_music, "ROOT", root), \
                 patch.object(queue_weekly_music, "TASKS", task_file):
                queue_weekly_music.main()
            self.assertEqual(len(json.loads(task_file.read_text(encoding="utf-8"))), 1)


if __name__ == "__main__":
    unittest.main()
