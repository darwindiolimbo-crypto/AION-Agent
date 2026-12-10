"""Hourly AION schedule and task supervisor with a rolling 24-hour window."""
from __future__ import annotations

import json
import io
import zipfile
import os
import re
import urllib.request
from urllib.parse import urlencode
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from zoneinfo import ZoneInfo

from modules.agent_ops import record_agent_event
from modules.tasking.assurance import task_in_active_scope
from modules.brain.router import ask_with_metadata, configured
from modules.departments.manager import BOT_INSTRUCTIONS, GLOBAL_AGENT_OPERATING_RULES
from modules.brain.memory import context_for as memory_context

ROOT = Path(__file__).resolve().parents[1]
TASKS_PATH = ROOT / "data" / "tasks.json"
INVENTORY_PATH = ROOT / "data" / "agent_inventory_schedule.json"
WORKFLOWS_DIR = ROOT / ".github" / "workflows"
REPORTS = ROOT / "reports"
REPORT_PATH = REPORTS / "aion_schedule_monitor_latest.md"
JSON_PATH = REPORTS / "aion_schedule_monitor_latest.json"
WINDOW_HOURS = 24
REPO = os.getenv("GITHUB_REPOSITORY", "")
TOKEN = os.getenv("GITHUB_TOKEN", "")


def read_json(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def github_get(path):
    if not TOKEN or not REPO:
        raise RuntimeError("GITHUB_TOKEN or GITHUB_REPOSITORY is unavailable")
    url = f"https://api.github.com/repos/{REPO}/{path}"
    request = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {TOKEN}",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "AION-24h-Schedule-Monitor",
    })
    with urllib.request.urlopen(request, timeout=25) as response:
        return json.loads(response.read().decode("utf-8"))


def next_daily_occurrence(local_time, timezone_name, now_utc):
    hour, minute = (int(part) for part in local_time.split(":"))
    zone = ZoneInfo(timezone_name)
    local_now = now_utc.astimezone(zone)
    candidate = local_now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if candidate <= local_now:
        candidate += timedelta(days=1)
    return candidate.astimezone(timezone.utc)


def next_weekday_occurrence(weekday_name, local_time, timezone_name, now_utc):
    names = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
    target = names.index(weekday_name.lower())
    hour, minute = (int(part) for part in local_time.split(":"))
    zone = ZoneInfo(timezone_name)
    local_now = now_utc.astimezone(zone)
    days = (target - local_now.weekday()) % 7
    candidate = (local_now + timedelta(days=days)).replace(hour=hour, minute=minute, second=0, microsecond=0)
    if candidate <= local_now:
        candidate += timedelta(days=7)
    return candidate.astimezone(timezone.utc)




def previous_daily_occurrence(local_time, timezone_name, now_utc):
    """Return the most recent scheduled local daily time at or before now."""
    hour, minute = (int(part) for part in local_time.split(":"))
    local_now = now_utc.astimezone(ZoneInfo(timezone_name))
    candidate = local_now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if candidate > local_now:
        candidate -= timedelta(days=1)
    return candidate.astimezone(timezone.utc)


def previous_weekday_occurrence(weekday_name, local_time, timezone_name, now_utc):
    """Return the most recent scheduled weekday/time at or before now."""
    names = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
    target = names.index(weekday_name.lower())
    hour, minute = (int(part) for part in local_time.split(":"))
    local_now = now_utc.astimezone(ZoneInfo(timezone_name))
    days = (local_now.weekday() - target) % 7
    candidate = (local_now - timedelta(days=days)).replace(hour=hour, minute=minute, second=0, microsecond=0)
    if candidate > local_now:
        candidate -= timedelta(days=7)
    return candidate.astimezone(timezone.utc)


