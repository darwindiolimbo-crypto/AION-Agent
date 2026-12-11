"""Authenticated AION web workplace API.

Run behind an HTTPS reverse proxy or Cloudflare Tunnel. Never expose the
development server directly to the public internet.
"""
import hmac
import json
import os
import threading
from contextlib import redirect_stdout, redirect_stderr
from datetime import datetime, timezone
from pathlib import Path

from web.worker_state import claim_worker, finish_worker, get_worker_state
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel, Field

from modules.brain import router as brain
from modules.brain.memory import (load as memory_load, save as memory_save, remember as memory_remember, recall as memory_recall, context_for as memory_context)
from modules.departments.manager import DEPARTMENTS
from modules.tasking.assurance import task_in_active_scope, task_is_dispatchable
from modules.tasking.policy import dependencies_ready

ROOT = Path(__file__).resolve().parents[1]
WORKPLACE_BUILD_ID = "2026.12.11-pixel-floor-r3"
TASK_FILE = ROOT / "data" / "tasks.json"
LOG_FILE = ROOT / "logs" / "agent.log"
APPROVAL_FILE = ROOT / "data" / "web_approval_decisions.json"
INDEX_FILE = Path(__file__).with_name("index.html")
CONFIG_FILE = ROOT / "config.json"
LOCK = threading.RLock()
WORKER_THREAD = None

app = FastAPI(
    title="AION Workplace API",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)
security = HTTPBasic(auto_error=False)


def require_auth(credentials: Optional[HTTPBasicCredentials] = Depends(security)):
    # Codespaces private forwarded ports are access-controlled by GitHub sign-in.
    # Keep this bypass opt-in and Codespaces-only; never use it on a public host.
    if (
        os.getenv("CODESPACES", "").lower() == "true"
        and os.getenv("AION_CODESPACES_PRIVATE_PORT_AUTH", "").lower() == "true"
    ):
        return "codespaces-private-port"

    expected_user = os.getenv("AION_WEB_USERNAME", "")
    expected_password = os.getenv("AION_WEB_PASSWORD", "")
    if not expected_user or not expected_password:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AION web authentication is not configured.",
        )
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Workplace credentials are required.",
            headers={"WWW-Authenticate": "Basic"},
        )
    user_ok = hmac.compare_digest(
        credentials.username.encode(), expected_user.encode()
    )
    password_ok = hmac.compare_digest(
        credentials.password.encode(), expected_password.encode()
    )
    if not (user_ok and password_ok):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid workplace credentials.",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials.username


def read_json(path: Path, default):
    try:
        with path.open(encoding="utf-8") as handle:
            value = json.load(handle)
        return value
    except (OSError, json.JSONDecodeError):
        return default


def paid_ai_enabled():
    """Paid model inference requires an explicit config opt-in; default is free-only."""
    config = read_json(CONFIG_FILE, {})
    value = config.get("aion_allow_paid", False) if isinstance(config, dict) else False
    return value is True or (isinstance(value, str) and value.strip().lower() in ("1", "true", "yes", "on"))


def write_json(path: Path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", encoding="utf-8") as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    os.replace(temp, path)


def tasks_snapshot():
    tasks = read_json(TASK_FILE, [])
    if not isinstance(tasks, list):
        raise HTTPException(500, "Task store is not a JSON list.")
    return tasks




def agent_activity_snapshot(tasks, scope=None):
    """Summarize the latest per-agent state inside the active owner scope."""
    scoped_tasks = (
        tasks if scope is None
        else [task for task in tasks if task_in_active_scope(task, scope)]
    )
    latest = {}
    for task in scoped_tasks:
        for agent_id, state in (task.get("agent_statuses") or {}).items():
            if not isinstance(state, dict):
                continue
            candidate = dict(state)
            candidate["agent_id"] = str(agent_id)
            candidate["task_id"] = task.get("id")
            candidate["task_status"] = task.get("status")
            candidate["department"] = task.get("department", "unspecified")
            previous = latest.get(str(agent_id))
            if previous is None or str(candidate.get("updated_at", "")) >= str(previous.get("updated_at", "")):
                latest[str(agent_id)] = candidate

    counts = {"running": 0, "pending": 0, "failed": 0, "completed": 0}
    for state in latest.values():
        status_value = str(state.get("status", "pending")).lower()
        bucket = (
            "running" if status_value in {"in_progress", "running"} else
            "completed" if status_value in {"successful", "passed", "responded", "completed"} else
            "failed" if status_value == "failed" else "pending"
        )
        counts[bucket] += 1
    return {
        "counts": counts,
        "agents": list(latest.values()),
        "scope_filtered": scope is not None,
    }


def dispatcher_queue_snapshot(tasks, active_scope):
    """Use the same status, retry and owner-scope rules as the live dispatcher."""
    excluded = {"5", "34"}
    eligible_pending = []
    eligible_failed = []
    deferred_scope = 0
    deferred_retry = 0
    deferred_dependencies = 0
    reserved = 0
    for task in tasks:
        task_status = str(task.get("status", "pending")).lower()
        if task_status not in {"pending", "failed"}:
            continue
        task_id = str(task.get("id", ""))
        if task_id in excluded:
            reserved += 1
            continue
        if not task_is_dispatchable(task):
            deferred_retry += 1
            continue
        if not task_in_active_scope(task, active_scope):
            deferred_scope += 1
            continue
        if not dependencies_ready(task, tasks):
            deferred_dependencies += 1
            continue
        if task_status == "failed":
            eligible_failed.append(task)
        else:
            eligible_pending.append(task)

    return {
        "eligible_pending": len(eligible_pending),
        "eligible_retryable_failed": len(eligible_failed),
        "eligible_tasks": len(eligible_pending) + len(eligible_failed),
        "eligible_task_ids": [str(task.get("id")) for task in eligible_pending + eligible_failed],
        "deferred_pending": deferred_scope + deferred_retry + deferred_dependencies + reserved,
        "deferred_scope": deferred_scope,
        "deferred_retry": deferred_retry,
        "deferred_dependencies": deferred_dependencies,
        "reserved_tasks": reserved,
        "active_scope_mode": (active_scope or {}).get("mode", "unrestricted"),
        "active_departments": (active_scope or {}).get("active_departments", []),
    }


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class TaskCreate(BaseModel):
    description: str = Field(min_length=3, max_length=4000)
    department: Optional[str] = Field(default=None, max_length=80)


class TaskStatus(BaseModel):
    status: str = Field(pattern="^(pending|in_progress|review_required|completed|rejected)$")


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=12000)
    provider: str = Field(default="gemini", pattern="^gemini$")


