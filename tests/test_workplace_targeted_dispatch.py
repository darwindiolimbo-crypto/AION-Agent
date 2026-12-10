import os
import unittest
from unittest.mock import Mock, patch

from fastapi import HTTPException

from web import workplace


class TargetedTaskDispatchTests(unittest.TestCase):
    def test_worker_environment_preserves_exact_task_filter_and_restores(self):
        keys = (
            "AION_TASK_IDS", "AION_EXCLUDE_TASK_IDS", "AION_MAX_TASKS_PER_RUN",
            "AION_MAX_SPECIALISTS_PER_TASK", "AION_WORKER_LOCK_PATH", "AION_ALLOW_PAID",
        )
        previous = {key: os.environ.get(key) for key in keys}
        try:
            os.environ["AION_TASK_IDS"] = "88"
            old = workplace._apply_worker_environment((42,))
            self.assertEqual(os.environ["AION_TASK_IDS"], "42")
            self.assertEqual(os.environ["AION_MAX_TASKS_PER_RUN"], "1")
            self.assertEqual(os.environ["AION_EXCLUDE_TASK_IDS"], "5,34")
            self.assertEqual(os.environ["AION_ALLOW_PAID"], "false")
            workplace._restore_worker_environment(old)
            self.assertEqual(os.environ.get("AION_TASK_IDS"), "88")
        finally:
            workplace._restore_worker_environment(previous)

    def test_targeted_dispatch_runs_live_gemini_preflight_and_starts_only_requested_id(self):
        task = {
            "id": 42,
            "status": "pending",
            "description": "Roblox story-game episode task",
            "assigned_agents": ["scriptwriter", "scene_producer", "gemini_monitor"],
            "depends_on": [],
        }
        thread = Mock()
        receipt = {
            "text": "AION_GEMINI_PREFLIGHT_OK",
            "provider": "gemini",
            "model": "gemini-test-model",
            "request_id": "request-123",
            "latency_ms": 42,
        }
        with patch.object(workplace.brain, "load_local_env"), \
             patch.object(workplace.brain, "configured", return_value=True), \
             patch.object(workplace.brain, "ask_with_metadata", return_value=receipt) as preflight, \
             patch.object(workplace, "local_worker_enabled", return_value=True), \
             patch.object(workplace, "tasks_snapshot", return_value=[task]), \
             patch.object(workplace, "claim_worker", return_value=(True, {})), \
             patch.object(workplace, "finish_worker") as finish, \
             patch.object(workplace, "write_json") as save, \
             patch.object(workplace.threading, "Thread", return_value=thread) as thread_factory, \
             patch.object(workplace, "worker_snapshot", return_value={"status": "running"}):
            result = workplace.run_targeted_task(42, "test-owner")

        self.assertTrue(result["started"])
        self.assertEqual(result["task_filter"], [42])
        self.assertEqual(result["gemini_preflight"]["request_id"], "request-123")
        preflight.assert_called_once()
        self.assertEqual(preflight.call_args.kwargs["provider"], "gemini")
        args = thread_factory.call_args.kwargs["args"]
        self.assertEqual(args[1], (42,))
        thread.start.assert_called_once_with()
        save.assert_called_once()
        finish.assert_not_called()

    def test_failed_gemini_preflight_does_not_start_worker(self):
        task = {"id": 42, "status": "pending", "description": "Roblox story-game episode task", "depends_on": []}
        with patch.object(workplace.brain, "load_local_env"), \
             patch.object(workplace.brain, "configured", return_value=True), \
             patch.object(workplace.brain, "ask_with_metadata", side_effect=RuntimeError("provider unavailable")), \
             patch.object(workplace, "local_worker_enabled", return_value=True), \
             patch.object(workplace, "tasks_snapshot", return_value=[task]), \
             patch.object(workplace, "claim_worker", return_value=(True, {})), \
             patch.object(workplace, "finish_worker") as finish, \
             patch.object(workplace.threading, "Thread") as thread_factory:
            with self.assertRaises(HTTPException) as raised:
                workplace.run_targeted_task(42, "test-owner")

        self.assertEqual(raised.exception.status_code, 502)
        self.assertIn("was not dispatched", raised.exception.detail)
        finish.assert_called_once()
        thread_factory.assert_not_called()

    def test_non_pending_task_is_not_dispatched(self):
        task = {"id": 42, "status": "in_progress", "description": "Roblox story-game episode task"}
        with patch.object(workplace.brain, "load_local_env"), \
             patch.object(workplace, "local_worker_enabled", return_value=True), \
             patch.object(workplace.brain, "configured", return_value=True), \
             patch.object(workplace, "tasks_snapshot", return_value=[task]), \
             patch.object(workplace, "claim_worker") as claim:
            with self.assertRaises(HTTPException) as raised:
                workplace.run_targeted_task(42, "test-owner")
        self.assertEqual(raised.exception.status_code, 409)
        claim.assert_not_called()


if __name__ == "__main__":
    unittest.main()
