import unittest
from unittest.mock import patch

from web.workplace import ApprovalDecision, decide_approval


class WorkplaceApprovalRoutingTests(unittest.TestCase):
    def test_approval_returns_task_to_pending_queue(self):
        tasks = [{"id": 28, "status": "review_required"}]
        decisions = []
        writes = []

        def write_json(path, value):
            writes.append((str(path), value))

        with patch("web.workplace.tasks_snapshot", return_value=tasks), \\
             patch("web.workplace.read_json", return_value=decisions), \\
             patch("web.workplace.write_json", side_effect=write_json), \\
             patch("web.workplace.now", return_value="2026-12-01T00:00:00+00:00"):
            result = decide_approval(
                28, ApprovalDecision(decision="approved", note="Proceed"),
                username="owner",
            )

        self.assertEqual(tasks[0]["status"], "pending")
        self.assertEqual(tasks[0]["human_review"]["execution_status"], "queued_for_worker")
        self.assertEqual(result["decision"]["decision"], "approved")
        self.assertIn("pending queue", result["notice"])
        self.assertEqual(len(writes), 2)

    def test_rejection_does_not_queue_task(self):
        tasks = [{"id": 29, "status": "review_required"}]
        decisions = []

        with patch("web.workplace.tasks_snapshot", return_value=tasks), \\
             patch("web.workplace.read_json", return_value=decisions), \\
             patch("web.workplace.write_json"), \\
             patch("web.workplace.now", return_value="2026-12-01T00:00:00+00:00"):
            result = decide_approval(
                29, ApprovalDecision(decision="rejected", note="Stop"),
                username="owner",
            )

        self.assertEqual(tasks[0]["status"], "rejected")
        self.assertEqual(result["decision"]["execution_status"], "rejected")


if __name__ == "__main__":
    unittest.main()
