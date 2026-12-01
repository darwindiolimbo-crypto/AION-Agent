import unittest
from unittest.mock import patch

import cloud_worker


class GrowthTeamWorkerTests(unittest.TestCase):
    def test_task_filter_accepts_and_rejects_ids(self):
        self.assertEqual(cloud_worker.parse_task_id_filter("5,34"), {5, 34})
        with self.assertRaises(ValueError):
            cloud_worker.parse_task_id_filter("5,nope")
        with self.assertRaises(ValueError):
            cloud_worker.parse_task_id_filter("5,5")

    def test_growth_team_runs_before_account_manager(self):
        self.assertLess(
            cloud_worker.task_queue_priority({"id": 34}),
            cloud_worker.task_queue_priority({"id": 5}),
        )
        self.assertLess(
            cloud_worker.task_queue_priority({"id": 5}),
            cloud_worker.task_queue_priority({"id": 7}),
        )

    def test_immediate_task_runs_once_ahead_of_recurring_queue(self):
        immediate = {"id": 38, "priority": "P0", "immediate_execution": True}
        processed = {"id": 38, "priority": "P0", "immediate_execution": True,
                     "processed_at": "2026-12-01T11:00:00Z"}
        recurring = {"id": 4, "priority": "P0", "processed_at": "2026-12-01T11:05:00Z"}
        self.assertLess(cloud_worker.task_queue_priority(immediate),
                        cloud_worker.task_queue_priority(recurring))
        self.assertLess(cloud_worker.task_queue_priority(processed),
                        cloud_worker.task_queue_priority(recurring))

    def test_recurring_p0_tasks_rotate_by_last_execution(self):
        older = {"id": 38, "priority": "P0", "processed_at": "2026-12-01T10:00:00Z"}
        newer = {"id": 35, "priority": "P0", "processed_at": "2026-12-01T11:00:00Z"}
        self.assertLess(cloud_worker.task_queue_priority(older),
                        cloud_worker.task_queue_priority(newer))

    def test_account_manager_prompt_can_receive_same_cycle_team_report(self):
        with patch.object(cloud_worker, "load_supervisor_context", return_value="Verified channel baseline"):
            prompt = cloud_worker.make_prompt(
                5,
                "Account Manager daily task",
                {"department": "youtube", "assigned_agents": ["youtube_account_manager"]},
                "Task #34: nine role reports completed",
            )
        self.assertIn("LATEST SAME-CYCLE GROWTH TEAM OUTPUTS", prompt)
        self.assertIn("nine role reports completed", prompt)

    def test_role_prompt_is_tied_to_views_and_safe_outreach(self):
        prompt = cloud_worker.build_growth_role_prompt(
            {"description": "Daily growth task"},
            "creator_partnerships_agent",
            "Supervisor report freshness: FRESH",
        )
        self.assertIn("15,000 genuine YouTube views in 30 days", prompt)
        self.assertIn("publicly listed business contact", prompt)
        self.assertIn("Never send", prompt)
        self.assertIn("Made-for-Kids", prompt)

    def test_each_role_runs_independently_then_brain_synthesizes(self):
        task = {
            "id": 34,
            "department": "marketing",
            "assigned_agents": ["seo_specialist", "creator_partnerships_agent"],
            "description": "Daily viewer acquisition work",
        }
        with patch.object(cloud_worker, "load_supervisor_context", return_value="Verified analytics snapshot"), \
             patch.object(cloud_worker, "ask_with_metadata", side_effect=[
                 {"text": "SEO deliverable", "provider": "test", "model": "test"},
                 {"text": "Creator email draft", "provider": "test", "model": "test"},
                 {"text": "Ranked brain actions", "provider": "test", "model": "test"},
             ]) as ask:
            report = cloud_worker.process_growth_team_task(task)

        self.assertEqual(ask.call_count, 3)
        self.assertIn("## seo_specialist", report)
        self.assertIn("SEO deliverable", report)
        self.assertIn("## creator_partnerships_agent", report)
        self.assertIn("Creator email draft", report)
        self.assertIn("Ranked brain actions", report)
        self.assertIn("No email was sent", report)
        self.assertIn("15,000 genuine YouTube views in 30 days", report)


if __name__ == "__main__":
    unittest.main()
