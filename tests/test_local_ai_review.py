import unittest
from modules.departments.local_ai_review import ROLE_PROMPTS, _extract_json, run_four_reviews


class LocalAIReviewTests(unittest.TestCase):
    def test_four_distinct_review_roles_exist(self):
        self.assertEqual(
            set(ROLE_PROMPTS),
            {"seo_specialist", "story_editor", "audience_growth_agent", "child_safety_reviewer"},
        )
        self.assertEqual(len(set(ROLE_PROMPTS.values())), 4)

    def test_extracts_json_and_rejects_invalid_output(self):
        result = _extract_json('prefix\n```json\n{"decision":"APPROVE","reasons":[]}\n```')
        self.assertEqual(result["decision"], "APPROVE")
        with self.assertRaises(ValueError):
            _extract_json("not a review")

    def test_extracts_json_with_surrounding_text(self):
        result = _extract_json('review result: {"decision":"REJECT","reasons":["unsafe"],"summary":"blocked"}')
        self.assertEqual(result["decision"], "REJECT")
        self.assertEqual(result["reasons"], ["unsafe"])

    def test_missing_local_model_fails_closed(self):
        class Episode:
            episode_id = "test"
        with self.assertRaisesRegex(RuntimeError, "model is missing"):
            run_four_reviews(Episode(), model_path="/definitely/not/a/model.gguf")


if __name__ == "__main__":
    unittest.main()
