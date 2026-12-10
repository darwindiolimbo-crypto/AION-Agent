import json
import unittest
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from scripts.aion_schedule_monitor import (
    collect_scheduled_events, collect_overdue_scheduled_events, collect_workflow_runs,
    next_daily_occurrence, next_weekday_occurrence,
)


class AionScheduleMonitorTests(unittest.TestCase):
    def prepare_root(self, root, slots=None):
        path = Path(root) / "production" / "roblox_story_game" / "episode_schedule.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({
            "timezone": "Asia/Manila",
            "slots": slots or [],
        }), encoding="utf-8")
        return path

    def test_daily_occurrence_is_within_next_day(self):
        now = datetime(2026, 11, 30, 0, 0, tzinfo=timezone.utc)
        due = next_daily_occurrence("08:45", "Asia/Manila", now)
        local = due.astimezone(ZoneInfo("Asia/Manila"))
        self.assertEqual((local.hour, local.minute), (8, 45))
        self.assertGreater(due, now)
        self.assertLessEqual((due - now).total_seconds(), 24 * 3600)

    def test_episode_slots_are_reported_at_09_and_18_manila(self):
        now = datetime(2026, 12, 11, 0, 0, tzinfo=timezone.utc)
        slots = [
            {"slot": "episode_1", "local_time": "09:00", "sequence": 1},
            {"slot": "episode_2", "local_time": "18:00", "sequence": 2},
        ]
        with TemporaryDirectory() as root:
            self.prepare_root(root, slots)
            with patch("scripts.aion_schedule_monitor.ROOT", Path(root)), \
                 patch("scripts.aion_schedule_monitor.WORKFLOWS_DIR", Path(root) / ".github" / "workflows"):
                events = collect_scheduled_events({}, now, [])
        episode_events = [item for item in events if item.get("episode_slot")]
        self.assertEqual({item["episode_slot"] for item in episode_events}, {"episode_1", "episode_2"})
        self.assertEqual(
            {item["due_at"] for item in episode_events},
            {"2026-12-11T01:00:00+00:00", "2026-12-11T10:00:00+00:00"},
        )

    def test_only_unmaterialized_episode_slot_is_reported_overdue(self):
        now = datetime(2026, 12, 11, 11, 0, tzinfo=timezone.utc)
        slots = [
            {"slot": "episode_1", "local_time": "09:00", "sequence": 1},
            {"slot": "episode_2", "local_time": "18:00", "sequence": 2},
        ]
        tasks = [{"id": 202612111, "idempotency_key": "2026-12-11/episode_1", "status": "review_required"}]
        with TemporaryDirectory() as root:
            self.prepare_root(root, slots)
            with patch("scripts.aion_schedule_monitor.ROOT", Path(root)), \
                 patch("scripts.aion_schedule_monitor.WORKFLOWS_DIR", Path(root) / ".github" / "workflows"):
                events = collect_overdue_scheduled_events({}, now, tasks)
        episode_events = [item for item in events if item.get("episode_slot")]
        self.assertEqual([item["episode_slot"] for item in episode_events], ["episode_2"])

    def test_task_schedule_is_included_in_next_24_hours(self):
        now = datetime(2026, 11, 30, 0, 0, tzinfo=timezone.utc)
        scope = {"pause_all_other_departments": True, "active_departments": ["roblox_story_game"], "allowed_task_ids": [42]}
        with TemporaryDirectory() as root:
            self.prepare_root(root)
            with patch("scripts.aion_schedule_monitor.ROOT", Path(root)), \
                 patch("scripts.aion_schedule_monitor.WORKFLOWS_DIR", Path(root) / ".github" / "workflows"):
                events = collect_scheduled_events(
                    {"active_scope": scope}, now,
                    [{"id": 42, "department": "roblox_story_game", "schedule": "Monday 08:30 Asia/Manila assignment"}],
                )
        task_events = [item for item in events if item.get("task_id") == 42]
        self.assertEqual(len(task_events), 1)
        self.assertEqual(task_events[0]["timezone"], "Asia/Manila")

    def test_failed_workflow_collects_failed_step_and_log_excerpt(self):
        now = datetime(2026, 11, 30, 16, 0, tzinfo=timezone.utc)
        run_payload = {"workflow_runs": [{
            "id": 123, "name": "AION CI", "path": ".github/workflows/aion-ci.yml",
            "status": "completed", "conclusion": "failure",
            "created_at": "2026-11-30T15:00:00Z", "updated_at": "2026-11-30T15:05:00Z",
            "html_url": "https://github.com/example/repo/actions/runs/123",
        }]}
        jobs_payload = {"jobs": [{
            "id": 456, "name": "syntax-and-tests", "conclusion": "failure",
            "steps": [{"name": "Run unit tests", "conclusion": "failure"}],
        }]}
        with patch("scripts.aion_schedule_monitor.github_get", side_effect=[run_payload, {"workflow_runs": []}, jobs_payload]), \
             patch("scripts.aion_schedule_monitor.download_job_log", return_value="AssertionError: failed test"):
            runs = collect_workflow_runs(now)
        self.assertEqual(runs[0]["failure_evidence"][0]["failed_steps"][0]["name"], "Run unit tests")
        self.assertIn("AssertionError", runs[0]["failure_evidence"][0]["log_excerpt"])

    def test_hourly_workflow_cron_lists_all_occurrences_in_window(self):
        now = datetime(2026, 11, 30, 16, 0, tzinfo=timezone.utc)
        with TemporaryDirectory() as root:
            self.prepare_root(root)
            workflows = Path(root) / ".github" / "workflows"
            workflows.mkdir(parents=True)
            Path(workflows, "aion-ci.yml").write_text('on:\\n  schedule:\\n    - cron: "17 * * * *"\\n')
            with patch("scripts.aion_schedule_monitor.ROOT", Path(root)), \
                 patch("scripts.aion_schedule_monitor.WORKFLOWS_DIR", workflows):
                events = collect_scheduled_events({}, now, [])
        hourly = [item for item in events if item.get("cron") == "17 * * * *"]
        self.assertEqual(len(hourly), 24)

    def test_weekly_occurrence_is_next_monday(self):
        now = datetime(2026, 11, 30, 0, 0, tzinfo=timezone.utc)
        due = next_weekday_occurrence("Monday", "08:30", "Asia/Manila", now)
        local = due.astimezone(ZoneInfo("Asia/Manila"))
        self.assertEqual(local.weekday(), 0)
        self.assertEqual((local.hour, local.minute), (8, 30))
        self.assertGreater(due, now)

    def test_workflow_cron_supports_roblox_daily_and_supervisor_schedules(self):
        now = datetime(2026, 11, 30, 0, 0, tzinfo=timezone.utc)
        with TemporaryDirectory() as root:
            self.prepare_root(root)
            workflows = Path(root) / ".github" / "workflows"
            workflows.mkdir(parents=True)
            Path(workflows, "roblox-story-game-daily.yml").write_text('on:\\n  schedule:\\n    - cron: "0 1 * * *"\\n')
            Path(workflows, "koalatv-hourly-supervisor.yml").write_text('on:\\n  schedule:\\n    - cron: "45 0 * * *"\\n')
            with patch("scripts.aion_schedule_monitor.ROOT", Path(root)), \
                 patch("scripts.aion_schedule_monitor.WORKFLOWS_DIR", workflows):
                events = collect_scheduled_events({}, now, [])
        roblox = [item for item in events if item["name"] == "roblox-story-game-daily.yml"]
        supervisor = [item for item in events if item["name"] == "koalatv-hourly-supervisor.yml"]
        self.assertEqual(len(roblox), 1)
        self.assertEqual(roblox[0]["due_at"], "2026-11-30T01:00:00+00:00")
        self.assertEqual(len(supervisor), 1)

    def test_cron_day_of_month_and_weekday_or_semantics(self):
        from scripts.aion_schedule_monitor import cron_matches
        self.assertTrue(cron_matches(datetime(2026, 12, 1, 0, 0, tzinfo=timezone.utc), "0 0 1 * 1"))
        self.assertTrue(cron_matches(datetime(2026, 12, 7, 0, 0, tzinfo=timezone.utc), "0 0 1 * 1"))
        self.assertFalse(cron_matches(datetime(2026, 12, 8, 0, 0, tzinfo=timezone.utc), "0 0 1 * 1"))

    def test_collect_workflow_runs_fetches_schedule_events_separately(self):
        now = datetime(2026, 12, 4, 8, 0, tzinfo=timezone.utc)
        push_run = {
            "id": 1, "name": "AION CI", "path": ".github/workflows/aion-ci.yml",
            "event": "push", "status": "completed", "conclusion": "success",
            "created_at": "2026-12-04T07:50:00Z", "updated_at": "2026-12-04T07:51:00Z",
            "html_url": "https://github.com/example/repo/actions/runs/1",
        }
        scheduled_run = {
            "id": 2, "name": "AION Cloud Worker", "path": ".github/workflows/aion-cloud-worker.yml",
            "event": "schedule", "status": "completed", "conclusion": "success",
            "created_at": "2026-12-04T07:17:00Z", "updated_at": "2026-12-04T07:18:00Z",
            "html_url": "https://github.com/example/repo/actions/runs/2",
        }
        with patch("scripts.aion_schedule_monitor.github_get", side_effect=[
            {"workflow_runs": [push_run]}, {"workflow_runs": [scheduled_run]},
        ]) as get:
            runs = collect_workflow_runs(now)
        self.assertEqual({item["id"] for item in runs}, {1, 2})
        self.assertEqual(next(item for item in runs if item["id"] == 2)["event"], "schedule")
        self.assertIn("event=schedule", get.call_args_list[1].args[0])

    def test_reports_missed_roblox_workflow_cron_occurrence(self):
        now = datetime(2026, 11, 30, 2, 0, tzinfo=timezone.utc)
        with TemporaryDirectory() as root:
            self.prepare_root(root)
            workflows = Path(root) / ".github" / "workflows"
            workflows.mkdir(parents=True)
            Path(workflows, "roblox-story-game-daily.yml").write_text('on:\\n  schedule:\\n    - cron: "0 1 * * *"\\n')
            with patch("scripts.aion_schedule_monitor.ROOT", Path(root)), \
                 patch("scripts.aion_schedule_monitor.WORKFLOWS_DIR", workflows):
                events = collect_overdue_scheduled_events({}, now, [], workflow_runs=[])
                matching = {
                    "path": ".github/workflows/roblox-story-game-daily.yml",
                    "event": "schedule", "created_at": "2026-11-30T01:01:00Z",
                }
                matched_events = collect_overdue_scheduled_events({}, now, [], workflow_runs=[matching])
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["name"], "roblox-story-game-daily.yml")
        self.assertEqual(events[0]["due_at"], "2026-11-30T01:00:00+00:00")
        self.assertEqual(events[0]["schedule_status"], "overdue_unobserved")
        self.assertEqual(matched_events, [])

    def test_task_not_before_is_shown_as_upcoming_eligibility(self):
        now = datetime(2026, 11, 30, 0, 0, tzinfo=timezone.utc)
        scope = {"pause_all_other_departments": True, "active_departments": ["roblox_story_game"], "allowed_task_ids": [77]}
        with TemporaryDirectory() as root:
            self.prepare_root(root)
            with patch("scripts.aion_schedule_monitor.ROOT", Path(root)), \
                 patch("scripts.aion_schedule_monitor.WORKFLOWS_DIR", Path(root) / ".github" / "workflows"):
                events = collect_scheduled_events({"active_scope": scope}, now, [{
                    "id": 77, "department": "roblox_story_game",
                    "not_before": "2026-11-30T08:30:00+08:00",
                    "schedule": "Monday 08:30 Asia/Manila",
                }])
        eligibility = [item for item in events if item.get("schedule_status") == "not_before"]
        self.assertEqual(len(eligibility), 1)
        self.assertEqual(eligibility[0]["due_at"], "2026-11-30T00:30:00+00:00")


if __name__ == "__main__":
    unittest.main()
