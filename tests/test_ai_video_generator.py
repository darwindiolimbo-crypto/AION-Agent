import unittest

from scripts.ai_video_generator import _replace


class ComfyUIWorkflowTemplateTests(unittest.TestCase):
    def test_replaces_positive_and_negative_prompt_placeholders(self):
        workflow = {
            "1": {"inputs": {"text": "{{PROMPT}}"}},
            "2": {"inputs": {"text": "{{NEGATIVE_PROMPT}}"}},
        }
        result = _replace(workflow, "a lighthouse at dusk", "text, flicker")
        self.assertEqual(result["1"]["inputs"]["text"], "a lighthouse at dusk")
        self.assertEqual(result["2"]["inputs"]["text"], "text, flicker")

    def test_replaces_nested_values_without_mutating_original(self):
        workflow = {"node": {"inputs": {"text": "{{PROMPT}}"}}}
        result = _replace(workflow, "ocean", "")
        self.assertEqual(workflow["node"]["inputs"]["text"], "{{PROMPT}}")
        self.assertEqual(result["node"]["inputs"]["text"], "ocean")


if __name__ == "__main__":
    unittest.main()
