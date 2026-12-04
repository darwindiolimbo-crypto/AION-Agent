import unittest
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from scripts.aion_schedule_monitor import collect_scheduled_events, collect_overdue_scheduled_events, collect_workflow_runs, next_daily_occurrence, next_weekday_occurrence


class AionScheduleMonitorTests(unittest.TestCase):
    def test_daily_occurrence_is_within_next_day(self):
        now = datetime(2026, 11, 30, 0, 0, tzinfo=timezone.utc)
        due = next_daily_occurrence("08:45", "Asia/Manila", now)
        self.assertEqual(due.astimezone(ZoneInfo("Asia/Manila")).hour, 8)
        self.assertEqual(due.astimezone(ZoneInfo("Asia/Manila")).minute, 45)
        self.assertGreater(due, now)
        self.assertLessEqual((due - now).total_seconds(), 24 * 3600)

    def test_task_weekly_schedule_is_included_in_next_24_hours(self):
        now = datetime(2026, 11, 30, 0, 0, tzinfo=timezone.utc)
        with TemporaryDirectory() as temp:
            with patch("scripts.aion_schedule_monitor.WORKFLOWS_DIR", Path(temp)):
                events = collect_scheduled_events(
                    {
                        "active_scope": {
                            "pause_all_other_departments": True,
                            "active_departments": ["weekly_music"],
                            "allowed_task_ids": [4],
                        }
                    },
                    now,
                    [
                        {"id": 4, "department": "weekly_music", "schedule": "Monday 08:30 Asia/Manila assignment"},
                        {"id": 44, "department": "weekly_music", "schedule": "Monday 08:30 Asia/Manila assignment"},
                    ],
                )
        task_events = [item for item in events if item.get("task_id") == 4]
        self.assertEqual(len(task_events), 1)
        self.assertEqual(task_events[0]["timezone"], "Asia/Manila")
        self.assertLessEqual(
            (datetime.fromisoformat(task_events[0]["due_at"]) - now).total_seconds(),
            24 * 3600,
        )

    def test_failed_workflow_collects_failed_step_and_log_excerpt(self):
        now = datetime(2026, 11, 30, 16, 0, tzinfo=timezone.utc)
        run_payload = {
            "workflow_runs": [{
                "id": 123, "name": "AION CI", "path": ".github/workflows/aion-ci.yml",
                "status": "completed", "conclusion": "failure",
                "created_at": "2026-11-30T15:00:00Z", "updated_at": "2026-11-30T15:05:00Z",
                "html_url": "https://github.com/example/repo/actions/runs/123",
            }]
        }
        jobs_payload = {
            "jobs": [{
                "id": 456, "name": "syntax-and-tests", "conclusion": "failure",
                "steps": [{"name": "Run unit tests", "conclusion": "failure"}],
            }]
        }
        with patch("scripts.aion_schedule_monitor.github_get", side_effect=[run_payload, {"workflow_runs": []}, jobs_payload]), \
             patch("scripts.aion_schedule_monitor.download_job_log", return_value="AssertionError: failed test"):
            runs = collect_workflow_runs(now)
        self.assertEqual(runs[0]["failure_evidence"][0]["failed_steps"][0]["name"], "Run unit tests")
        self.assertIn("AssertionError", runs[0]["failure_evidence"][0]["log_excerpt"])

    def test_hourly_workflow_cron_lists_all_occurrences_in_window(self):
        now = datetime(2026, 11, 30, 16, 0, tzinfo=timezone.utc)
        with TemporaryDirectory() as temp:
            Path(temp, "aion-ci.yml").write_text('on:\n  schedule:\n    - cron: "17 * * * *"\n')
            with patch("scripts.aion_schedule_monitor.WORKFLOWS_DIR", Path(temp)):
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

    def test_workflow_cron_supports_weekly_non_midnight_and_daily_schedules(self):
        now = datetime(2026, 11, 30, 0, 0, tzinfo=timezone.utc)
        with TemporaryDirectory() as temp:
            Path(temp, "weekly-music-render.yml").write_text('on:\\n  schedule:\\n    - cron: "30 1 * * 1"\\n')
            Path(temp, "koalatv-hourly-supervisor.yml").write_text('on:\\n  schedule:\\n    - cron: "45 0 * * *"\\n')
            with patch("scripts.aion_schedule_monitor.WORKFLOWS_DIR", Path(temp)):
                events = collect_scheduled_events({}, now, [])
        weekly = [item for item in events if item["name"] == "weekly-music-render.yml"]
        daily = [item for item in events if item["name"] == "koalatv-hourly-supervisor.yml"]
        self.assertEqual(len(weekly), 1)
        self.assertEqual(weekly[0]["due_at"], "2026-11-30T01:30:00+00:00")
        self.assertEqual(len(daily), 1)
        self.assertEqual(daily[0]["due_at"], "2026-11-30T00:45:00+00:00")

    def test_cron_day_of_month_and_weekday_or_semantics(self):
        from scripts.aion_schedule_monitor import cron_matches
        self.assertTrue(cron_matches(datetime(2026, 12, 1, 0, 0, tzinfo=timezone.utc), "0 0 1 * 1"))
        self.assertTrue(cron_matches(datetime(2026, 12, 7, 0, 0, tzinfo=timezone.utc), "0 0 1 * 1"))
        self.assertFalse(cron_matches(datetime(2026, 12, 8, 0, 0, tzinfo=timezone.utc), "0 0 1 * 1"))

    def test_collect_workflow_runs_fetches_schedule_events_separately(self):
        from scripts.aion_schedule_monitor import collect_workflow_runs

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
        with patch(
            "scripts.aion_schedule_monitor.github_get",
            side_effect=[
                {"workflow_runs": [push_run]},
                {"workflow_runs": [scheduled_run]},
            ],
        ) as get:
            runs = collect_workflow_runs(now)

        self.assertEqual({item["id"] for item in runs}, {1, 2})
        self.assertEqual(next(item for item in runs if item["id"] == 2)["event"], "schedule")
        self.assertIn("event=schedule", get.call_args_list[1].args[0])

    def test_reports_missed_workflow_cron_occurrence(self):
        now = datetime(2026, 11, 30, 2, 0, tzinfo=timezone.utc)
        with TemporaryDirectory() as temp:
            Path(temp, "weekly-music-render.yml").write_text('on:\\n  schedule:\\n    - cron: "30 1 * * 1"\\n')
            with patch("scripts.aion_schedule_monitor.WORKFLOWS_DIR", Path(temp)):
                events = collect_overdue_scheduled_events({}, now, [], workflow_runs=[])
                matching_run = {
                    "path": ".github/workflows/weekly-music-render.yml",
                    "event": "schedule",
                    "created_at": "2026-11-30T01:31:00Z",
                }
                matched_events = collect_overdue_scheduled_events({}, now, [], workflow_runs=[matching_run])
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["name"], "weekly-music-render.yml")
        self.assertEqual(events[0]["due_at"], "2026-11-30T01:30:00+00:00")
        self.assertEqual(events[0]["schedule_status"], "overdue_unobserved")
        self.assertEqual(matched_events, [])

    def test_task_not_before_is_shown_as_upcoming_eligibility(self):
        now = datetime(2026, 11, 30, 0, 0, tzinfo=timezone.utc)
        with TemporaryDirectory() as temp:
            with patch("scripts.aion_schedule_monitor.WORKFLOWS_DIR", Path(temp)):
                events = collect_scheduled_events({
                    "active_scope": {
                        "pause_all_other_departments": True,
                        "active_departments": ["weekly_music"],
                        "allowed_task_ids": [77],
                    }
                }, now, [{
                    "id": 77,
                    "department": "weekly_music",
                    "not_before": "2026-11-30T08:30:00+08:00",
                    "schedule": "Monday 08:30 Asia/Manila",
                }])
        eligibility = [item for item in events if item.get("schedule_status") == "not_before"]
        self.assertEqual(len(eligibility), 1)
        self.assertEqual(eligibility[0]["due_at"], "2026-11-30T00:30:00+00:00")


if __name__ == "__main__":
    unittest.main()