class MemoryCreate(BaseModel):
    content: str = Field(min_length=3, max_length=2000)
    category: str = Field(default="general", max_length=80)


class ApprovalDecision(BaseModel):
    decision: str = Field(pattern="^(approved|rejected)$")
    note: str = Field(default="", max_length=2000)

class CommunicationMessageCreate(BaseModel):
    recipient: str = Field(min_length=1, max_length=128, pattern="^[A-Za-z0-9_.:@*-]+$")
    body: str = Field(min_length=1, max_length=20000)
    task_id: Optional[str] = Field(default=None, max_length=128)
    message_type: str = Field(default="message", max_length=64, pattern="^[A-Za-z0-9_.:@*-]+$")
    subject: str = Field(default="", max_length=240)
    metadata: dict = Field(default_factory=dict)
    correlation_id: Optional[str] = Field(default=None, max_length=128)
    reply_to: Optional[str] = Field(default=None, max_length=128)
    idempotency_key: Optional[str] = Field(default=None, max_length=128)


class CommunicationAcknowledge(BaseModel):
    agent_id: str = Field(min_length=1, max_length=128, pattern="^[A-Za-z0-9_.:@*-]+$")


@app.get("/", response_class=HTMLResponse)
def workplace_home(_: str = Depends(require_auth)):
    # Prefer the editable static asset in a source checkout. Some deployment
    # bundles omit non-Python files, so fall back to the packaged UI module.
    try:
        html = INDEX_FILE.read_text(encoding="utf-8")
    except OSError:
        try:
            from .frontend import INDEX_HTML
            html = INDEX_HTML
        except (ImportError, AttributeError):
            raise HTTPException(
                500,
                "Workplace UI bundle is unavailable. Deploy the web/frontend.py module.",
            )
    return HTMLResponse(
        html,
        headers={
            "Cache-Control": "no-store",
            "X-AION-Workplace-Build": WORKPLACE_BUILD_ID,
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "no-referrer",
            "Content-Security-Policy": (
                "default-src 'self'; script-src 'self' 'unsafe-inline'; "
                "style-src 'self' 'unsafe-inline'; connect-src 'self'; "
                "img-src 'self' data:; object-src 'none'; base-uri 'none'; "
                "frame-ancestors 'none'"
            ),
        },
    )


