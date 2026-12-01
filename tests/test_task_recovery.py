import unittest
from datetime import datetime, timezone, timedelta

from modules.task_recovery import (
    mark_task_dispatch_started,
    record_task_failure,
    task_is_dispatchable,
)


class TaskRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 1, 0, 0, tzinfo=timezone.utc)

    def test_pending_task_is_dispatchable(self):
        self.assertTrue(task_is_dispatchable({"status": "pending"}, self.now))

    def test_review_and_completed_tasks_are_never_auto_dispatched(self):
        for status in ("review_required", "completed", "rejected", "blocked", "in_progress"):
            self.assertFalse(task_is_dispatchable({"status": status}, self.now), status)

    def test_failed_task_waits_for_backoff(self):
        task = {"status": "failed", "recovery": {"failure_count": 1,
            "next_retry_at": (self.now + timedelta(minutes=15)).isoformat()}}
        self.assertFalse(task_is_dispatchable(task, self.now))
        self.assertTrue(task_is_dispatchable(task, self.now + timedelta(minutes=15)))

    def test_failure_backoff_grows_and_is_bounded(self):
        task = {"status": "in_progress"}
        expected = (15, 30, 60, 120)
        for count, minutes in enumerate(expected, 1):
            status = record_task_failure(task, "temporary error", self.now)
            self.assertEqual(status, "failed")
            due = datetime.fromisoformat(task["recovery"]["next_retry_at"].replace("Z", "+00:00"))
            self.assertEqual((due - self.now).total_seconds(), minutes * 60)

    def test_fifth_failure_escalates_to_blocked(self):
        task = {"status": "in_progress"}
        for _ in range(5):
            status = record_task_failure(task, "persistent error", self.now)
        self.assertEqual(status, "blocked")
        self.assertIsNone(task["recovery"]["next_retry_at"])
        self.assertIn("Human intervention", task["recovery"]["blocked_reason"])
        self.assertFalse(task_is_dispatchable(task, self.now + timedelta(days=10)))

    def test_dispatch_count_does_not_consume_failure_budget(self):
        task = {"status": "failed", "recovery": {"failure_count": 2}}
        mark_task_dispatch_started(task, self.now)
        self.assertEqual(task["recovery"]["dispatch_count"], 1)
        self.assertEqual(task["recovery"]["failure_count"], 2)


if __name__ == "__main__":
    unittest.main()