def _cron_field_matches(value, field, minimum, maximum):
    """Match numeric cron lists, ranges, wildcards and steps."""
    for part in field.split(","):
        base, slash, step_text = part.partition("/")
        step = int(step_text) if slash else 1
        if step < 1:
            raise ValueError("cron step must be positive")
        if base == "*":
            start, stop = minimum, maximum
        elif "-" in base:
            left, right = base.split("-", 1)
            start, stop = int(left), int(right)
        else:
            start = stop = int(base)
        if start < minimum or stop > maximum or start > stop:
            raise ValueError(f"cron field out of range: {field}")
        if start <= value <= stop and (value - start) % step == 0:
            return True
    return False


def cron_matches(moment, expression):
    """Match a standard five-field UTC cron expression."""
    fields = expression.split()
    if len(fields) != 5:
        raise ValueError(f"unsupported cron expression: {expression}")
    minute, hour, day, month, weekday = fields
    dom_match = _cron_field_matches(moment.day, day, 1, 31)
    dow = (moment.weekday() + 1) % 7
    dow_match = _cron_field_matches(dow, weekday, 0, 7)
    if weekday != "*" and "7" in weekday.split(","):
        dow_match = dow_match or dow == 0
    day_match = dom_match and dow_match if day == "*" or weekday == "*" else dom_match or dow_match
    return (
        _cron_field_matches(moment.minute, minute, 0, 59)
        and _cron_field_matches(moment.hour, hour, 0, 23)
        and day_match
        and _cron_field_matches(moment.month, month, 1, 12)
    )


def cron_occurrences(expression, start_utc, end_utc):
    """Yield matching UTC minute instants in (start_utc, end_utc]."""
    cursor = start_utc.replace(second=0, microsecond=0) + timedelta(minutes=1)
    end = end_utc.replace(second=0, microsecond=0)
    while cursor <= end:
        try:
            if cron_matches(cursor, expression):
                yield cursor
        except (TypeError, ValueError):
            return
        cursor += timedelta(minutes=1)