@app.get("/api/status")
def api_status(_: str = Depends(require_auth)):
    # Refresh provider credentials on every poll so newly-created/updated provider.env
    # files work without requiring a process restart.
    brain.load_local_env()
    tasks = tasks_snapshot()
    counts = {}
    for task in tasks:
        key = str(task.get("status", "unknown"))
        counts[key] = counts.get(key, 0) + 1

    os.environ["AION_ALLOW_PAID"] = "true" if paid_ai_enabled() else "false"
    providers = brain.provider_status()
    gemini = providers.get("gemini", {})
    active_scope = read_json(ROOT / "data" / "active_task_scope.json", {})
    queue = dispatcher_queue_snapshot(tasks, active_scope)
    local_enabled = local_worker_enabled()

    return {
        "agent": "AION",
        "workplace": "online",
        "ui_mode": "2d_pixel_floor",
        "build_id": WORKPLACE_BUILD_ID,
        "time": now(),
        "task_counts": counts,
        "task_total": len(tasks),
        "task_execution_owner": (
            "AION local worker (enabled; started from Workplace)"
            if local_enabled else "GitHub Actions on main"
        ),
        "local_worker_enabled": local_enabled,
        "worker_queue": queue,
        "providers": providers,
        "gemini_ready": bool(gemini.get("configured")),
        "gemini_health_stale": bool(gemini.get("health_stale", True)),
        "agent_activity": agent_activity_snapshot(tasks, active_scope),
        "active_task_scope": {
            "mode": active_scope.get("mode", "unrestricted") if isinstance(active_scope, dict) else "unrestricted",
            "active_departments": active_scope.get("active_departments", []) if isinstance(active_scope, dict) else [],
            "allowed_task_ids": active_scope.get("allowed_task_ids", []) if isinstance(active_scope, dict) else [],
        },
        "process_model": {
            "uvicorn_workers": 1,
            "dispatcher": "single Workplace process with a cross-process SQLite claim",
        },
        "free_only_mode": not paid_ai_enabled(),
        "worker": worker_snapshot(),
    }


def local_worker_enabled():
    """Use the repository config as the source of truth for local worker enablement."""
    config = read_json(CONFIG_FILE, {})
    value = config.get("aion_local_worker_enabled", False) if isinstance(config, dict) else False
    return value is True or (isinstance(value, str) and value.strip().lower() in ("1", "true", "yes", "on"))


def worker_snapshot():
    snapshot = get_worker_state()
    try:
        snapshot["recent_output"] = "\\n".join(LOG_FILE.read_text(encoding="utf-8", errors="replace").splitlines()[-8:])
    except OSError:
        snapshot["recent_output"] = ""
    return snapshot


def _apply_worker_environment(task_ids=None):
    """Apply an isolated worker filter and return the previous environment values."""
    keys = (
        "AION_TASK_IDS", "AION_EXCLUDE_TASK_IDS", "AION_MAX_TASKS_PER_RUN",
        "AION_MAX_SPECIALISTS_PER_TASK", "AION_WORKER_LOCK_PATH", "AION_ALLOW_PAID",
    )
    previous = {key: os.environ.get(key) for key in keys}
    if task_ids is None:
        os.environ.pop("AION_TASK_IDS", None)
    else:
        os.environ["AION_TASK_IDS"] = ",".join(str(int(value)) for value in task_ids)
    os.environ["AION_EXCLUDE_TASK_IDS"] = "5,34"
    os.environ["AION_MAX_TASKS_PER_RUN"] = "1"
    os.environ.pop("AION_MAX_SPECIALISTS_PER_TASK", None)
    os.environ["AION_WORKER_LOCK_PATH"] = str(ROOT / ".aion_worker.lock")
    os.environ["AION_ALLOW_PAID"] = "true" if paid_ai_enabled() else "false"
    return previous


def _restore_worker_environment(previous):
    for key, value in previous.items():
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value


def run_worker_batch(owner_pid, task_ids=None):
    started = now()
    previous_environment = _apply_worker_environment(task_ids)
    try:
        # Reload credentials in the long-lived Workplace process immediately before dispatch.
        brain.load_local_env()
        LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        with LOG_FILE.open("a", encoding="utf-8") as log:
            log.write(f"\n[{started}] AION local worker batch started.\n")
            log.flush()
            with redirect_stdout(log), redirect_stderr(log):
                from cloud_worker import main as cloud_worker_main
                cloud_worker_main()
            log.write(f"\n[{now()}] AION local worker batch finished.\n")
    except Exception as error:
        message = f"{type(error).__name__}: {str(error)[:700]}"
        try:
            with LOG_FILE.open("a", encoding="utf-8") as log:
                log.write(f"\n[{now()}] WORKER ERROR: {message}\n")
        except OSError:
            pass
        finish_worker(owner_pid, "error", now(), error=message)
    else:
        finish_worker(owner_pid, "idle", now())
    finally:
        _restore_worker_environment(previous_environment)


@app.get("/api/worker")
def api_worker(_: str = Depends(require_auth)):
    return worker_snapshot()


