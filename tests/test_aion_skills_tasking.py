import unittest

from modules.skills.engine import select_skills, render_skill_context, augment_system_prompt, SKILLS, RULES
from modules.tasking.policy import validate_task, dependencies_ready, is_terminal

class SkillRoutingTests(unittest.TestCase):
    def test_bug_routes_to_debug_tdd_and_verification(self):
        skills = select_skills({"title": "Fix broken worker retry", "description": "repair failed task"})
        self.assertIn("systematic-debugging", skills)
        self.assertIn("test-driven-development", skills)
        self.assertIn("verification-before-completion", skills)

    def test_feature_routes_to_brainstorming_and_plan(self):
        skills = select_skills({"title": "Implement new feature integration"})
        self.assertIn("brainstorming", skills)
        self.assertIn("writing-plans", skills)

    def test_unrelated_task_gets_bounded_bootstrap(self):
        skills = select_skills({"description": "Summarize this article"})
        self.assertEqual(skills, ["using-superpowers"])
        self.assertLessEqual(len(render_skill_context({"description": "x"})), 300)

    def test_agent_and_department_influence_routing(self):
        skills = select_skills({"description": "Run task"}, "python_developer", "engineering")
        self.assertIn("test-driven-development", skills)

    def test_every_registered_skill_has_a_routing_rule(self):
        self.assertEqual(set(RULES), set(SKILLS) - {"using-superpowers"})
        for skill, needles in RULES.items():
            with self.subTest(skill=skill):
                self.assertTrue(needles)
                self.assertIn(skill, select_skills({"description": needles[0]}))

    def test_git_routing_enforces_main_only(self):
        skills = select_skills({"description": "sync the main branch only and commit the change"})
        self.assertIn("main-only-git-workflow", skills)
        self.assertIn("main-only-integration", skills)
        self.assertNotIn("using-git-worktrees", SKILLS)
        self.assertNotIn("finishing-a-development-branch", SKILLS)

    def test_owner_policy_is_always_injected(self):
        prompt = augment_system_prompt("summarize a task")
        self.assertIn("main branch only", prompt)
        self.assertIn("Do not run smoke tests", prompt)
        self.assertIn("Preserve runtime records", prompt)

class TaskPolicyTests(unittest.TestCase):
    def test_validation_and_dependency_gate(self):
        task = {"id": 2, "description": "child", "status": "pending", "depends_on": [1]}
        self.assertEqual(validate_task(task), [])
        self.assertFalse(dependencies_ready(task, [{"id": 1, "status": "pending"}]))
        self.assertTrue(dependencies_ready(task, [{"id": 1, "status": "completed"}]))

    def test_invalid_status_and_self_dependency(self):
        self.assertTrue(validate_task({"id": 1, "description": "x", "status": "mystery"}))
        self.assertTrue(validate_task({"id": 1, "description": "x", "depends_on": [1]}))

    def test_terminal_states(self):
        self.assertTrue(is_terminal({"status": "completed"}))
        self.assertFalse(is_terminal({"status": "blocked"}))

if __name__ == "__main__":
    unittest.main()
