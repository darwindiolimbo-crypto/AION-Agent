"""Deterministic task lifecycle, capability preflight, and evidence verification.

AI text and agent statuses are never completion evidence. Evidence is checked
against local bytes or explicit external read-back receipts.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path

ACTIVE = {"pending", "in_progress", "failed"}
NON_DISPATCHABLE = {"completed", "cancelled", "rejected", "review_required", "awaiting_approval", "blocked"}
TASK_STATES = ACTIVE | NON_DISPATCHABLE | {"blocked_external"}


def task_in_active_scope(task, scope):
    """Apply owner scope. Strict focus mode is exact-task-ID-only, never department-wide."""
    if not isinstance(task, dict):
        return False
    if not isinstance(scope, dict) or not scope:
        return False
    try:
        task_id = str(int(task.get("id")))
    except (TypeError, ValueError):
        task_id = ""
    raw_allowed_ids = scope.get("allowed_task_ids", [])
    raw_allowed_departments = scope.get("active_departments", [])
    if not isinstance(raw_allowed_ids, (list, tuple, set)):
        return False
    if not isinstance(raw_allowed_departments, (list, tuple, set)):
        return False
    allowed_ids = {str(value) for value in raw_allowed_ids}
    if scope.get("pause_all_other_departments") is True:
        return bool(task_id and task_id in allowed_ids)
    allowed_departments = {str(value) for value in raw_allowed_departments}
    return bool(
        (task_id and task_id in allowed_ids)
        or str(task.get("department", "")) in allowed_departments
    )


def parse_time(value):
    if not value:
        return None
    try:
        result = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if result.tzinfo is None:
        return None
    return result.astimezone(timezone.utc)


def task_is_dispatchable(task, now=None):
    """Only runnable work is dispatched; external blocks wait for recheck/evidence."""
    status = str(task.get("status", "pending")).lower()
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        raise ValueError("dispatch time must be timezone-aware")
    if status in {"pending", "failed"}:
        due = parse_time(task.get("not_before"))
        return due is None and not task.get("not_before") or bool(due and due <= current.astimezone(timezone.utc))
    if status == "blocked_external":
        block = task.get("external_blocker") or {}
        due = parse_time(block.get("recheck_at"))
        # Time alone never re-dispatches unchanged external blockers. An owner or
        # authorized operator must explicitly request a recheck after changing evidence.
        return bool(block.get("recheck_requested")) and (due is None or due <= current.astimezone(timezone.utc))
    return False


def block_on_external(task, *, owner, action, reason, recheck_at):
    if not all(str(x).strip() for x in (owner, action, reason, recheck_at)):
        raise ValueError("external blockers require owner, exact action, reason and recheck_at")
    if parse_time(recheck_at) is None:
        raise ValueError("recheck_at must be an offset-aware ISO-8601 timestamp")
    task["status"] = "blocked_external"
    task["external_blocker"] = {
        "owner": str(owner), "action": str(action), "reason": str(reason),
        "recheck_at": str(recheck_at), "recheck_requested": False,
        "set_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    return task


def record_failure(task, error, now=None, max_failures=5):
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        raise ValueError("failure time must be timezone-aware")
    recovery = task.setdefault("recovery", {})
    failures = int(recovery.get("failure_count", 0)) + 1
    recovery.update({"failure_count": failures, "last_failure_at": current.isoformat(),
                     "last_error": str(error)[:1200]})
    if failures >= max_failures:
        task["status"] = "blocked"
        task["blocked_reason"] = str(error)[:1200]
        recovery["next_retry_at"] = None
    else:
        delay = min(360, 15 * (2 ** (failures - 1)))
        retry = current + timedelta(minutes=delay)
        recovery["next_retry_at"] = retry.isoformat()
        task["not_before"] = retry.isoformat()
        task["status"] = "failed"
    return task["status"]


def deterministic_metrics(*, target, actual, deadline, now):
    """Compute counts and remaining-time pace in code, never in an LLM prompt."""
    target, actual = int(target), int(actual)
    end, current = parse_time(deadline), parse_time(now)
    if target < 0 or actual < 0 or end is None or current is None:
        raise ValueError("target/actual must be non-negative and deadline/now offset-aware")
    remaining = max(0, (end - current).total_seconds())
    gap = max(0, target - actual)
    days = remaining / 86400
    return {"target": target, "actual": actual, "gap": gap,
            "remaining_seconds": int(remaining), "remaining_days": round(days, 4),
            "required_per_day": round(gap / days, 2) if days else (0 if gap == 0 else None),
            "deadline_passed": remaining == 0}


def _safe_file(root, relative):
    root = Path(root).resolve()
    candidate = (root / str(relative)).resolve()
    if candidate != root and root not in candidate.parents:
        raise ValueError("evidence path escapes repository root")
    return candidate


def verify_evidence_item(item, root):
    """Verify one evidence record; never accept empty-file hashes or claimed tests."""
    if not isinstance(item, dict):
        return False, "evidence must be an object"
    kind = item.get("kind")
    if kind == "file":
        try:
            path = _safe_file(root, item.get("path", ""))
        except (TypeError, ValueError, OSError) as exc:
            return False, f"invalid file path: {exc}"
        if not path.is_file():
            return False, "file does not exist"
        size = path.stat().st_size
        try:
            declared_size = int(item.get("size_bytes", -1))
        except (TypeError, ValueError):
            declared_size = -1
        if size <= 0 or declared_size != size:
            return False, "file is empty or byte size does not match"
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if not re.fullmatch(r"[0-9a-f]{64}", str(item.get("sha256", ""))) or digest != item["sha256"]:
            return False, "SHA-256 does not match actual file bytes"
        return True, {"kind": "file", "path": str(path.relative_to(Path(root).resolve())),
                      "size_bytes": size, "sha256": digest}
    if kind == "ci_run":
        run_id = str(item.get("run_id", ""))
        url = str(item.get("url", ""))
        if not run_id.isdigit() or not url.startswith("https://github.com/") or "/actions/runs/" + run_id not in url:
            return False, "CI evidence needs a real GitHub Actions run ID and matching URL"
        if item.get("conclusion") != "success":
            return False, "CI run conclusion is not success"
        try:
            passed, failed = int(item.get("tests_passed", 0)), int(item.get("tests_failed", 0))
        except (TypeError, ValueError):
            return False, "CI test counts must be integers"
        if passed < 1:
            return False, "CI evidence must report a positive executed-test count"
        if failed != 0:
            return False, "CI evidence reports failed tests"
        return True, {"kind": kind, "run_id": run_id, "url": url,
                      "tests_passed": passed, "conclusion": "success"}
    if kind == "youtube_readback":
        video_id = str(item.get("video_id", "")).strip()
        channel_id = str(item.get("channel_id", "")).strip()
        verified_at = parse_time(item.get("verified_at"))
        visibility = item.get("visibility")
        if not video_id or not channel_id or not verified_at or visibility not in {"public", "unlisted", "private"}:
            return False, "YouTube read-back needs video ID, channel ID, visibility and timestamp"
        if item.get("readback_verified") is not True or item.get("readback_source") != "youtube_data_api":
            return False, "YouTube API read-back was not verified"
        return True, {"kind": kind, "video_id": video_id, "channel_id": channel_id,
                      "visibility": visibility, "verified_at": verified_at.isoformat()}
    return False, "unsupported evidence kind"


def verify_completion_evidence(task, root):
    evidence = task.get("completion_evidence", [])
    if not isinstance(evidence, list) or not evidence:
        return False, ["no completion_evidence records"]
    verified, errors, kinds = [], [], set()
    for index, item in enumerate(evidence):
        ok, result = verify_evidence_item(item, root)
        if ok:
            verified.append(result)
            kinds.add(result["kind"])
        else:
            errors.append(f"evidence[{index}]: {result}")
    required = task.get("required_evidence", [])
    if not isinstance(required, list):
        errors.append("required_evidence must be a list")
    else:
        for kind in required:
            if kind not in kinds:
                errors.append(f"required evidence kind missing or unverified: {kind}")
    return not errors, errors if errors else verified


def capability_preflight(task):
    """Check only declared prerequisites; never expose secret values in results."""
    config = task.get("preflight") or {}
    missing = []
    for name in config.get("required_env", []):
        if not os.getenv(str(name)):
            missing.append({"kind": "secret", "name": str(name), "owner": "repository_owner",
                            "action": f"Configure GitHub Actions secret {name}."})
    for command in config.get("required_commands", []):
        if not shutil.which(str(command)):
            missing.append({"kind": "tool", "name": str(command), "owner": "workflow_maintainer",
                            "action": f"Install or provide executable {command} on the selected runner."})
    if config.get("require_gpu"):
        if not shutil.which("nvidia-smi"):
            missing.append({"kind": "gpu", "name": "nvidia-smi", "owner": "runner_owner",
                            "action": "Attach a CUDA-capable runner or remove the GPU requirement if CPU is supported."})
    return {"ready": not missing, "missing": missing}


def persist_task_snapshot(root, task):
    """Write a per-task atomic snapshot alongside the legacy aggregate queue."""
    task_id = re.sub(r"[^A-Za-z0-9_.-]", "_", str(task.get("id", "unknown")))
    folder = Path(root) / "data" / "task_state"
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"task_{task_id}.json"
    temp = target.with_suffix(".json.tmp")
    temp.write_text(json.dumps(task, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(target)
    return target


def write_structured_handoff(root, *, task_id, agent_id, inputs, outputs, evidence, next_owner):
    """Persist a compact, machine-readable handoff with one accountable next owner."""
    if not str(next_owner).strip():
        raise ValueError("handoff next_owner is required")
    record = {"schema_version": 1, "task_id": task_id, "agent_id": str(agent_id),
              "inputs": inputs if isinstance(inputs, list) else [],
              "outputs": outputs if isinstance(outputs, list) else [],
              "evidence": evidence if isinstance(evidence, list) else [],
              "next_owner": str(next_owner),
              "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    folder = Path(root) / "reports" / "handoffs" / f"task_{task_id}"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{re.sub(r'[^A-Za-z0-9_.-]', '_', str(agent_id))}.json"
    temp = path.with_suffix(".json.tmp")
    temp.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(path)
    return path