@app.post("/api/worker/start", status_code=202)
def start_worker(_: str = Depends(require_auth)):
    global WORKER_THREAD
    # Pick up provider.env changes without requiring a Workplace restart.
    brain.load_local_env()
    os.environ["AION_ALLOW_PAID"] = "true" if paid_ai_enabled() else "false"
    if not local_worker_enabled():
        raise HTTPException(
            409,
            "Local worker is disabled. Set aion_local_worker_enabled=true in config.json or AION_LOCAL_WORKER_ENABLED=true.",
        )
    if not brain.configured("gemini"):
        raise HTTPException(
            503,
            "Gemini is required by the active Roblox production policy. Workplace reloaded provider.env but GEMINI_API_KEY is unavailable.",
        )
    tasks = tasks_snapshot()
    active_scope = read_json(ROOT / "data" / "active_task_scope.json", {})
    queue = dispatcher_queue_snapshot(tasks, active_scope)
    if not queue["eligible_tasks"]:
        raise HTTPException(
            409,
            "No dispatchable tasks under the active owner scope. Check retry timing, reserved task IDs, and the active task allow-list.",
        )
    # Verify Gemini is actually answering now, not merely configured in provider.env.
    # This happens only after an explicit authenticated dispatch request.
    try:
        receipt = brain.ask_with_metadata(
            "Reply with exactly AION_PROVIDER_PREFLIGHT_OK and no other text.",
            provider="gemini",
            history=[],
            system_prompt=(
                "AION Workplace dispatcher preflight. Do not perform task work. "
                "Reply exactly AION_PROVIDER_PREFLIGHT_OK."
            ),
        )
        if receipt.get("provider") != "gemini" or str(receipt.get("text", "")).strip() != "AION_PROVIDER_PREFLIGHT_OK":
            raise RuntimeError("Gemini did not return the exact provider preflight response.")
    except Exception as error:
        raise HTTPException(
            502,
            "Gemini live preflight failed; no task was dispatched: "
            + f"{type(error).__name__}: {str(error)[:300]}",
        ) from error

    # General queue mode deliberately has no targeted task filter.
    claimed, _ = claim_worker(os.getpid(), now())
    if not claimed:
        return {"started": False, "worker": worker_snapshot()}
    try:
        thread = threading.Thread(
            target=run_worker_batch,
            args=(os.getpid(), None),
            name="aion-local-worker",
            daemon=True,
        )
        WORKER_THREAD = thread
        thread.start()
    except Exception as error:
        finish_worker(os.getpid(), "error", now(), error=f"{type(error).__name__}: {str(error)[:700]}")
        raise HTTPException(500, "AION worker thread could not be started.") from error
    return {
        "started": True,
        "provider_preflight": {
            "status": "successful",
            "provider": receipt.get("provider"),
            "model": receipt.get("model"),
            "request_id": receipt.get("request_id"),
            "latency_ms": receipt.get("latency_ms"),
            "checked_at": now(),
        },
        "eligible_task_ids": queue["eligible_task_ids"],
        "worker": worker_snapshot(),
    }


@app.get("/api/schedules")
def api_schedules(_: str = Depends(require_auth)):
    """Expose registered agent cadences and actual workflow cron schedules."""
    inventory = read_json(ROOT / "data" / "agent_inventory_schedule.json", {})
    now_utc = datetime.now(timezone.utc)
    try:
        from scripts.aion_schedule_monitor import (
            collect_scheduled_events, collect_overdue_scheduled_events,
        )
        tasks = tasks_snapshot()
        upcoming = collect_scheduled_events(inventory, now_utc, tasks)
        overdue = collect_overdue_scheduled_events(inventory, now_utc, tasks)
        schedule_error = None
    except Exception as error:
        upcoming, overdue = [], []
        schedule_error = f"{type(error).__name__}: {str(error)[:300]}"
    import re
    workflows = []
    for path in sorted((ROOT / ".github" / "workflows").glob("*.yml")):
        try:
            content = path.read_text(encoding="utf-8")
        except OSError:
            continue
        for cron in re.findall(r"""cron:\s*["']([^"']+)["']""", content):
            workflows.append({"name": path.stem, "file": path.name, "cron_utc": cron})
    return {
        "checked_at": now_utc.isoformat(),
        "timezone": inventory.get("daily_cycle", {}).get("timezone", "Asia/Manila"),
        "daily_cycle": inventory.get("daily_cycle", {}),
        "agents": inventory.get("agents", []),
        "upcoming": upcoming,
        "overdue": overdue,
        "workflows": workflows,
        "error": schedule_error,
    }


@app.get("/api/tasks")
def api_tasks(_: str = Depends(require_auth)):
    return tasks_snapshot()