def collect_overdue_scheduled_events(inventory, now_utc, tasks=None, workflow_runs=None):
    """Return scheduled occurrences missed in the rolling 24-hour lookback."""
    start = now_utc - timedelta(hours=WINDOW_HOURS)
    events = []

    def add_if_overdue(name, due, timezone_name, **extra):
        if start < due <= now_utc:
            events.append({
                "name": name,
                "due_at": due.isoformat(),
                "timezone": timezone_name,
                "schedule_status": "overdue",
                **extra,
            })

    cycle = inventory.get("daily_cycle", {})
    cycle_tz = cycle.get("timezone", "UTC")
    episode_schedule = read_json(ROOT / "production" / "roblox_story_game" / "episode_schedule.json", {})
    for slot in episode_schedule.get("slots", []):
        local_time = slot.get("local_time")
        if not local_time:
            continue
        due = previous_daily_occurrence(local_time, episode_schedule.get("timezone", "Asia/Manila"), now_utc)
        local_due = due.astimezone(ZoneInfo(episode_schedule.get("timezone", "Asia/Manila")))
        key = f"{local_due.strftime('%Y-%m-%d')}/{slot.get('slot')}"
        tracked = any(item.get("idempotency_key") == key for item in (tasks or []))
        if not tracked:
            add_if_overdue(
                f"Roblox episode slot {slot.get('slot')}",
                due,
                episode_schedule.get("timezone", "Asia/Manila"),
                episode_slot=slot.get("slot"),
                idempotency_key=key,
            )
    if cycle.get("enabled", True) and cycle.get("local_time"):
        add_if_overdue(
            "AION daily department cycle",
            previous_daily_occurrence(cycle["local_time"], cycle_tz, now_utc),
            cycle_tz,
        )

    for agent in inventory.get("agents", []):
        if agent.get("enabled") is False:
            continue
        schedule = str(agent.get("schedule", ""))
        daily = re.search(r"daily\s+(\d{1,2}:\d{2})\s+([A-Za-z_]+/[A-Za-z_]+)", schedule, re.I)
        weekly = re.search(r"(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\s+(\d{1,2}:\d{2})\s+([A-Za-z_]+/[A-Za-z_]+)", schedule, re.I)
        if daily:
            tz = daily.group(2)
            add_if_overdue(agent.get("title", agent.get("id")), previous_daily_occurrence(daily.group(1), tz, now_utc), tz, agent_id=agent.get("id"))
        if weekly:
            tz = weekly.group(3)
            add_if_overdue(agent.get("title", agent.get("id")), previous_weekday_occurrence(weekly.group(1), weekly.group(2), tz, now_utc), tz, agent_id=agent.get("id"))

    scope = inventory.get("active_scope", {})
    for task in tasks or []:
        if not task_in_active_scope(task, scope):
            continue
        if task.get("status") in {"blocked", "blocked_external", "cancelled", "completed", "rejected"}:
            continue
        schedule = str(task.get("schedule", ""))
        timezone_match = re.search(r"([A-Za-z_]+/[A-Za-z_]+)", schedule)
        tz = timezone_match.group(1) if timezone_match else "Asia/Manila"
        for daily in re.finditer(r"daily\s+(\d{1,2}:\d{2})", schedule, re.I):
            add_if_overdue(f"Task #{task.get('id')} scheduled work", previous_daily_occurrence(daily.group(1), tz, now_utc), tz, task_id=task.get("id"))
        for weekly in re.finditer(r"(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\s+(\d{1,2}:\d{2})", schedule, re.I):
            add_if_overdue(f"Task #{task.get('id')} scheduled work", previous_weekday_occurrence(weekly.group(1), weekly.group(2), tz, now_utc), tz, task_id=task.get("id"))

    active_workflows = {"aion-cloud-worker.yml", "roblox-story-game-daily.yml", "koalatv-hourly-supervisor.yml", "aion-ci.yml"}
    for path in sorted(WORKFLOWS_DIR.glob("*.yml")):
        if path.name not in active_workflows:
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except OSError:
            continue
        for cron in re.findall(r"""cron:\s*["']([^"']+)["']""", content):
            expression = cron.strip()
            for due in cron_occurrences(expression, start, now_utc):
                matching_runs = []
                for run in workflow_runs if isinstance(workflow_runs, list) else []:
                    if (str(run.get("path", "")).split("/")[-1] != path.name
                            or run.get("event") != "schedule"):
                        continue
                    try:
                        created = datetime.fromisoformat(str(run.get("created_at", "")).replace("Z", "+00:00"))
                        if created.tzinfo is None:
                            continue
                    except (TypeError, ValueError):
                        continue
                    if abs((created.astimezone(timezone.utc) - due).total_seconds()) <= 30 * 60:
                        matching_runs.append(run)
                # Only report a missed cron occurrence when the Actions API was
                # successfully queried and no scheduled run exists near its due time.
                if isinstance(workflow_runs, list) and not matching_runs and due <= now_utc - timedelta(minutes=15):
                    events.append({
                        "name": path.name, "cron": expression, "due_at": due.isoformat(),
                        "timezone": "UTC", "schedule_status": "overdue_unobserved",
                        "evidence": "No matching GitHub Actions event=schedule run was found within 30 minutes of this occurrence.",
                    })

    events.sort(key=lambda item: item["due_at"])
    return events


