#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RUNTIME_DIR="${AION_RUNTIME_DIR:-/home/runner/aion-runtime}"
VENV="${RUNTIME_DIR}/web-venv"
LOG_DIR="${RUNTIME_DIR}/logs"
LOG_FILE="${LOG_DIR}/workplace.log"
PID_FILE="${RUNTIME_DIR}/workplace.pid"
HOST="${AION_WORKPLACE_HOST:-127.0.0.1}"
PORT="${AION_WORKPLACE_PORT:-8765}"

mkdir -p "$RUNTIME_DIR" "$LOG_DIR"

# Keep Python dependencies outside the GitHub Actions workspace so git clean
# cannot remove the virtual environment during checkout cleanup.
if [ ! -x "$VENV/bin/python" ]; then
    /usr/bin/python3 -m venv "$VENV"
fi
"$VENV/bin/python" -m pip install --disable-pip-version-check -r "$ROOT/requirements-web.txt"

# Avoid duplicate Workplace instances.
if [ -f "$PID_FILE" ]; then
    OLD_PID="$(cat "$PID_FILE" 2>/dev/null || true)"
    if [ -n "$OLD_PID" ] && kill -0 "$OLD_PID" 2>/dev/null; then
        echo "Workplace already running (PID $OLD_PID)."
        exit 0
    fi
    rm -f "$PID_FILE"
fi

cd "$ROOT"
nohup "$VENV/bin/python" -m uvicorn web.workplace:app --host "$HOST" --port "$PORT" \
    >> "$LOG_FILE" 2>&1 < /dev/null &
PID=$!
printf '%s\n' "$PID" > "$PID_FILE"
sleep 2
if kill -0 "$PID" 2>/dev/null; then
    echo "Workplace launch initiated (PID $PID). Log: $LOG_FILE"
else
    rm -f "$PID_FILE"
    echo "Workplace failed to start. Recent log:"
    tail -n 40 "$LOG_FILE" || true
    exit 1
fi
