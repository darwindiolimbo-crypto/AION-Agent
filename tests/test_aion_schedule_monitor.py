import unittest
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from scripts.aion_schedule_monitor import next_daily_occurrence, next_weekday_occurrence


class AionScheduleMonitorTests(unittest.TestCase):
    def test_daily_occurrence_is_within_next_day(self):
        now = datetime(2026, 11, 30, 0, 0, tzinfo=timezone.utc)
        due = next_daily_occurrence("08:45", "Asia/Manila", now)
        self.assertEqual(due.astimezone(ZoneInfo("Asia/Manila")).hour, 8)
        self.assertEqual(due.astimezone(ZoneInfo("Asia/Manila")).minute, 45)
        self.assertGreater(due, now)
        self.assertLessEqual((due - now).total_seconds(), 24 * 3600)

    def test_weekly_occurrence_is_next_monday(self):
        now = datetime(2026, 11, 30, 0, 0, tzinfo=timezone.utc)
        due = next_weekday_occurrence("Monday", "08:30", "Asia/Manila", now)
        local = due.astimezone(ZoneInfo("Asia/Manila"))
        self.assertEqual(local.weekday(), 0)
        self.assertEqual((local.hour, local.minute), (8, 30))
        self.assertGreater(due, now)


if __name__ == "__main__":
    unittest.main()