def collect_scheduled_events(inventory, now_utc, tasks=None):
    end = now_utc + timedelta(hours=WINDOW_HOURS)
    events = []
    cycle = inventory.get("daily_cycle", {})
    timezone_name = cycle.get("timezone", "UTC")
    episode_schedule = read_json(ROOT / "production" / "roblox_story_game" / "episode_schedule.json", {})
    for slot in episode_schedule.get("slots", []):
        local_time = slot.get("local_time")
        if not local_time:
            continue
        tz_name = episode_schedule.get("timezone", "Asia/Manila")
        due = next_daily_occurrence(local_time, tz_name, now_utc)
        if now_utc <= due <= end:
            local_due = due.astimezone(ZoneInfo(tz_name))
            events.append({
                "name": f"Roblox episode slot {slot.get('slot')}",
                "episode_slot": slot.get("slot"),
                "due_at": due.isoformat(),
                "timezone": tz_name,
                "episode_date": local_due.strftime("%Y-%m-%d"),
            })
    local_time = cycle.get("local_time")
    if cycle.get("enabled", True) and local_time:
        due = next_daily_occurrence(local_time, timezone_name, now_utc)
        if now_utc <= due <= end:
            events.append({"name": "AION daily department cycle", "due_at": due.isoformat(), "timezone": timezone_name})

    for agent in inventory.get("agents", []):
        if agent.get("enabled") is False:
            continue
        schedule = str(agent.get("schedule", ""))
        daily = re.search(r"daily\s+(\d{1,2}:\d{2})\s+([A-Za-z_]+/[A-Za-z_]+)", schedule, re.I)
        if daily:
            due = next_daily_occurrence(daily.group(1), daily.group(2), now_utc)
            if now_utc <= due <= end:
                events.append({"name": agent.get("title", agent.get("id")), "agent_id": agent.get("id"), "due_at": due.isoformat(), "timezone": daily.group(2)})
        weekly = re.search(r"(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\s+(\d{1,2}:\d{2})\s+([A-Za-z_]+/[A-Za-z_]+)", schedule, re.I)
        if weekly:
            due = next_weekday_occurrence(weekly.group(1), weekly.group(2), weekly.group(3), now_utc)
            if now_utc <= due <= end:
                events.append({"name": agent.get("title", agent.get("id")), "agent_id": agent.get("id"), "due_at": due.isoformat(), "timezone": weekly.group(3)})

    scope = inventory.get("active_scope", {})
    for task in tasks or []:
        if not task_in_active_scope(task, scope):
            continue
        if task.get("status") in {"blocked", "blocked_external", "cancelled", "completed", "rejected"}:
            continue
        not_before = task.get("not_before")
        if not_before:
            try:
                eligible_at = datetime.fromisoformat(str(not_before).replace("Z", "+00:00"))
                if eligible_at.tzinfo is None:
                    raise ValueError("not_before must include a timezone offset")
                eligible_at = eligible_at.astimezone(timezone.utc)
                if now_utc <= eligible_at <= end:
                    events.append({
                        "name": f"Task #{task.get('id')} start eligibility",
                        "task_id": task.get("id"),
                        "due_at": eligible_at.isoformat(),
                        "timezone": str(task.get("timezone") or "Asia/Manila"),
                        "schedule_status": "not_before",
                    })
            except (TypeError, ValueError):
                pass
            # not_before is the canonical machine-readable start gate for this task.
            continue
        schedule = str(task.get("schedule", ""))
        timezone_match = re.search(r"([A-Za-z_]+/[A-Za-z_]+)", schedule)
        timezone_name = timezone_match.group(1) if timezone_match else "Asia/Manila"
        daily = re.search(r"daily\s+(\d{1,2}:\d{2})", schedule, re.I)
        weekly = re.search(r"(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\s+(\d{1,2}:\d{2})", schedule, re.I)
        if daily:
            due = next_daily_occurrence(daily.group(1), timezone_name, now_utc)
            if now_utc <= due <= end:
                events.append({"name": f"Task #{task.get('id')} scheduled work", "task_id": task.get("id"), "due_at": due.isoformat(), "timezone": timezone_name})
        elif weekly:
            due = next_weekday_occurrence(weekly.group(1), weekly.group(2), timezone_name, now_utc)
            if now_utc <= due <= end:
                events.append({"name": f"Task #{task.get('id')} scheduled work", "task_id": task.get("id"), "due_at": due.isoformat(), "timezone": timezone_name})

    active_workflows = {"aion-cloud-worker.yml", "weekly-music-render.yml", "weekly-music-department.yml", "aion-weekly-department-assignments.yml", "koalatv-hourly-supervisor.yml", "aion-ci.yml"}
    for path in sorted(WORKFLOWS_DIR.glob("*.yml")):
        if path.name not in active_workflows:
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except OSError:
            continue
        for cron in re.findall(r"""cron:\s*["']([^"']+)["']""", content):
            expression = cron.strip()
            for due in cron_occurrences(expression, now_utc, end):
                events.append({
                    "name": path.name, "cron": expression, "due_at": due.isoformat(),
                    "timezone": "UTC",
                })
    events.sort(key=lambda item: item["due_at"])
    return events


