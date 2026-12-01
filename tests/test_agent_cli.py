import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import agent


class AgentCliTests(unittest.TestCase):
    def test_log_creates_missing_logs_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            log_path = Path(temp) / "logs" / "agent.log"
            with patch.object(agent, "LOG_FILE", str(log_path)):
                agent.log("CLI smoke test")
            self.assertIn("CLI smoke test", log_path.read_text(encoding="utf-8"))

    def test_add_task_handles_legacy_task_records(self):
        with tempfile.TemporaryDirectory() as temp:
            task_path = Path(temp) / "tasks.json"
            task_path.write_text(json.dumps([{"id": "7"}, {"id": 2, "description": "legacy"}]), encoding="utf-8")
            with patch.object(agent, "TASK_FILE", str(task_path)), patch.object(agent, "LOG_FILE", str(Path(temp) / "logs" / "agent.log")):
                with contextlib.redirect_stdout(io.StringIO()):
                    agent.add_task("new CLI task")
            tasks = json.loads(task_path.read_text(encoding="utf-8"))
            self.assertEqual(tasks[-1]["id"], 8)
            self.assertEqual(tasks[-1]["status"], "pending")

    def test_approve_records_decision_and_requeues_review_task(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            data = root / "data"
            data.mkdir()
            task_path = data / "tasks.json"
            task_path.write_text(json.dumps([{"id": 12, "status": "review_required", "description": "Review me"}]), encoding="utf-8")
            with patch.object(agent, "ROOT", str(root)), patch.object(agent, "TASK_FILE", str(task_path)), patch.object(agent, "LOG_FILE", str(root / "logs" / "agent.log")):
                with contextlib.redirect_stdout(io.StringIO()):
                    agent.decide_task('12 "approved after review"', "approve")
            task = json.loads(task_path.read_text(encoding="utf-8"))[0]
            decisions = json.loads((data / "web_approval_decisions.json").read_text(encoding="utf-8"))
            self.assertEqual(task["status"], "pending")
            self.assertEqual(task["human_review"]["decision"], "approved")
            self.assertEqual(decisions[0]["task_id"], 12)
            self.assertEqual(decisions[0]["note"], "approved after review")

    def test_reject_does_not_requeue_task(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            data = root / "data"
            data.mkdir()
            task_path = data / "tasks.json"
            task_path.write_text(json.dumps([{"id": 13, "status": "review_required"}]), encoding="utf-8")
            with patch.object(agent, "ROOT", str(root)), patch.object(agent, "TASK_FILE", str(task_path)), patch.object(agent, "LOG_FILE", str(root / "logs" / "agent.log")):
                with contextlib.redirect_stdout(io.StringIO()):
                    agent.decide_task("13", "reject")
            task = json.loads(task_path.read_text(encoding="utf-8"))[0]
            self.assertEqual(task["status"], "rejected")


if __name__ == "__main__":
    unittest.main()
