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
            task_file = Path(directory) / "tasks.json"
            task_file.write_text("[]", encoding="utf-8")
            with patch.object(queue_weekly_music, "TASKS", task_file), \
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
                    "lyric_video_producer",
                    "youtube_account_manager",
                    "youtube_publisher",
                ])

    def test_does_not_duplicate_same_week(self):
        with tempfile.TemporaryDirectory() as directory:
            task_file = Path(directory) / "tasks.json"
            task_file.write_text(json.dumps([{
                "id": 4, "department": "weekly_music",
                "week_key": datetime.now(timezone.utc).strftime("%G-W%V"),
                "status": "pending",
            }]), encoding="utf-8")
            with patch.object(queue_weekly_music, "TASKS", task_file):
                queue_weekly_music.main()
            self.assertEqual(len(json.loads(task_file.read_text(encoding="utf-8"))), 1)


if __name__ == "__main__":
    unittest.main()
