import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from scripts import aion_schedule_monitor as monitor


class RobloxEpisodeScheduleMonitorTests(unittest.TestCase):
    def prepare(self, root):
        schedule = Path(root) / "production" / "roblox_story_game" / "episode_schedule.json"
        schedule.parent.mkdir(parents=True, exist_ok=True)
        schedule.write_text(json.dumps({
            "timezone": "Asia/Manila",
            "slots": [
                {"slot": "episode_1", "local_time": "09:00", "sequence": 1},
                {"slot": "episode_2", "local_time": "18:00", "sequence": 2},
            ],
        }), encoding="utf-8")
        return schedule

    def test_reports_missed_roblox_episode_slots(self):
        now = datetime(2026, 12, 11, 11, 0, tzinfo=timezone.utc)
        with tempfile.TemporaryDirectory() as root:
            self.prepare(root)
            with patch.object(monitor, "ROOT", Path(root)), \
                 patch.object(monitor, "WORKFLOWS_DIR", Path(root) / ".github" / "workflows"):
                events = monitor.collect_overdue_scheduled_events({}, now, [], workflow_runs=[])
        slots = {event.get("episode_slot") for event in events if event.get("episode_slot")}
        self.assertEqual(slots, {"episode_1", "episode_2"})

    def test_does_not_report_materialized_episode_slots_as_missed(self):
        now = datetime(2026, 12, 11, 11, 0, tzinfo=timezone.utc)
        tasks = [
            {"id": 202612111, "idempotency_key": "2026-12-11/episode_1", "status": "review_required"},
            {"id": 202612112, "idempotency_key": "2026-12-11/episode_2", "status": "pending"},
        ]
        with tempfile.TemporaryDirectory() as root:
            self.prepare(root)
            with patch.object(monitor, "ROOT", Path(root)), \
                 patch.object(monitor, "WORKFLOWS_DIR", Path(root) / ".github" / "workflows"):
                events = monitor.collect_overdue_scheduled_events({}, now, tasks, workflow_runs=[])
        self.assertEqual([event for event in events if event.get("episode_slot")], [])


if __name__ == "__main__":
    unittest.main()
