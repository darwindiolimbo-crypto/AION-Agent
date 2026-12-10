import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import roblox_story_game_scheduler as scheduler


class RobloxStoryGameSchedulerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.tasks = self.root / "data" / "tasks.json"
        self.scope = self.root / "data" / "active_task_scope.json"
        self.template = self.root / "data" / "task_state" / "task_42.json"
        self.schedule = self.root / "production" / "roblox_story_game" / "episode_schedule.json"
        self.output = self.root / "github-output.txt"
        self.tasks.parent.mkdir(parents=True)
        self.template.parent.mkdir(parents=True)
        self.schedule.parent.mkdir(parents=True)
        self.tasks.write_text("[]", encoding="utf-8")
        self.scope.write_text(json.dumps({
            "pause_all_other_departments": True,
            "active_departments": ["roblox_story_game"],
            "allowed_task_ids": [42],
        }), encoding="utf-8")
        self.template.write_text(json.dumps({
            "id": 42,
            "department": "roblox_story_game",
            "assigned_agents": ["scriptwriter", "scene_producer", "video_editor", "task_supervisor"],
            "description": "Create a complete funny Roblox story episode.",
        }), encoding="utf-8")
        self.schedule.write_text(json.dumps({
            "timezone": "Asia/Manila",
            "slots": [
                {"slot": "episode_1", "sequence": 1, "local_time": "09:00"},
                {"slot": "episode_2", "sequence": 2, "local_time": "18:00"},
            ],
        }), encoding="utf-8")
        self.patches = [
            patch.object(scheduler, "TASKS_PATH", self.tasks),
            patch.object(scheduler, "SCOPE_PATH", self.scope),
            patch.object(scheduler, "TEMPLATE_PATH", self.template),
            patch.object(scheduler, "SCHEDULE_PATH", self.schedule),
        ]
        for item in self.patches:
            item.start()

    def tearDown(self):
        for item in reversed(self.patches):
            item.stop()
        self.temp.cleanup()

    def run_slot(self, slot):
        with patch.dict(os.environ, {
            "AION_EPISODE_SLOT": str(slot),
            "GITHUB_OUTPUT": str(self.output),
        }):
            scheduler.main()

    def test_two_slots_create_distinct_episode_tasks(self):
        self.run_slot(1)
        self.run_slot(2)
        tasks = json.loads(self.tasks.read_text(encoding="utf-8"))
        self.assertEqual(len(tasks), 2)
        self.assertEqual({task["episode_slot"] for task in tasks}, {"episode_1", "episode_2"})
        self.assertEqual({task["department"] for task in tasks}, {"roblox_story_game"})
        self.assertTrue(all(task["status"] == "pending" for task in tasks))
        self.assertTrue(all(task["production_complete"] is False for task in tasks))
        self.assertNotEqual(tasks[0]["id"], tasks[1]["id"])

    def test_repeated_slot_is_idempotent_and_reuses_existing_task(self):
        self.run_slot(1)
        first = json.loads(self.tasks.read_text(encoding="utf-8"))
        self.run_slot(1)
        second = json.loads(self.tasks.read_text(encoding="utf-8"))
        self.assertEqual(len(second), 1)
        self.assertEqual(first[0]["id"], second[0]["id"])
        self.assertEqual(first[0]["idempotency_key"], second[0]["idempotency_key"])

    def test_materialized_episode_is_added_to_strict_owner_scope(self):
        self.run_slot(2)
        scope = json.loads(self.scope.read_text(encoding="utf-8"))
        task = json.loads(self.tasks.read_text(encoding="utf-8"))[0]
        self.assertTrue(scope["pause_all_other_departments"])
        self.assertEqual(scope["active_departments"], ["roblox_story_game"])
        self.assertIn(task["id"], scope["allowed_task_ids"])
        self.assertIn(42, scope["allowed_task_ids"])


if __name__ == "__main__":
    unittest.main()
