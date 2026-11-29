import os
import unittest
from unittest.mock import patch
from modules.departments.local_ai_review import ROLE_PROMPTS, _extract_json, run_four_reviews


class LocalAIReviewTests(unittest.TestCase):
    def test_four_distinct_review_roles_exist(self):
        self.assertEqual(
            set(ROLE_PROMPTS),
            {"seo_specialist", "story_editor", "audience_growth_agent", "child_safety_reviewer"},
        )
        self.assertEqual(len(set(ROLE_PROMPTS.values())), 4)

    def test_extracts_json_and_rejects_invalid_output(self):
        result = _extract_json('prefix\n```json\n{"decision":"APPROVE","reasons":[],"summary":"Looks safe."}\n```')
        self.assertEqual(result["decision"], "APPROVE")
        with self.assertRaises(ValueError):
            _extract_json("not a review")

    def test_rejects_approval_with_unresolved_reasons(self):
        with self.assertRaisesRegex(ValueError, "unresolved reasons"):
            _extract_json('{"decision":"APPROVE","reasons":["unsafe"],"summary":"Concern remains"}')

    def test_rejects_missing_required_fields(self):
        with self.assertRaisesRegex(ValueError, "exactly"):
            _extract_json('{"decision":"APPROVE","reasons":[]}')

    def test_no_configured_free_provider_fails_closed(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "No free AI reviewer credentials"):
                run_four_reviews(object())


if __name__ == "__main__":
    unittest.main()
