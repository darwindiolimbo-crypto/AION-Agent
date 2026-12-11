import unittest
from unittest.mock import patch

import cloud_worker


class CloudWorkerAgentRecoveryTests(unittest.TestCase):
    def test_blocked_thumbnail_output_is_classified_as_failed(self):
        output = "- **Status:** `BLOCKED`\nThumbnail cannot be finalized."
        self.assertEqual(cloud_worker._agent_result_status("thumbnail_designer", output), "failed")

    def test_non_blocked_specialist_reply_is_not_mislabeled_done(self):
        self.assertEqual(
            cloud_worker._agent_result_status("seo_specialist", "Metadata request needs script context."),
            "responded",
        )

    def test_failed_receipt_preserves_original_and_repair_outputs(self):
        original = "- **Status:** `BLOCKED`\nMissing verified character art."
        repair = "Still blocked: no source assets were supplied."
        receipt = cloud_worker._format_failed_agent_output(original, repair)
        self.assertIn("ORIGINAL SPECIALIST OUTPUT", receipt)
        self.assertIn("Missing verified character art.", receipt)
        self.assertIn("RESPONSIBLE-AGENT REPAIR OUTPUT", receipt)
        self.assertIn("no source assets were supplied.", receipt)

    def test_failure_receipt_bounds_large_model_outputs(self):
        receipt = cloud_worker._format_failed_agent_output("A" * 13000, "B" * 13000)
        self.assertLessEqual(len(receipt), 24200)
        self.assertIn("A" * 12000, receipt)
        self.assertIn("B" * 12000, receipt)


    def test_opencode_dispatch_checks_task_with_active_scope_argument(self):
        task = {
            "id": 202612112,
            "department": "roblox_story_game",
            "assigned_agents": ["aion_developer_repair"],
        }
        scope = {
            "active_departments": ["roblox_story_game"],
            "allowed_task_ids": [202612112],
        }
        output = (
            "OPEN_CODE_REPAIR_REQUEST:\n"
            "Fix the exact failing call site.\n"
            "END_OPEN_CODE_REPAIR_REQUEST"
        )
        with patch("cloud_worker._read_json_file", return_value=scope):
            with patch.dict(cloud_worker.os.environ, {
                "AION_GITHUB_TOKEN": "",
                "GITHUB_TOKEN": "",
                "GITHUB_REPOSITORY": "",
            }):
                result = cloud_worker.dispatch_opencode_repair(task, output)
        self.assertEqual(result["status"], "blocked")
        self.assertIn("GitHub Actions dispatch permission", result["reason"])


if __name__ == "__main__":
    unittest.main()
