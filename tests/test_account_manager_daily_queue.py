import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from scripts import queue_account_manager_daily as queue_script


class AccountManagerDailyQueueTests(unittest.TestCase):
    def _configure(self, tmp, tasks_path):
        root = Path(tmp)
        scope_path = root / "data" / "active_task_scope.json"
        scope_path.parent.mkdir(parents=True, exist_ok=True)
        scope_path.write_text(json.dumps({
            "pause_all_other_departments": False,
            "active_departments": ["youtube"],
            "allowed_task_ids": [5],
        }), encoding="utf-8")
        return patch.object(queue_script, "TASKS", tasks_path), patch.object(queue_script, "ROOT", root)

    def test_requeues_task_5_only_and_keeps_task_assignment(self):
        with tempfile.TemporaryDirectory() as tmp:
            tasks_path = Path(tmp) / "tasks.json"
            tasks = [
                {"id": 4, "status": "review_required"},
                {"id": 5, "department": "youtube", "assigned_agents": ["youtube_account_manager"],
                 "status": "review_required", "report": "old.md", "processed_at": "yesterday"}
            ]
            tasks_path.write_text(json.dumps(tasks), encoding="utf-8")
            task_patch, root_patch = self._configure(tmp, tasks_path)
            with task_patch, root_patch:
                queue_script.main()
            saved = json.loads(tasks_path.read_text(encoding="utf-8"))
            self.assertEqual(saved[0]["status"], "review_required")
            self.assertEqual(saved[1]["status"], "pending")
            self.assertNotIn("report", saved[1])
            self.assertNotIn("processed_at", saved[1])
            self.assertIn("daily_cycle_queued_at", saved[1])

    def test_fails_when_task_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            tasks_path = Path(tmp) / "tasks.json"
            tasks_path.write_text(json.dumps([{"id": 4}]), encoding="utf-8")
            task_patch, root_patch = self._configure(tmp, tasks_path)
            with task_patch, root_patch:
                with self.assertRaises(SystemExit):
                    queue_script.main()


if __name__ == "__main__":
    unittest.main()