@app.post("/api/tasks/{task_id}/run", status_code=202)
def run_targeted_task(task_id: int, _: str = Depends(require_auth)):
    """Gemini-preflight and dispatch one pending or retry-due failed task by ID."""
    global WORKER_THREAD
    if task_id <= 0:
        raise HTTPException(400, "Task ID must be a positive integer.")
    if task_id in {5, 34}:
        raise HTTPException(409, "Tasks 5 and 34 are reserved for their dedicated dispatch workflows.")
    brain.load_local_env()
    if not local_worker_enabled():
        raise HTTPException(409, "Local worker is disabled; enable it in config.json before targeted dispatch.")
    if not brain.configured("gemini"):
        raise HTTPException(503, "Gemini is required by the active Roblox production policy; targeted dispatch was not started.")
    with LOCK:
        tasks = tasks_snapshot()
        task = next((item for item in tasks if str(item.get("id")) == str(task_id)), None)
        if task is None:
            raise HTTPException(404, f"Task #{task_id} was not found.")
        active_scope = read_json(ROOT / "data" / "active_task_scope.json", {})
        if not task_in_active_scope(task, active_scope):
            raise HTTPException(
                409,
                f"Task #{task_id} is outside the active owner scope; strict focus permits only explicitly allowed task IDs.",
            )
        if not task_is_dispatchable(task):
            raise HTTPException(409, f"Task #{task_id} is not currently dispatchable; current status is {task.get('status')} and its retry gate may not have opened.")
        from modules.tasking.policy import dependencies_ready
        if not dependencies_ready(task, tasks):
            raise HTTPException(409, f"Task #{task_id} has unfinished dependencies.")
        if not str(task.get("description", "")).strip():
            raise HTTPException(409, f"Task #{task_id} has no task description.")
        claimed, state = claim_worker(os.getpid(), now())
        if not claimed:
            return {"started": False, "reason": "worker_already_running", "worker": worker_snapshot()}
        try:
            # Make a real Gemini request, as required by the active Roblox production policy.
            receipt = brain.ask_with_metadata(
                "Reply with exactly AION_PROVIDER_PREFLIGHT_OK and no other text.",
                provider="gemini", history=[],
                system_prompt="AION provider connectivity preflight. Do not perform task work. Reply exactly AION_PROVIDER_PREFLIGHT_OK.",
            )
            response_text = str(receipt.get("text", "")).strip()
            if receipt.get("provider") != "gemini" or response_text != "AION_PROVIDER_PREFLIGHT_OK":
                raise RuntimeError("AI provider preflight did not return the exact expected response.")
            task["provider_preflight"] = {
                "status": "successful",
                "provider": receipt.get("provider"),
                "model": receipt.get("model"),
                "request_id": receipt.get("request_id"),
                "latency_ms": receipt.get("latency_ms"),
                "checked_at": now(),
            }
            task["dispatch_requested_at"] = now()
            task["dispatch_source"] = "authenticated_workplace_targeted_api"
            write_json(TASK_FILE, tasks)
        except Exception as error:
            finish_worker(os.getpid(), "error", now(), error=f"AI provider preflight failed: {type(error).__name__}: {str(error)[:500]}")
            raise HTTPException(502, f"Live AI provider preflight failed; Task #{task_id} was not dispatched: {type(error).__name__}: {str(error)[:300]}") from error
        try:
            thread = threading.Thread(
                target=run_worker_batch,
                args=(os.getpid(), (task_id,)),
                name=f"aion-task-{task_id}-worker",
                daemon=True,
            )
            WORKER_THREAD = thread
            thread.start()
        except Exception as error:
            finish_worker(os.getpid(), "error", now(), error=f"{type(error).__name__}: {str(error)[:700]}")
            raise HTTPException(500, f"Task #{task_id} worker could not be started.") from error
    return {
        "started": True,
        "task_id": task_id,
        "task_filter": [task_id],
        "provider_preflight": task["provider_preflight"],
        "worker": worker_snapshot(),
    }


@app.post("/api/tasks", status_code=201)
def create_task(payload: TaskCreate, _: str = Depends(require_auth)):
    if payload.department and payload.department not in DEPARTMENTS:
        raise HTTPException(400, "Unknown department.")
    active_scope = read_json(ROOT / "data" / "active_task_scope.json", {})
    if not isinstance(active_scope, dict) or "pause_all_other_departments" not in active_scope:
        raise HTTPException(503, "Canonical active task scope is unavailable; task creation is disabled.")
    if active_scope.get("pause_all_other_departments") is True:
        raise HTTPException(
            409,
            "New task creation is paused by the active owner focus. Work must remain attached to an explicitly allowed task ID.",
        )
    with LOCK:
        tasks = tasks_snapshot()
        task_id = max(
            (int(task.get("id", 0)) for task in tasks
             if str(task.get("id", "")).isdigit()),
            default=0,
        ) + 1
        task = {
            "id": task_id,
            "description": payload.description.strip(),
            "status": "pending",
            "created": now(),
            "source": "aion_web_workplace",
        }
        if payload.department:
            task["department"] = payload.department
        tasks.append(task)
        write_json(TASK_FILE, tasks)
    return task


@app.patch("/api/tasks/{task_id}")
def update_task(task_id: int, payload: TaskStatus, _: str = Depends(require_auth)):
    with LOCK:
        tasks = tasks_snapshot()
        for task in tasks:
            if task.get("id") == task_id:
                task["status"] = payload.status
                task["updated"] = now()
                write_json(TASK_FILE, tasks)
                return task
    raise HTTPException(404, "Task not found.")


