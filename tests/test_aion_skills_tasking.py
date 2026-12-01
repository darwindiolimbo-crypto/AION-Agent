import unittest

from modules.skills.engine import select_skills, render_skill_context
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
