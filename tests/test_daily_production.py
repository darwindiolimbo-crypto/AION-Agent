import unittest
from unittest.mock import patch

import daily_production


class DailyProductionTests(unittest.TestCase):
    @patch("daily_production.ask", side_effect=[
        "SCRIPT OUTPUT",
        "STORYBOARD OUTPUT",
        "EDIT OUTPUT",
        "SAFETY REVIEW\\nDECISION: APPROVED",
        "METADATA OUTPUT\\nDECISION: APPROVED",
        "STORY REVIEW\\nDECISION: APPROVED",
        "GROWTH REVIEW\\nDECISION: APPROVED",
    ])
    def test_episode_pipeline_runs_specialists_in_sequence(self, mocked_ask):
        result = daily_production.build_episode("2026-11-29", 1)
        for expected in (
            "SCRIPT OUTPUT", "STORYBOARD OUTPUT", "EDIT OUTPUT",
            "SAFETY REVIEW", "METADATA OUTPUT", "STORY REVIEW",
            "GROWTH REVIEW", "AGENT REVIEWS PASSED",
        ):
            self.assertIn(expected, result)
        self.assertEqual(mocked_ask.call_count, 7)
        self.assertTrue(all(call.kwargs["provider"] == "gemini"
                            for call in mocked_ask.call_args_list))
        self.assertTrue(all("mischievous little koala" in call.args[0].lower()
                            for call in mocked_ask.call_args_list))
        self.assertTrue(all("funny children's entertainment" in call.args[0].lower()
                            for call in mocked_ask.call_args_list))
        self.assertIn("SCRIPT OUTPUT", mocked_ask.call_args_list[1].args[0])
        self.assertIn("STORYBOARD OUTPUT", mocked_ask.call_args_list[2].args[0])

    @patch("daily_production.ask", side_effect=[
        "SCRIPT OUTPUT", "STORYBOARD OUTPUT", "EDIT OUTPUT",
        "SAFETY REVIEW\\nDECISION: REVISIONS REQUIRED",
        "METADATA OUTPUT\\nDECISION: APPROVED",
        "STORY REVIEW\\nDECISION: APPROVED",
        "GROWTH REVIEW\\nDECISION: APPROVED",
    ])
    def test_failed_safety_review_blocks_agent_approval(self, mocked_ask):
        result = daily_production.build_episode("2026-11-29", 1)
        self.assertIn("REVISIONS REQUIRED", result)
        self.assertNotIn("AGENT REVIEWS PASSED", result)

    def test_daily_target_is_two_episodes_with_four_parts(self):
        self.assertEqual(daily_production.EPISODES_PER_DAY, 2)
        self.assertEqual(daily_production.PARTS_PER_EPISODE, 4)


if __name__ == "__main__":
    unittest.main()
