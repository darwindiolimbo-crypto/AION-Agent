"""Regression checks for hourly Gemini autonomy-policy injection."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class GeminiAutonomyInjectionTests(unittest.TestCase):
    def test_canonical_autonomy_policy_exists_and_has_decision_loop(self):
        policy = ROOT / "memory" / "AION_AUTONOMOUS_OPERATING_STANDARD.md"
        self.assertTrue(policy.is_file())
        content = policy.read_text(encoding="utf-8")
        for phrase in (
            "inspect before asking",
            "decide independently",
            "Coordinate specialists",
            "Verify the real outcome",
            "Repair and learn",
        ):
            self.assertIn(phrase.lower(), content.lower())

    def test_hourly_monitor_loads_and_supplies_autonomy_policy(self):
        source = (ROOT / "scripts" / "koalatv_gemini_monitor.py").read_text(encoding="utf-8")
        self.assertIn("AUTONOMY_POLICY_PATH", source)
        self.assertIn("autonomy_policy = (AUTONOMY_POLICY_PATH.read_text", source)
        self.assertIn("return tasks, policy, autonomy_policy, workflows, issue", source)
        self.assertIn("tasks, policy, autonomy_policy, workflows, issue = collect()", source)
        self.assertIn("MANDATORY AION AUTONOMY STANDARD", source)
        self.assertIn("Mandatory AION autonomy standard missing or empty", source)
        self.assertIn("Mandatory KoalaTV operating policy missing or empty", source)

    def test_gemini_attempt_and_success_are_distinguishable_in_logs(self):
        source = (ROOT / "scripts" / "koalatv_gemini_monitor.py").read_text(encoding="utf-8")
        self.assertIn("AI_PROVIDER_ATTEMPT provider=Gemini", source)
        self.assertIn("AI_PROVIDER_SUCCESS provider=Gemini", source)
        self.assertIn("AI_PROVIDER_FAILURE provider=Gemini", source)

    def test_gemini_and_fallback_system_prompts_enforce_autonomy(self):
        source = (ROOT / "scripts" / "koalatv_gemini_monitor.py").read_text(encoding="utf-8")
        self.assertGreaterEqual(source.count("hourly autonomous KoalaTV supervisor"), 2)
        self.assertIn("coordinate available agents", source)
        self.assertIn("verify real outcomes", source)
        self.assertIn("record lessons", source)
        self.assertIn("Ask only for genuinely missing information", source)


if __name__ == "__main__":
    unittest.main()
