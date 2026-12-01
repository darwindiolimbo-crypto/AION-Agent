"""Deterministic retry policy for failed AION tasks.

Pending tasks are dispatched normally. Failed tasks are retried with bounded
exponential backoff. Exhausted tasks become blocked for human intervention;
approval/review states are never auto-dispatched.
"""
from datetime import datetime, timedelta, timezone

RETRYABLE_STATUSES = {"pending", "failed"}
HUMAN_GATED_STATUSES = {"review_required", "approved", "rejected", "completed", "blocked"}
DEFAULT_MAX_FAILURE_RETRIES = 5
DEFAULT_BACKOFF_MINUTES = 15
MAX_BACKOFF_MINUTES = 360


def parse_timestamp(value):
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except (TypeError, ValueError):
        return None


def retry_delay_minutes(failure_count, base_minutes=DEFAULT_BACKOFF_MINUTES):
    """15, 30, 60, 120... capped at six hours."""
    count = max(1, int(failure_count))
    return min(MAX_BACKOFF_MINUTES, max(1, int(base_minutes)) * (2 ** (count - 1)))


def task_is_dispatchable(task, now=None, max_retries=DEFAULT_MAX_FAILURE_RETRIES):
    """Return whether a task may be claimed by an AI worker at this time."""
    if not isinstance(task, dict) or task.get("status") not in RETRYABLE_STATUSES:
        return False
    if task.get("status") == "pending":
        return True
    failures = int(task.get("recovery", {}).get("failure_count", 0) or 0)
    if failures >= max_retries:
        return False
    due = parse_timestamp(task.get("recovery", {}).get("next_retry_at"))
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    return due is None or due <= current.astimezone(timezone.utc)


def record_task_failure(task, error, now=None, max_retries=DEFAULT_MAX_FAILURE_RETRIES):
    """Persist a retry schedule; return the resulting task status."""
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    current = current.astimezone(timezone.utc)
    recovery = task.setdefault("recovery", {})
    failures = int(recovery.get("failure_count", 0) or 0) + 1
    recovery.update({
        "failure_count": failures,
        "last_failure_at": current.isoformat(timespec="seconds").replace("+00:00", "Z"),
        "last_error": str(error)[:1200],
        "last_recovery_action": "retry_scheduled" if failures < max_retries else "escalated_to_human",
    })
    task["last_error"] = str(error)[:700]
    task["last_attempt_at"] = current.isoformat(timespec="seconds").replace("+00:00", "Z")
    if failures >= max_retries:
        recovery["next_retry_at"] = None
        task["status"] = "blocked"
        recovery["blocked_reason"] = (
            f"Automatic recovery exhausted after {failures} failures. "
            "Human intervention is required; inspect recovery.last_error and agent logs."
        )
    else:
        delay = retry_delay_minutes(failures)
        due = current + timedelta(minutes=delay)
        recovery["next_retry_at"] = due.isoformat(timespec="seconds").replace("+00:00", "Z")
        recovery["blocked_reason"] = None
        task["status"] = "failed"
    return task["status"]


def mark_task_dispatch_started(task, now=None):
    """Record a real AI dispatch without consuming the failure retry budget."""
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    recovery = task.setdefault("recovery", {})
    recovery["dispatch_count"] = int(recovery.get("dispatch_count", 0) or 0) + 1
    recovery["last_dispatched_at"] = current.astimezone(timezone.utc).isoformat(
        timespec="seconds"
    ).replace("+00:00", "Z")
    recovery["state"] = "diagnosing" if task.get("status") == "failed" else "running"
    recovery.pop("next_retry_at", None)


def mark_task_recovered(task):
    """Clear transient failure scheduling after a successful specialist cycle."""
    recovery = task.setdefault("recovery", {})
    recovery["state"] = "active"
    recovery["last_recovery_action"] = "ai_cycle_completed"
    recovery["failure_count"] = 0
    recovery["next_retry_at"] = None
    recovery["blocked_reason"] = None