@app.get("/api/pixel-studio")
def api_pixel_studio(_: str = Depends(require_auth)):
    """Live 2D pixel-worker state plus inventory of real episode production files."""
    tasks = tasks_snapshot()
    parent = next((item for item in tasks if str(item.get("id")) == "42"), None)
    worker_ids = (
        "pixel_art_director", "pixel_character_artist",
        "pixel_background_artist", "sprite_animator",
        "pixel_scene_compositor",
    )
    pixel_worker_set = set(worker_ids)
    episode_candidates = [
        item for item in tasks
        if str(item.get("id")) != "42"
        and item.get("department") == "roblox_story_game"
        and pixel_worker_set.issubset(set(item.get("assigned_agents") or []))
    ]
    episode = max(
        episode_candidates,
        key=lambda item: int(item.get("id", 0)) if str(item.get("id", "")).isdigit() else 0,
        default=None,
    )
    # Prefer the latest episode-scoped state. Never borrow an agent's latest
    # status from an unrelated task.
    selected_task = episode or parent
    selected_statuses = (selected_task or {}).get("agent_statuses") or {}
    assigned = set((selected_task or {}).get("assigned_agents") or [])
    agents = []
    for agent_id in worker_ids:
        state = selected_statuses.get(agent_id, {})
        status_value = state.get("status") if isinstance(state, dict) else None
        if not status_value:
            status_value = "assigned" if agent_id in assigned else "not_assigned"
        agents.append({
            "agent_id": agent_id,
            "status": status_value,
            "task_id": (selected_task or {}).get("id"),
            "updated_at": state.get("updated_at") if isinstance(state, dict) else None,
            "error": state.get("error") if isinstance(state, dict) else None,
            "log_path": state.get("log_path") if isinstance(state, dict) else None,
        })
    production_root = (ROOT / "production").resolve()
    allowed_suffixes = {".png", ".gif", ".webp", ".jpg", ".jpeg", ".mp4", ".webm", ".json", ".aseprite"}
    assets = []
    scan_roots = ["production/roblox_story_game"]
    # The active Workplace project is Roblox Story Game. Do not repeatedly walk
    # every historical production department on each browser poll.
    scan_root = production_root / "roblox_story_game"
    if scan_root.is_dir():
        for path in scan_root.rglob("*"):
            if path.is_symlink() or not path.is_file() or path.suffix.lower() not in allowed_suffixes:
                continue
            resolved_path = path.resolve()
            if not resolved_path.is_relative_to(production_root):
                continue
            rel = resolved_path.relative_to(ROOT).as_posix()
            try:
                size = path.stat().st_size
            except OSError:
                continue
            if size <= 0:
                continue
            suffix = path.suffix.lower()
            kind = "image" if suffix in {".png", ".gif", ".webp", ".jpg", ".jpeg"} else ("video" if suffix in {".mp4", ".webm"} else "manifest")
            assets.append({
                "name": path.name,
                "path": rel,
                "size": size,
                "size_human": f"{size / 1024:.1f} KB" if size < 1024 * 1024 else f"{size / (1024 * 1024):.2f} MB",
                "kind": kind,
                "preview_url": f"/api/pixel-studio/asset?path={rel}",
            })
            if len(assets) >= 100:
                break
    assets.sort(key=lambda item: item["path"])
    active = sum(1 for item in agents if item["status"] in {"in_progress", "running"})
    failed = sum(1 for item in agents if item["status"] == "failed")
    completed = sum(1 for item in agents if item["status"] in {"responded", "successful", "passed"})
    return {
        "task": {
            "id": parent.get("id") if parent else 42,
            "status": parent.get("status", "not_found") if parent else "not_found",
            "description": parent.get("description", "") if parent else "",
            "episode_task_id": episode.get("id") if episode else None,
            "episode_status": episode.get("status", "not_found") if episode else "not_found",
            "selected_task_id": (selected_task or {}).get("id"),
            "selected_task_status": (selected_task or {}).get("status", "not_found"),
            "pixel_pipeline": (selected_task or {}).get("pixel_art_pipeline"),
        },
        "agents": agents,
        "worker_count": len(agents),
        "active_workers": active,
        "failed_workers": failed,
        "completed_workers": completed,
        "asset_count": len(assets),
        "assets": assets,
        "scan_roots": scan_roots,
    }


@app.get("/api/pixel-studio/asset")
def api_pixel_studio_asset(path: str, _: str = Depends(require_auth)):
    """Serve only an existing media/manifest file inside production/."""
    candidate = (ROOT / path).resolve()
    production_root = (ROOT / "production").resolve()
    if not candidate.is_relative_to(production_root) or not candidate.is_file():
        raise HTTPException(404, "Pixel production asset not found.")
    if candidate.suffix.lower() not in {".png", ".gif", ".webp", ".jpg", ".jpeg", ".mp4", ".webm", ".json", ".aseprite"}:
        raise HTTPException(415, "Unsupported pixel production asset type.")
    return FileResponse(candidate)


