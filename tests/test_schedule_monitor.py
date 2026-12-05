import unittest
from datetime import datetime, timezone

from scripts import aion_schedule_monitor as monitor


class ScheduleMonitorOverdueTests(unittest.TestCase):
    def test_reports_missed_weekly_music_stages_in_previous_24_hours(self):
        now = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)  # Monday 20:00 Manila
        inventory = {
            "daily_cycle": {},
            "active_scope": {
                "pause_all_other_departments": True,
                "active_departments": ["weekly_music"],
                "allowed_task_ids": [4],
            },
            "agents": [
                {
                    "id": "lyric_video_producer",
                    "title": "Lyric Video Creative Producer",
                    "schedule": "Monday 09:00 Asia/Manila",
                }
            ],
        }
        tasks = [
            {
                "id": 4,
                "department": "weekly_music",
                "schedule": (
                    "Monday 08:30 Asia/Manila chart research; "
                    "Monday 08:45 Asia/Manila rights clearance; "
                    "Monday 09:00 Asia/Manila production"
                ),
            }
        ]

        events = monitor.collect_overdue_scheduled_events(inventory, now, tasks)
        owners = {(item.get("agent_id"), item.get("task_id")) for item in events}

        self.assertIn(("lyric_video_producer", None), owners)
        self.assertIn((None, 4), owners)
        self.assertEqual(len(events), 4)
        self.assertTrue(all(item["schedule_status"] == "overdue" for item in events))

    def test_does_not_report_last_weeks_occurrence_as_overdue(self):
        now = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)  # Tuesday 20:00 Manila
        inventory = {
            "daily_cycle": {},
            "active_scope": {
                "pause_all_other_departments": True,
                "active_departments": ["weekly_music"],
                "allowed_task_ids": [4],
            },
            "agents": [
                {"id": "weekly_agent", "schedule": "Monday 08:30 Asia/Manila"}
            ],
        }
        self.assertEqual(monitor.collect_overdue_scheduled_events(inventory, now, []), [])


if __name__ == "__main__":
    unittest.main()
