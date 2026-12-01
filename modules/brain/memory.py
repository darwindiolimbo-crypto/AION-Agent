"""AION memory: conversation history, approved long-term facts and task episodes.

Memory files are local runtime state. Secrets and raw credentials must never be stored.
Long-term facts require explicit approval; task episodes retain provenance and timestamps.
"""
import json
import os
import re
import threading
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MEMORY_DIR = ROOT / "assets" / "memory"
HISTORY_FILE = MEMORY_DIR / "conversation.jsonl"
FACTS_FILE = MEMORY_DIR / "facts.jsonl"
EPISODES_FILE = MEMORY_DIR / "episodes.jsonl"
_LOCK = threading.RLock()
_SECRET_PATTERNS = (
    re.compile(r"(?i)(api[_ -]?key|token|password|secret)\s*[:=]\s*[^\s,;]+"),
    re.compile(r"(?i)\bsk-[A-Za-z0-9_-]{12,}\b"),
    re.compile(r"(?i)\bAIza[A-Za-z0-9_-]{20,}\b"),
)


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _safe_text(value, limit=8000):
    text = str(value or "").strip()
    for pattern in _SECRET_PATTERNS:
        if pattern.search(text):
            raise ValueError("Memory rejected content that resembles a credential or secret.")
    if not text:
        raise ValueError("Memory content cannot be empty.")
    return text[:limit]


def _append(path, entry):
    MEMORY_DIR.mkdir(parents=True, exist_ok=True)
    with _LOCK:
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")


def _read(path, limit=500):
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    values = []
    for line in lines[-max(1, int(limit)):]:
        try:
            item = json.loads(line)
            if isinstance(item, dict):
                values.append(item)
        except json.JSONDecodeError:
            continue
    return values


def save(role, content, provider="unknown"):
    entry = {
        "time": _now(),
        "role": role,
        "content": _safe_text(content, 12000),
        "provider": str(provider or "unknown")[:40],
    }
    _append(HISTORY_FILE, entry)


def load(limit=12):
    return [
        {"role": item["role"], "content": item["content"]}
        for item in _read(HISTORY_FILE, max(100, limit * 20))[-max(1, int(limit)):]
        if item.get("role") in ("user", "assistant") and isinstance(item.get("content"), str)
    ]


def remember(content, source="user_explicit", category="general", confidence=1.0):
    """Store an explicitly approved durable fact; never infer approval from chat."""
    text = _safe_text(content, 2000)
    confidence = max(0.0, min(float(confidence), 1.0))
    facts = _read(FACTS_FILE, 2000)
    normalized = text.casefold()
    saved = None
    for item in facts:
        if item.get("content", "").casefold() == normalized:
            item.update({"updated_at": _now(), "source": str(source)[:120],
                         "category": str(category)[:80], "confidence": confidence,
                         "approved": True})
            saved = item
            break
    else:
        saved = {
            "id": f"fact-{int(datetime.now(timezone.utc).timestamp() * 1000)}",
            "content": text,
            "created_at": _now(),
            "updated_at": _now(),
            "source": str(source)[:120],
            "category": str(category)[:80],
            "confidence": confidence,
            "approved": True,
        }
        facts.append(saved)
    MEMORY_DIR.mkdir(parents=True, exist_ok=True)
    temp = FACTS_FILE.with_suffix(".tmp")
    with _LOCK:
        temp.write_text("".join(json.dumps(item, ensure_ascii=False) + "\n" for item in facts),
                        encoding="utf-8")
        temp.replace(FACTS_FILE)
    return saved


def recall(query="", limit=8):
    """Keyword-ranked recall from approved facts and recent task episodes."""
    terms = {word for word in re.findall(r"[a-z0-9_'-]{3,}", str(query).lower())}
    candidates = []
    for item in _read(FACTS_FILE, 2000):
        if item.get("approved") is not True:
            continue
        content = str(item.get("content", ""))
        words = set(re.findall(r"[a-z0-9_'-]{3,}", content.lower()))
        score = len(terms & words) if terms else 1
        if score:
            candidates.append((score + float(item.get("confidence", 0)), item))
    for item in _read(EPISODES_FILE, 300):
        if item.get("verified") is not True:
            continue
        content = str(item.get("summary", ""))
        words = set(re.findall(r"[a-z0-9_'-]{3,}", content.lower()))
        score = len(terms & words) if terms else 0
        if score:
            candidates.append((score, item))
    candidates.sort(key=lambda pair: (pair[0], pair[1].get("updated_at", pair[1].get("time", ""))),
                    reverse=True)
    return [item for _, item in candidates[:max(1, min(int(limit), 20))]]


def record_event(task_id, agent, provider, model, status, summary, source="cloud_worker", verified=False):
    entry = {
        "id": f"episode-{int(datetime.now(timezone.utc).timestamp() * 1000)}",
        "time": _now(),
        "task_id": str(task_id),
        "agent": str(agent)[:100],
        "provider": str(provider)[:40],
        "model": str(model)[:100],
        "status": str(status)[:40],
        "verified": bool(verified),
        "summary": _safe_text(summary, 2000),
        "source": str(source)[:120],
    }
    _append(EPISODES_FILE, entry)
    return entry


def context_for(query, limit=6):
    items = recall(query, limit)
    if not items:
        return ""
    lines = []
    for item in items:
        stamp = item.get("updated_at") or item.get("time") or item.get("created_at") or "undated"
        origin = item.get("source") or item.get("agent") or "memory"
        text = item.get("content") or item.get("summary") or ""
        lines.append(f"- [{origin}; {stamp}] {text}")
    return "RETRIEVED AION MEMORY (context only; verify before treating as current):\n" + "\n".join(lines)


def clear():
    MEMORY_DIR.mkdir(parents=True, exist_ok=True)
    with _LOCK:
        HISTORY_FILE.write_text("", encoding="utf-8")