def download_job_log(job_id):
    """Download one failed job's Actions log archive and return a bounded text excerpt."""
    url = f"https://api.github.com/repos/{REPO}/actions/jobs/{job_id}/logs"
    request = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {TOKEN}",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "AION-24h-Schedule-Monitor",
    })
    with urllib.request.urlopen(request, timeout=40) as response:
        raw = response.read()
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            parts = []
            for name in archive.namelist()[:5]:
                parts.append(archive.read(name).decode("utf-8", errors="replace"))
            return "\n\n".join(parts)[-7000:]
    except zipfile.BadZipFile:
        return raw.decode("utf-8", errors="replace")[-7000:]


def collect_workflow_runs(now_utc):
    start = (now_utc - timedelta(hours=WINDOW_HOURS)).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        query = urlencode({"per_page": 50, "created": f">={start}"})
        payload = github_get(f"actions/runs?{query}")
        # Push-heavy repositories can fill the first page and hide scheduled
        # runs. Fetch event=schedule separately so overdue checks have complete
        # schedule evidence even when many commits triggered push workflows.
        schedule_query = urlencode({"per_page": 100, "event": "schedule", "created": f">={start}"})
        schedule_payload = github_get(f"actions/runs?{schedule_query}")
        active_workflows = {"aion-cloud-worker.yml", "weekly-music-render.yml", "weekly-music-department.yml", "aion-weekly-department-assignments.yml", "koalatv-hourly-supervisor.yml", "aion-ci.yml"}
        runs_by_id = {}
        for item in payload.get("workflow_runs", []) + schedule_payload.get("workflow_runs", []):
            if str(item.get("id")) == os.getenv("GITHUB_RUN_ID", ""):
                continue
            if str(item.get("path", "")).split("/")[-1] not in active_workflows:
                continue
            runs_by_id[str(item.get("id"))] = item
        runs = list(runs_by_id.values())
        result = []
        failure_logs_collected = 0
        for item in runs:
            record = {
                "id": item.get("id"),
                "name": item.get("name"),
                "path": item.get("path"),
                "event": item.get("event"),
                "status": item.get("status"),
                "conclusion": item.get("conclusion"),
                "created_at": item.get("created_at"),
                "updated_at": item.get("updated_at"),
                "url": item.get("html_url"),
            }
            if item.get("conclusion") in {"failure", "cancelled"} and failure_logs_collected < 3:
                try:
                    job_payload = github_get(f"actions/runs/{item.get('id')}/jobs?per_page=100")
                    failed_jobs = [
                        job for job in job_payload.get("jobs", [])
                        if job.get("conclusion") in {"failure", "cancelled"}
                    ]
                    evidence = []
                    for job in failed_jobs[:2]:
                        failed_steps = [
                            step for step in job.get("steps", [])
                            if step.get("conclusion") in {"failure", "cancelled"}
                        ]
                        try:
                            excerpt = download_job_log(job.get("id"))
                        except Exception as log_error:
                            excerpt = f"Job log download failed: {type(log_error).__name__}: {str(log_error)[:400]}"
                        evidence.append({
                            "job_id": job.get("id"),
                            "job_name": job.get("name"),
                            "failed_steps": [
                                {"name": step.get("name"), "conclusion": step.get("conclusion")}
                                for step in failed_steps
                            ],
                            "log_excerpt": excerpt,
                        })
                    record["failure_evidence"] = evidence
                    failure_logs_collected += 1
                except Exception as job_error:
                    record["failure_evidence"] = [{
                        "collection_error": f"{type(job_error).__name__}: {str(job_error)[:400]}"
                    }]
            result.append(record)
        return result
    except Exception as error:
        return {"collection_error": f"{type(error).__name__}: {str(error)[:400]}"}


