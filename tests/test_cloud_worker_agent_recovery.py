import unittest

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
        self.assertLessEqual(len(receipt), 24000 + 100)
        self.assertIn("A" * 12000, receipt)
        self.assertIn("B" * 12000, receipt)


if __name__ == "__main__":
    unittest.main()
