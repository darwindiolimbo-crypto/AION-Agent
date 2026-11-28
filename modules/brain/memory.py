import json
import os
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)
)))

MEMORY_DIR = os.path.join(ROOT, "assets", "memory")
HISTORY_FILE = os.path.join(MEMORY_DIR, "conversation.jsonl")

os.makedirs(MEMORY_DIR, exist_ok=True)

def save(role, content, provider):
    entry = {
        "time": datetime.now().astimezone().isoformat(),
        "role": role,
        "content": content,
        "provider": provider
    }
    with open(HISTORY_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")

def load(limit=12):
    if not os.path.exists(HISTORY_FILE):
        return []

    entries = []
    with open(HISTORY_FILE, encoding="utf-8") as f:
        for line in f:
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError:
                continue

    return [
        {"role": x["role"], "content": x["content"]}
        for x in entries[-limit:]
        if x.get("role") in ("user", "assistant")
    ]

def clear():
    open(HISTORY_FILE, "w", encoding="utf-8").close()