def dispatch_failed_workflow_repair(snapshot):
    """Route failed Actions job logs to the registered AION Developer/Repair agent."""
    runs = snapshot.get("workflow_runs_last_24h", [])
    failed = [
        run for run in runs
        if isinstance(run, dict) and run.get("conclusion") in {"failure", "cancelled"}
    ] if isinstance(runs, list) else []
    if not failed:
        return "No failed/cancelled workflow run in the previous 24 hours; no repair dispatch needed."
    task = {"id": "workflow_failure_repair"}
    failure_context = json.dumps(failed[:3], ensure_ascii=False)[:18000]
    prompt = (
        GLOBAL_AGENT_OPERATING_RULES + "\n\n"
        + "AION DEVELOPER / REPAIR SPECIALIST — FAILED WORKFLOW HANDOFF\n"
        + BOT_INSTRUCTIONS.get("aion_developer_repair", "Diagnose failed AION workflow logs and propose a tested repair.")
        + "\n\nROLLING 24-HOUR TASK/SCHEDULE SNAPSHOT:\n"
        + json.dumps({
            "pending_or_failed_tasks": snapshot.get("pending_or_failed_tasks", []),
            "workflow_history_start": snapshot.get("workflow_history_start"),
            "checked_at": snapshot.get("checked_at"),
        }, ensure_ascii=False)[:5000]
        + "\n\nFAILED WORKFLOW JOBS AND LOG EXCERPTS:\n" + failure_context
        + "\n\nStudy the exact failed step and log. Search the checked-out repository evidence available in this run "
        + "(workflow YAML, Python source and task state), identify the root cause, and return the smallest safe "
        + "repair with a test/verification plan. If the issue is missing credentials or permissions, name the exact "
        + "setting required; never request or print secret values. Do not claim code was changed or a repair passed. "
        + "No automatic commit, rerun, publishing or external action."
    )
    if not configured("gemini"):
        reason = "Gemini is not configured; failed workflow logs are saved for repair, but AI diagnosis could not run."
        record_agent_event(task, "aion_developer_repair", "pending",
                           error=reason, reason="Failure log received; waiting for a free AI provider.")
        return reason
    try:
        receipt = ask_with_metadata(prompt, provider="auto", history=[])
        output = str(receipt.get("text", "")).strip()
        if not output:
            raise RuntimeError("Developer/Repair agent returned an empty diagnosis")
        record_agent_event(
            task, "aion_developer_repair", "successful", output=output,
            provider=receipt.get("provider"), model=receipt.get("model"),
            reason="Failed workflow logs were studied; diagnosis and verification plan produced, no code was changed.",
        )
        return output
    except Exception as error:
        reason = f"{type(error).__name__}: {str(error)[:900]}"
        record_agent_event(task, "aion_developer_repair", "failed", error=reason,
                           reason="Could not analyze failed workflow logs.")
        return "Developer/Repair AI diagnosis failed: " + reason