@app.get("/api/departments")
def api_departments(_: str = Depends(require_auth)):
    return [
        {
            "id": key,
            "name": value.get("name", key),
            "bots": [
                {"id": bot_id, "name": bot_name}
                for bot_id, bot_name in value.get("bots", {}).items()
            ],
        }
        for key, value in DEPARTMENTS.items()
    ]


@app.get("/api/agents")
def api_agents(_: str = Depends(require_auth)):
    tasks = tasks_snapshot()
    active_scope = read_json(ROOT / "data" / "active_task_scope.json", {})
    activity = agent_activity_snapshot(tasks, active_scope)
    catalog = {}
    for department_id, department in DEPARTMENTS.items():
        for agent_id, agent_name in department.get("bots", {}).items():
            catalog[agent_id] = {
                "agent_id": agent_id,
                "name": agent_name,
                "department": department.get("name", department_id),
                "status": "idle",
            }
    for state in activity["agents"]:
        agent_id = state["agent_id"]
        entry = catalog.setdefault(agent_id, {
            "agent_id": agent_id,
            "name": agent_id.replace("_", " ").title(),
            "department": state.get("department", "Task-assigned specialists"),
        })
        entry.update({
            "status": state.get("status", "pending"),
            "task_id": state.get("task_id"),
            "updated_at": state.get("updated_at"),
            "log_path": state.get("log_path"),
            "error": state.get("error"),
        })
    return {"counts": activity["counts"], "agents": sorted(catalog.values(), key=lambda item: (item["department"], item["name"]))}


@app.get("/api/logs")
def api_logs(_: str = Depends(require_auth)):
    try:
        lines = LOG_FILE.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        lines = []
    return {"lines": lines[-100:]}


@app.get("/api/approvals")
def api_approvals(_: str = Depends(require_auth)):
    tasks = tasks_snapshot()
    decisions = read_json(APPROVAL_FILE, [])
    return {
        "pending": [
            task for task in tasks
            if task.get("status") == "review_required"
        ],
        "decisions": decisions[-50:],
        "notice": (
            "Approving queues the task for AION's worker. It does not bypass "
            "Publisher-specific rights, QC, reviewer, OAuth or exact-file checks."
        ),
    }


@app.post("/api/approvals/{task_id}")
def decide_approval(
    task_id: int,
    payload: ApprovalDecision,
    username: str = Depends(require_auth),
):
    with LOCK:
        tasks = tasks_snapshot()
        task = next((item for item in tasks if item.get("id") == task_id), None)
        if not task:
            raise HTTPException(404, "Task not found.")
        if task.get("status") != "review_required":
            raise HTTPException(409, "Only review_required tasks can be decided.")
        decisions = read_json(APPROVAL_FILE, [])
        record = {
            "task_id": task_id,
            "decision": payload.decision,
            "note": payload.note.strip(),
            "reviewed_by": username,
            "reviewed_at": now(),
            "execution_status": (
                "queued_for_worker" if payload.decision == "approved" else "rejected"
            ),
        }
        decisions.append(record)
        write_json(APPROVAL_FILE, decisions)
        # An approval releases the task back to the pending queue. The worker
        # still has to execute it, and external actions retain their own gates.
        task["status"] = "pending" if payload.decision == "approved" else "rejected"
        task["human_review"] = record
        task["updated"] = now()
        write_json(TASK_FILE, tasks)
    return {
        "decision": record,
        "notice": (
            "Approved and returned to AION's pending queue. Start the worker to process it; "
            "YouTube uploads still require the Publisher's rights, QC, four hash-bound reviews "
            "and valid OAuth credentials."
            if payload.decision == "approved"
            else "Rejected. The task will not be dispatched."
        ),
    }


@app.post("/api/chat")
def api_chat(payload: ChatRequest, _: str = Depends(require_auth)):
    brain.load_local_env()
    os.environ["AION_ALLOW_PAID"] = "true" if paid_ai_enabled() else "false"
    provider = payload.provider
    history = memory_load(12)
    memory_save("user", payload.message, provider)
    try:
        recalled = memory_context(payload.message, limit=6)
        prompt = (recalled + "\n\n" if recalled else "") + "CURRENT USER MESSAGE:\n" + payload.message
        result = brain.ask_with_metadata(prompt, provider=provider, history=history)
        response = result["text"]
        if not response:
            raise RuntimeError("The AI provider returned an empty response.")
        memory_save("assistant", response, result["provider"])
        return {
            "provider": result["provider"],
            "model": result["model"],
            "request_id": result.get("request_id"),
            "latency_ms": result.get("latency_ms"),
            "response": response,
        }
    except Exception as error:
        raise HTTPException(502, f"AION could not complete the AI request: {error}")


@app.get("/api/memory")
def api_memory(query: str = "", _: str = Depends(require_auth)):
    return {"items": memory_recall(query, limit=20)}


