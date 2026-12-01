import unittest
from datetime import datetime, timezone

from cloud_worker import task_is_due


class CloudWorkerScheduleGateTests(unittest.TestCase):
    def test_tasks_without_gate_are_immediately_eligible(self):
        now = datetime(2026, 12, 1, 0, 0, tzinfo=timezone.utc)
        self.assertTrue(task_is_due({"id": 1}, now))

    def test_future_local_gate_is_not_eligible_early(self):
        now = datetime(2026, 12, 1, 0, 29, tzinfo=timezone.utc)
        task = {"id": 2, "not_before": "2026-12-01T08:30:00+08:00"}
        self.assertFalse(task_is_due(task, now))
        self.assertTrue(task_is_due(task, datetime(2026, 12, 1, 0, 30, tzinfo=timezone.utc)))

    def test_invalid_or_timezone_naive_gate_fails_closed(self):
        now = datetime(2026, 12, 1, 0, 0, tzinfo=timezone.utc)
        self.assertFalse(task_is_due({"not_before": "not-a-date"}, now))
        self.assertFalse(task_is_due({"not_before": "2026-12-01T08:30:00"}, now))


if __name__ == "__main__":
    unittest.main()
