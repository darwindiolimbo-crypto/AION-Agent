import unittest
from unittest.mock import patch

import daily_production


class DailyProductionTests(unittest.TestCase):
    @patch("daily_production.ask", side_effect=[
        "SCRIPT OUTPUT", "STORYBOARD OUTPUT", "EDIT OUTPUT", "SAFETY OUTPUT",
        "METADATA OUTPUT\\nDECISION: APPROVED",
        "STORY REVIEW\\nDECISION: APPROVED",
        "GROWTH REVIEW\\nDECISION: APPROVED"
    ])
    def test_episode_pipeline_runs_four_specialists_in_sequence(self, mocked_ask):
        result = daily_production.build_episode("2026-11-29", 1)
        self.assertIn("SCRIPT OUTPUT", result)
        self.assertIn("STORYBOARD OUTPUT", result)
        self.assertIn("EDIT OUTPUT", result)
        self.assertIn("SAFETY OUTPUT", result)
        self.assertIn("METADATA OUTPUT", result)\n        self.assertIn("STORY REVIEW", result)\n        self.assertIn("GROWTH REVIEW", result)\n        self.assertIn("AGENT REVIEWS PASSED", result)\n        self.assertEqual(mocked_ask.call_count, 7)
        self.assertTrue(all(call.kwargs["provider"] == "openrouter"
                            for call in mocked_ask.call_args_list))

    def test_daily_target_is_two_episodes_with_four_parts(self):
        self.assertEqual(daily_production.EPISODES_PER_DAY, 2)
        self.assertEqual(daily_production.PARTS_PER_EPISODE, 4)


if __name__ == "__main__":
    unittest.main()