@app.post("/api/memory", status_code=201)
def create_memory(payload: MemoryCreate, _: str = Depends(require_auth)):
    try:
        item = memory_remember(payload.content, source="workplace_user_approved", category=payload.category)
    except ValueError as error:
        raise HTTPException(400, str(error))
    return {"saved": True, "memory": item}



@app.post("/api/communications/messages", status_code=201)
def api_communication_send(payload: CommunicationMessageCreate, _: str = Depends(require_auth)):
    """Queue an authenticated operator message for an agent, Gemini or broadcast inbox."""
    from modules.communication.store import send_message
    try:
        return send_message(
            sender="workplace_operator", recipient=payload.recipient, body=payload.body,
            task_id=payload.task_id, message_type=payload.message_type,
            subject=payload.subject, metadata=payload.metadata,
            correlation_id=payload.correlation_id, reply_to=payload.reply_to,
            idempotency_key=payload.idempotency_key,
        )
    except ValueError as error:
        raise HTTPException(400, str(error))


@app.get("/api/communications/inbox/{agent_id}")
def api_communication_inbox(agent_id: str, status_filter: Optional[str] = None,
                            limit: int = 100, _: str = Depends(require_auth)):
    """Read one inbox; queued messages become delivered when returned."""
    import re
    from modules.communication.store import list_messages, mark_delivered
    if not re.fullmatch(r"[A-Za-z0-9_.:@*-]{1,128}", agent_id):
        raise HTTPException(400, "Invalid agent inbox identifier.")
    if status_filter not in {None, "queued", "processing", "delivered", "acknowledged", "failed"}:
        raise HTTPException(400, "Invalid communication status filter.")
    limit = max(1, min(int(limit), 250))
    messages = list_messages(recipient=agent_id, status=status_filter, limit=limit)
    if agent_id != "broadcast":
        messages += list_messages(recipient="broadcast", status=status_filter, limit=limit)
    unique = {item["message_id"]: item for item in messages}
    result = sorted(unique.values(), key=lambda item: item["created_at"], reverse=True)[:limit]
    for item in result:
        if item["status"] == "queued":
            mark_delivered(item["message_id"])
            item["status"] = "delivered"
            item["delivered_at"] = now()
    return {"agent_id": agent_id, "count": len(result), "messages": result}


@app.get("/api/communications/messages")
def api_communication_messages(task_id: Optional[str] = None,
                               correlation_id: Optional[str] = None,
                               limit: int = 100, _: str = Depends(require_auth)):
    from modules.communication.store import list_messages
    messages = list_messages(task_id=task_id, limit=max(1, min(int(limit), 250)))
    if correlation_id:
        messages = [item for item in messages if item["correlation_id"] == correlation_id]
    return {"count": len(messages), "messages": messages}


@app.post("/api/communications/messages/{message_id}/retry")
def api_communication_retry(message_id: str, _: str = Depends(require_auth)):
    """Requeue one failed Gemini inbox request for an explicit operator retry."""
    from modules.communication.store import retry_failed_message, get_message
    message = get_message(message_id)
    if not message:
        raise HTTPException(404, "Communication message not found.")
    if not retry_failed_message(message_id):
        raise HTTPException(409, "Only failed messages addressed to Gemini can be retried.")
    return {"requeued": True, "message_id": message_id, "recipient": "gemini"}


@app.post("/api/communications/gemini/process")
def api_communication_gemini_process(limit: int = 10, _: str = Depends(require_auth)):
    """Consume queued Gemini inbox requests through the actual free-tier Gemini provider."""
    from modules.communication.store import list_messages
    from modules.communication.gemini import process_gemini_request
    pending = list_messages(recipient="gemini", status="queued", limit=max(1, min(int(limit), 50)))
    results = []
    for item in pending:
        try:
            results.append(process_gemini_request(item["message_id"]))
        except Exception as error:
            results.append({
                "status": "error", "request_message_id": item["message_id"],
                "error": type(error).__name__ + ": " + str(error)[:700],
            })
    return {"processed": len(results), "results": results}


@app.post("/api/communications/messages/{message_id}/ack")
def api_communication_ack(message_id: str, payload: CommunicationAcknowledge,
                          _: str = Depends(require_auth)):
    from modules.communication.store import acknowledge_message, get_message
    message = get_message(message_id)
    if not message:
        raise HTTPException(404, "Communication message not found.")
    if not acknowledge_message(message_id, payload.agent_id):
        raise HTTPException(409, "Message is not awaiting acknowledgement for that recipient.")
    return {"acknowledged": True, "message_id": message_id, "agent_id": payload.agent_id}


@app.get("/api/capabilities")
def api_capabilities(_: str = Depends(require_auth)):
    """Expose declared integrations without implying planned connectors are operational."""
    from modules.integrations.capabilities import discover_capabilities
    return discover_capabilities()


@app.get("/api/health")
def api_health(_: str = Depends(require_auth)):
    return {"ok": True, "time": now()}
