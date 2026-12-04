import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import modules.agent_ops as agent_ops


class AgentOpsTests(unittest.TestCase):
    def test_records_full_output_and_status(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            task = {"id": 77}
            with patch.object(agent_ops, "ROOT", root), \
                 patch.object(agent_ops, "REPORTS", root / "reports"), \
                 patch.object(agent_ops, "RUNS_DIR", root / "reports" / "agent_runs"), \
                 patch.object(agent_ops, "LEDGER_PATH", root / "reports" / "agent_execution_ledger.jsonl"):
                path = agent_ops.record_agent_event(
                    task, "scriptwriter", "successful",
                    output="A complete handoff deliverable.",
                    provider="groq", model="test-model",
                )
                self.assertEqual(task["agent_statuses"]["scriptwriter"]["status"], "successful")
                saved = (root / path).read_text(encoding="utf-8")
                self.assertIn("A complete handoff deliverable.", saved)
                self.assertIn("Status: SUCCESSFUL", saved)
                events = [
                    json.loads(line)
                    for line in (root / "reports" / "agent_execution_ledger.jsonl").read_text().splitlines()
                ]
                self.assertEqual(events[0]["status"], "successful")
                self.assertEqual(events[0]["provider"], "groq")

    def test_weekly_music_execution_receipt_is_only_responded(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            task = {"id": 80, "department": "weekly_music"}
            with patch.object(agent_ops, "ROOT", root), \
                 patch.object(agent_ops, "REPORTS", root / "reports"), \
                 patch.object(agent_ops, "RUNS_DIR", root / "reports" / "agent_runs"), \
                 patch.object(agent_ops, "LEDGER_PATH", root / "reports" / "agent_execution_ledger.jsonl"):
                path = agent_ops.record_agent_event(
                    task, "task_completion_auditor", "successful",
                    output="Audit response: no media or approvals.",
                    provider="gemini", model="gemini-test",
                )
                self.assertEqual(
                    task["agent_statuses"]["task_completion_auditor"]["status"],
                    "responded",
                )
                saved = (root / path).read_text(encoding="utf-8")
                self.assertIn("Status: RESPONDED", saved)
                self.assertIn("deliverable not independently verified", saved)
                events = [
                    json.loads(line)
                    for line in (root / "reports" / "agent_execution_ledger.jsonl").read_text().splitlines()
                ]
                self.assertEqual(events[0]["status"], "responded")
                self.assertEqual(
                    events[0]["status_semantics"],
                    "response_received_deliverable_not_verified",
                )

    def test_handoff_context_includes_prior_agent_output(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            task = {"id": 78}
            with patch.object(agent_ops, "ROOT", root), \
                 patch.object(agent_ops, "REPORTS", root / "reports"), \
                 patch.object(agent_ops, "RUNS_DIR", root / "reports" / "agent_runs"), \
                 patch.object(agent_ops, "LEDGER_PATH", root / "reports" / "agent_execution_ledger.jsonl"):
                agent_ops.record_agent_event(
                    task, "researcher", "passed", output="Verified research finding."
                )
                handoff = agent_ops.build_handoff_context(task, "scriptwriter")
                self.assertIn("researcher", handoff)
                self.assertIn("Verified research finding.", handoff)

    def test_preflight_keeps_agents_pending_when_provider_is_missing(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            tasks = [{"id": 79, "status": "pending", "assigned_agents": ["tester"]}]
            with patch.object(agent_ops, "ROOT", root), \
                 patch.object(agent_ops, "REPORTS", root / "reports"), \
                 patch.object(agent_ops, "RUNS_DIR", root / "reports" / "agent_runs"), \
                 patch.object(agent_ops, "LEDGER_PATH", root / "reports" / "agent_execution_ledger.jsonl"):
                agent_ops.preflight_pending_agent_logs(tasks, "No free AI key")
                self.assertEqual(tasks[0]["agent_statuses"]["tester"]["status"], "pending")
                self.assertIn("No free AI key", tasks[0]["agent_statuses"]["tester"]["error"])


if __name__ == "__main__":
    unittest.main()
