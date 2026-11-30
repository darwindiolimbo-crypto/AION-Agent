"""Authenticated AION web workplace API.

Run behind an HTTPS reverse proxy or Cloudflare Tunnel. Never expose the
development server directly to the public internet.
"""
import hmac
import json
import os
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.responses import HTMLResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel, Field

from modules.brain import router as brain
from modules.brain.memory import load as memory_load, save as memory_save
from modules.departments.manager import DEPARTMENTS

ROOT = Path(__file__).resolve().parents[1]
TASK_FILE = ROOT / "data" / "tasks.json"
LOG_FILE = ROOT / "logs" / "agent.log"
APPROVAL_FILE = ROOT / "data" / "web_approval_decisions.json"
INDEX_FILE = Path(__file__).with_name("index.html")
LOCK = threading.RLock()

app = FastAPI(
    title="AION Workplace API",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)
security = HTTPBasic()


def require_auth(credentials: HTTPBasicCredentials = Depends(security)):
    expected_user = os.getenv("AION_WEB_USERNAME", "")
    expected_password = os.getenv("AION_WEB_PASSWORD", "")
    if not expected_user or not expected_password:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AION web authentication is not configured.",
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


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class TaskCreate(BaseModel):
    description: str = Field(min_length=3, max_length=4000)
    department: Optional[str] = Field(default=None, max_length=80)


class TaskStatus(BaseModel):
    status: str = Field(pattern="^(pending|in_progress|review_required|completed|rejected)$")


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=12000)
    provider: str = Field(default="auto", pattern="^(auto|groq|openrouter|gemini|openai)$")


class ApprovalDecision(BaseModel):
    decision: str = Field(pattern="^(approved|rejected)$")
    note: str = Field(default="", max_length=2000)


@app.get("/", response_class=HTMLResponse)
def workplace_home(_: str = Depends(require_auth)):
    try:
        html = INDEX_FILE.read_text(encoding="utf-8")
    except OSError:
        raise HTTPException(500, "Workplace frontend is missing.")
    return HTMLResponse(
        html,
        headers={
            "Cache-Control": "no-store",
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
    tasks = tasks_snapshot()
    counts = {}
    for task in tasks:
        key = str(task.get("status", "unknown"))
        counts[key] = counts.get(key, 0) + 1
    providers = {
        name: {"configured": brain.configured(name)}
        for name in brain.PROVIDERS if name != "auto"
    }
    return {
        "agent": "AION",
        "workplace": "online",
        "time": now(),
        "task_counts": counts,
        "task_total": len(tasks),
        "providers": providers,
        "free_only_mode": os.getenv("AION_ALLOW_PAID", "false").lower()
            not in ("1", "true", "yes", "on"),
    }


@app.get("/api/tasks")
def api_tasks(_: str = Depends(require_auth)):
    return tasks_snapshot()


@app.post("/api/tasks", status_code=201)
def create_task(payload: TaskCreate, _: str = Depends(require_auth)):
    if payload.department and payload.department not in DEPARTMENTS:
        raise HTTPException(400, "Unknown department.")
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
    decided_ids = {item.get("task_id") for item in decisions}
    return {
        "pending": [
            task for task in tasks
            if task.get("status") == "review_required"
            and task.get("id") not in decided_ids
        ],
        "decisions": decisions[-50:],
        "notice": "A decision records human review only; it does not publish or execute work.",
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
        if any(item.get("task_id") == task_id for item in decisions):
            raise HTTPException(409, "A decision is already recorded.")
        record = {
            "task_id": task_id,
            "decision": payload.decision,
            "note": payload.note.strip(),
            "reviewed_by": username,
            "reviewed_at": now(),
        }
        decisions.append(record)
        write_json(APPROVAL_FILE, decisions)
        task["status"] = payload.decision
        task["human_review"] = record
        write_json(TASK_FILE, tasks)
    return {
        "decision": record,
        "notice": "Recorded only. This endpoint does not trigger external actions.",
    }


@app.post("/api/chat")
def api_chat(payload: ChatRequest, _: str = Depends(require_auth)):
    provider = payload.provider
    history = memory_load(12)
    memory_save("user", payload.message, provider)
    try:
        response = brain.ask(payload.message, provider=provider, history=history)
        if not response:
            raise RuntimeError("The AI provider returned an empty response.")
        memory_save("assistant", response, provider)
        return {"provider": provider, "response": response}
    except Exception as error:
        raise HTTPException(502, f"AION could not complete the AI request: {error}")


@app.get("/api/health")
def api_health(_: str = Depends(require_auth)):
    return {"ok": True, "time": now()}
