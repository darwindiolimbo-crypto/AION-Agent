import unittest
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from scripts.aion_schedule_monitor import collect_scheduled_events, next_daily_occurrence, next_weekday_occurrence


class AionScheduleMonitorTests(unittest.TestCase):
    def test_daily_occurrence_is_within_next_day(self):
        now = datetime(2026, 11, 30, 0, 0, tzinfo=timezone.utc)
        due = next_daily_occurrence("08:45", "Asia/Manila", now)
        self.assertEqual(due.astimezone(ZoneInfo("Asia/Manila")).hour, 8)
        self.assertEqual(due.astimezone(ZoneInfo("Asia/Manila")).minute, 45)
        self.assertGreater(due, now)
        self.assertLessEqual((due - now).total_seconds(), 24 * 3600)

    def test_task_weekly_schedule_is_included_in_next_24_hours(self):
        now = datetime(2026, 11, 30, 0, 0, tzinfo=timezone.utc)
        with TemporaryDirectory() as temp:
            with patch("scripts.aion_schedule_monitor.WORKFLOWS_DIR", Path(temp)):
                events = collect_scheduled_events(
                    {},
                    now,
                    [{"id": 4, "schedule": "Monday 08:30 Asia/Manila assignment"}],
                )
        task_events = [item for item in events if item.get("task_id") == 4]
        self.assertEqual(len(task_events), 1)
        self.assertEqual(task_events[0]["timezone"], "Asia/Manila")
        self.assertLessEqual(
            (datetime.fromisoformat(task_events[0]["due_at"]) - now).total_seconds(),
            24 * 3600,
        )

    def test_hourly_workflow_cron_lists_all_occurrences_in_window(self):
        now = datetime(2026, 11, 30, 16, 0, tzinfo=timezone.utc)
        with TemporaryDirectory() as temp:
            Path(temp, "hourly.yml").write_text('on:\n  schedule:\n    - cron: "17 * * * *"\n')
            with patch("scripts.aion_schedule_monitor.WORKFLOWS_DIR", Path(temp)):
                events = collect_scheduled_events({}, now, [])
        hourly = [item for item in events if item.get("cron") == "17 * * * *"]
        self.assertEqual(len(hourly), 24)

    def test_weekly_occurrence_is_next_monday(self):
        now = datetime(2026, 11, 30, 0, 0, tzinfo=timezone.utc)
        due = next_weekday_occurrence("Monday", "08:30", "Asia/Manila", now)
        local = due.astimezone(ZoneInfo("Asia/Manila"))
        self.assertEqual(local.weekday(), 0)
        self.assertEqual((local.hour, local.minute), (8, 30))
        self.assertGreater(due, now)


if __name__ == "__main__":
    unittest.main()
