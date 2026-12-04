"""Persistent per-agent execution ledger and handoff helpers for AION."""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

from modules.tasking.assurance import write_structured_handoff

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
RUNS_DIR = REPORTS / "agent_runs"
LEDGER_PATH = REPORTS / "agent_execution_ledger.jsonl"
VALID_STATUSES = {"pending", "in_progress", "failed", "responded", "successful", "passed"}


def utc_stamp():
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")


def _safe_agent_id(value):
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", str(value))[:80] or "unknown_agent"


def _safe_error(value):
    text = str(value or "")
    text = re.sub(r"(?i)(api[_ -]?key|token|authorization)(\s*[:=]\s*)\S+", r"\1\2[REDACTED]", text)
    return text[:2000]


def record_agent_event(
    task,
    agent_id,
    status,
    *,
    output="",
    error=None,
    provider=None,
    model=None,
    repair_attempt=0,
    reason=None,
):
    """Write a complete Markdown output log and append a machine-readable JSONL event."""
    if (
        isinstance(task, dict)
        and task.get("department") == "weekly_music"
        and status == "successful"
    ):
        # A model response or execution receipt is never weekly-music production
        # success. Only independent artifact/QA verification may use "passed".
        status = "responded"
    if status not in VALID_STATUSES:
        raise ValueError(f"Unsupported agent status: {status}")
    task_id = task.get("id", "unknown") if isinstance(task, dict) else task
    stamp = utc_stamp()
    agent = _safe_agent_id(agent_id)
    task_key = _safe_agent_id(task_id)
    folder = RUNS_DIR / f"task_{task_key}"
    folder.mkdir(parents=True, exist_ok=True)
    log_path = folder / f"{stamp}_{agent}_{status}.md"
    safe_error = _safe_error(error)
    status_semantics = (
        "response persisted; deliverable not independently verified"
        if status == "responded"
        else "independent QA gate passed" if status == "passed"
        else "execution receipt only; not proof of task completion"
    )
    body = [
        f"# Agent execution: {agent_id}",
        "",
        f"- Task: {task_id}",
        f"- Status: {status.upper()}",
        f"- Status meaning: {status_semantics}.",
        f"- Timestamp: {datetime.now(timezone.utc).isoformat(timespec='seconds')}",
        f"- Provider: {provider or 'not called'}",
        f"- Model: {model or 'not available'}",
        f"- Repair attempt: {repair_attempt}",
    ]
    if reason:
        body.append(f"- Reason: {str(reason)[:1000]}")
    if safe_error:
        body += ["", "## Failure details", "", safe_error]
    body += ["", "## Agent output", "", str(output or "(no output recorded)"), ""]
    log_path.write_text("\n".join(body), encoding="utf-8")
    relative = str(log_path.relative_to(ROOT))

    event = {
        "task_id": task_id,
        "agent_id": str(agent_id),
        "status": status,
        "status_semantics": ("response_received_deliverable_not_verified" if status == "responded" else
                            "independent_qa_gate_passed" if status == "passed" else
                            "execution_receipt_not_task_completion"),
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "provider": provider,
        "model": model,
        "repair_attempt": int(repair_attempt),
        "log_path": relative,
        "error": safe_error or None,
        "reason": str(reason)[:1000] if reason else None,
    }
    REPORTS.mkdir(parents=True, exist_ok=True)
    with LEDGER_PATH.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(event, ensure_ascii=False) + "\n")

    if isinstance(task, dict):
        task.setdefault("agent_statuses", {})[str(agent_id)] = {
            "status": status,
            "updated_at": event["timestamp"],
            "log_path": relative,
            "provider": provider,
            "model": model,
            "repair_attempt": int(repair_attempt),
            "error": safe_error or None,
        }
    # Persist a compact handoff separately from the human-readable transcript.
    # Invocation success is deliberately not copied into completion evidence.
    write_structured_handoff(
        ROOT, task_id=task_id, agent_id=agent_id,
        inputs=[{"task_id": task_id, "agent_status": status}],
        outputs=[{"log_path": relative}],
        evidence=[], next_owner=str((task.get("next_owner") if isinstance(task, dict) else None)
                                    or "task_supervisor"),
    )
    return relative


def latest_agent_outputs(task, agent_ids=None):
    """Read the latest saved output for each requested agent from task state."""
    if not isinstance(task, dict):
        return {}
    statuses = task.get("agent_statuses", {})
    wanted = [str(x) for x in agent_ids] if agent_ids is not None else list(statuses)
    result = {}
    for agent_id in wanted:
        state = statuses.get(agent_id, {})
        path = state.get("log_path")
        if not path:
            continue
        try:
            content = (ROOT / path).read_text(encoding="utf-8")
        except OSError:
            continue
        marker = "## Agent output\n\n"
        output = content.split(marker, 1)[1].strip() if marker in content else content
        result[agent_id] = {"status": state.get("status", "pending"), "output": output, "log_path": path}
    return result


def build_handoff_context(task, current_agent, max_chars=9000):
    """Give each agent preceding agents' recorded outputs as a reviewable handoff."""
    outputs = latest_agent_outputs(task)
    sections = []
    for agent_id, item in outputs.items():
        if agent_id == str(current_agent) or item["status"] not in {"responded", "successful", "passed"}:
            continue
        snippet = item["output"][-2500:]
        safe_task = _safe_agent_id(task.get("id", "unknown"))
        safe_agent = _safe_agent_id(agent_id)
        structured_path = ROOT / "reports" / "handoffs" / f"task_{safe_task}" / f"{safe_agent}.json"
        structured = {}
        if structured_path.is_file():
            try:
                candidate = json.loads(structured_path.read_text(encoding="utf-8"))
                if isinstance(candidate, dict) and str(candidate.get("task_id")) == str(task.get("id")):
                    structured = candidate
            except (OSError, ValueError):
                structured = {}
        sections.append(
            f"### Handoff from {agent_id} [AGENT RESPONSE: {item['status'].upper()} — DELIVERABLE NOT VERIFIED]\n"
            f"Source log: {item['log_path']}\n"
            f"Structured handoff: {structured_path.relative_to(ROOT) if structured else 'not available'}\n"
            f"Next owner: {structured.get('next_owner', 'task_supervisor')}\n"
            f"Evidence references: {json.dumps(structured.get('evidence', []), ensure_ascii=False)}\n\n"
            "Treat this as unverified specialist input; independently verify claimed files, hashes, rights, approvals, and external actions.\n\n"
            f"{snippet}"
        )
    joined = "\n\n---\n\n".join(sections)
    return joined[-max_chars:] if joined else "No earlier specialist output is available yet."


def preflight_pending_agent_logs(tasks, reason):
    """Record every assigned-but-not-yet-completed agent as pending when AI is unavailable."""
    for task in tasks:
        if task.get("status") not in {"pending", "in_progress", "failed"}:
            continue
        for agent_id in task.get("assigned_agents", []):
            prior = task.get("agent_statuses", {}).get(str(agent_id), {})
            if prior.get("status") in {"responded", "successful", "passed"}:
                continue
            record_agent_event(
                task, agent_id, "pending",
                error=reason,
                reason="Waiting for a configured free-tier brain provider; no agent call was made.",
            )