def build_snapshot(now_utc):
    tasks = read_json(TASKS_PATH, [])
    inventory = read_json(INVENTORY_PATH, {})
    scope = read_json(ROOT / "data" / "active_task_scope.json", None)
    if not isinstance(scope, dict) or "pause_all_other_departments" not in scope:
        scope = {"pause_all_other_departments": True, "active_departments": [], "allowed_task_ids": []}
        scope_status = "unavailable_fail_closed"
    else:
        scope_status = "verified"
    inventory["active_scope"] = scope
    active_tasks = []
    for task in tasks if isinstance(tasks, list) else []:
        if not task_in_active_scope(task, scope):
            continue
        status = str(task.get("status", "")).lower()
        if status in {"pending", "failed", "in_progress", "blocked", "blocked_external"}:
            active_tasks.append({
                "id": task.get("id"),
                "title": task.get("title"),
                "department": task.get("department"),
                "status": status,
                "priority": task.get("priority"),
                "schedule": task.get("schedule"),
                "cadence": task.get("cadence"),
                "assigned_agents": task.get("assigned_agents", []),
                "last_error": task.get("last_error"),
                "last_attempt_at": task.get("last_attempt_at"),
                "started_at": task.get("started_at"),
            })
    workflow_runs = collect_workflow_runs(now_utc)
    return {
        "checked_at": now_utc.isoformat(),
        "window_start": now_utc.isoformat(),
        "window_end": (now_utc + timedelta(hours=WINDOW_HOURS)).isoformat(),
        "workflow_history_start": (now_utc - timedelta(hours=WINDOW_HOURS)).isoformat(),
        "window_hours": WINDOW_HOURS,
        "active_scope": scope,
        "active_scope_status": scope_status,
        "schedule_events_next_24h": collect_scheduled_events(inventory, now_utc, tasks if isinstance(tasks, list) else []),
        "missed_schedules_last_24h": collect_overdue_scheduled_events(
            inventory, now_utc, tasks if isinstance(tasks, list) else [], workflow_runs
        ),
        "pending_or_failed_tasks": active_tasks,
        "workflow_runs_last_24h": workflow_runs,
        "inventory_daily_cycle": inventory.get("daily_cycle", {}),
    }


def main():
    REPORTS.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)
    snapshot = build_snapshot(now)
    repair_analysis = dispatch_failed_workflow_repair(snapshot)
    role_memory = memory_context("aion_schedule_monitor hourly schedule pending failed tasks 24-hour window", limit=5)
    ai_status = "blocked"
    ai_provider = None
    ai_output = ""
    provider_error = None
    if configured("gemini"):
        prompt = (
            GLOBAL_AGENT_OPERATING_RULES + "\n\n"
            + "AION SCHEDULE MONITOR — HOURLY DUTY\\n"
            + BOT_INSTRUCTIONS.get("aion_schedule_monitor", "Audit the rolling 24-hour schedule and task state.")
            + "\n\nReview this evidence for the next 24 hours and inspect workflow history from the previous 24 hours. "
            "Identify every due schedule, missed/overdue schedule in the previous 24 hours, pending or failed task, and failed or "
            "in-progress GitHub Actions run. Group each issue under its responsible assigned agent. Recommend "
            "the smallest safe next action. Do not claim a task is repaired, passed, or completed without evidence. "
            "Do not retry jobs, mutate task states, publish, send messages, or alter schedules.\n\n"
            "RETRIEVED MEMORY:\n" + (role_memory or "No matching memory.") +
            "\n\nFAILED-WORKFLOW REPAIR AGENT ANALYSIS:\n" + repair_analysis +
            "\n\nEVIDENCE JSON:\n" + json.dumps(snapshot, ensure_ascii=False) +
            "\n\nReturn a concise report with sections: 24-HOUR WINDOW; SCHEDULES DUE; PENDING TASKS; FAILED TASKS; "
            "FAILED/RUNNING WORKFLOWS; RESPONSIBLE AGENT; NEXT ACTIONS; EVIDENCE GAPS."
        )
        try:
            receipt = ask_with_metadata(prompt, provider="auto", history=[])
            ai_output = receipt["text"].strip()
            ai_provider = receipt.get("provider")
            ai_status = "successful" if ai_output else "failed"
            if not ai_output:
                provider_error = "Schedule Monitor returned an empty response"
        except Exception as error:
            provider_error = f"{type(error).__name__}: {str(error)[:1000]}"
            ai_status = "failed"
    else:
        provider_error = "No free-tier AI provider configured; deterministic schedule/task scan only."
    lines = [
        "# AION Hourly Schedule Monitor",
        "",
        f"- Checked: {snapshot['checked_at']}",
        f"- Schedule window: {snapshot['window_start']} to {snapshot['window_end']} (next 24 hours)",
        f"- Workflow history window starts: {snapshot['workflow_history_start']} (previous 24 hours)",
        f"- Schedule Monitor AI status: {ai_status}",
        f"- AI provider: {ai_provider or 'unavailable'}",
        "",
        "## Missed scheduled events in the previous 24 hours",
    ]
    for item in snapshot.get("missed_schedules_last_24h", []):
        owner = item.get("agent_id") or (f"Task #{item.get('task_id')}" if item.get("task_id") is not None else "workflow")
        lines.append(f"- OVERDUE: {item.get('due_at')} — {item.get('name')} ({item.get('timezone', 'UTC')}); owner={owner}")
    if not snapshot.get("missed_schedules_last_24h"):
        lines.append("- No registered schedule occurrence was missed in the previous 24 hours.")
    lines += ["", "## Schedules due in the next 24 hours"]
    for item in snapshot["schedule_events_next_24h"]:
        lines.append(f"- {item.get('due_at')} — {item.get('name')} ({item.get('timezone', 'UTC')})")
    if not snapshot["schedule_events_next_24h"]:
        lines.append("- No structured schedule events were found in the next 24 hours.")
    lines += ["", "## Pending or failed tasks"]
    for item in snapshot["pending_or_failed_tasks"]:
        lines.append(
            f"- Task #{item.get('id')} [{item.get('status')}] priority={item.get('priority') or 'unspecified'} "
            f"agents={', '.join(item.get('assigned_agents') or []) or 'unassigned'} "
            f"schedule={item.get('schedule') or item.get('cadence') or 'not specified'}"
        )
        if item.get("last_error"):
            lines.append(f"  - Last error: {item['last_error']}")
    if not snapshot["pending_or_failed_tasks"]:
        lines.append("- No pending/failed/in-progress tasks in the task queue.")
    lines += ["", "## GitHub Actions runs from the last 24 hours"]
    runs = snapshot["workflow_runs_last_24h"]
    if isinstance(runs, list):
        for item in runs:
            lines.append(
                f"- Run {item.get('id')} — {item.get('name')}: {item.get('status')} / "
                f"{item.get('conclusion') or 'not concluded'} — {item.get('url')}"
            )
            for evidence in item.get("failure_evidence", []):
                if evidence.get("collection_error"):
                    lines.append("  - Failure log collection: " + evidence["collection_error"])
                else:
                    failed_steps = ", ".join(
                        step.get("name", "unnamed step") for step in evidence.get("failed_steps", [])
                    ) or "failed job; no failed step metadata"
                    lines.append(f"  - Failed job: {evidence.get('job_name')}; failed steps: {failed_steps}")
                    excerpt = str(evidence.get("log_excerpt", "")).strip()
                    if excerpt:
                        lines.append("  - Log excerpt: " + excerpt[-1200:].replace("\n", " ") )
    else:
        lines.append(f"- Workflow run scan unavailable: {runs.get('collection_error')}")
    if provider_error:
        lines += ["", "## AI provider / analysis blocker", "", provider_error]
    lines += ["", "## Developer/Repair agent analysis", "", repair_analysis]
    if ai_output:
        lines += ["", "## Schedule Monitor agent analysis", "", ai_output]
    report = "\n".join(lines) + "\n"
    REPORT_PATH.write_text(report, encoding="utf-8")
    JSON_PATH.write_text(json.dumps({
        **snapshot,
        "ai_status": ai_status,
        "ai_provider": ai_provider,
        "ai_error": provider_error,
        "ai_output": ai_output,
        "repair_analysis": repair_analysis,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    pseudo_task = {"id": "hourly_schedule_monitor"}
    record_agent_event(
        pseudo_task, "aion_schedule_monitor",
        "successful" if ai_status == "successful" else "failed",
        output=report, error=provider_error, provider=ai_provider,
        reason="Dedicated hourly schedule audit; rolling 24-hour history and lookahead.",
    )
    print(report)


if __name__ == "__main__":
    main()
