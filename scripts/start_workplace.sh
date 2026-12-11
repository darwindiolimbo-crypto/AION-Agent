#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RUNTIME_DIR="${AION_RUNTIME_DIR:-/home/runner/aion-runtime}"
VENV="${RUNTIME_DIR}/web-venv"
LOG_DIR="${RUNTIME_DIR}/logs"
LOG_FILE="${LOG_DIR}/workplace.log"
PID_FILE="${RUNTIME_DIR}/workplace.pid"
HOST="${AION_WORKPLACE_HOST:-0.0.0.0}"
PORT="${AION_WORKPLACE_PORT:-8765}"
AUTH_ENV="${RUNTIME_DIR}/workplace-auth.env"
RESTART="${1:-}"

# Reuse the user-configured Workplace login without printing credentials.
if [ -f "$AUTH_ENV" ]; then
    set -a
    # shellcheck disable=SC1090
    . "$AUTH_ENV"
    set +a
fi

# Fail closed instead of serving Workplace without usable authentication.
if [ -z "${AION_WEB_USERNAME:-}" ] || [ -z "${AION_WEB_PASSWORD:-}" ]; then
    echo "Workplace authentication is not configured. Create $AUTH_ENV with AION_WEB_USERNAME and AION_WEB_PASSWORD." >&2
    exit 1
fi

mkdir -p "$RUNTIME_DIR" "$LOG_DIR"

# Keep the provider file path consistent between startup and every API/worker call.
export AION_RUNTIME_DIR="$RUNTIME_DIR"
export AION_PROVIDER_ENV_FILE="${AION_PROVIDER_ENV_FILE:-${RUNTIME_DIR}/provider.env}"
export AION_WORKPLACE_STATE_DB="${AION_WORKPLACE_STATE_DB:-${RUNTIME_DIR}/workplace-worker-state.sqlite3}"

# Keep Python dependencies outside the GitHub Actions workspace so git clean
# cannot remove the virtual environment during checkout cleanup.
if [ ! -x "$VENV/bin/python" ]; then
    /usr/bin/python3 -m venv "$VENV"
fi
"$VENV/bin/python" -m pip install --disable-pip-version-check -r "$ROOT/requirements-web.txt"

# --restart also finds a manually launched Workplace instance without a PID file.
if [ "$RESTART" = "--restart" ]; then
    ACTIVE_PIDS="$(ps -eo pid=,args= | awk -v port="--port $PORT" '$0 ~ /uvicorn web.workplace:app/ && index($0, port) && $0 !~ /awk/ {print $1}')"
    for ACTIVE_PID in $ACTIVE_PIDS; do
        kill "$ACTIVE_PID" 2>/dev/null || true
        for _ in $(seq 1 20); do
            kill -0 "$ACTIVE_PID" 2>/dev/null || break
            sleep 0.25
        done
        kill -0 "$ACTIVE_PID" 2>/dev/null && kill -9 "$ACTIVE_PID" 2>/dev/null || true
    done
fi

# Avoid duplicate Workplace instances; --restart replaces the PID-file-managed process.
if [ -f "$PID_FILE" ]; then
    OLD_PID="$(cat "$PID_FILE" 2>/dev/null || true)"
    if [ -n "$OLD_PID" ] && kill -0 "$OLD_PID" 2>/dev/null; then
        OLD_ARGS="$(ps -p "$OLD_PID" -o args= 2>/dev/null || true)"
        if printf '%s' "$OLD_ARGS" | grep -q '[u]vicorn web.workplace:app'; then
            if [ "$RESTART" = "--restart" ]; then
                kill "$OLD_PID" 2>/dev/null || true
                for _ in $(seq 1 20); do
                    kill -0 "$OLD_PID" 2>/dev/null || break
                    sleep 0.25
                done
                kill -0 "$OLD_PID" 2>/dev/null && kill -9 "$OLD_PID" 2>/dev/null || true
            else
                echo "Workplace already running (PID $OLD_PID). Use --restart to reload source."
                exit 0
            fi
        fi
    fi
    rm -f "$PID_FILE"
fi

cd "$ROOT"
nohup "$VENV/bin/python" -m uvicorn web.workplace:app --host "$HOST" --port "$PORT" --workers 1 \
    >> "$LOG_FILE" 2>&1 < /dev/null &
PID=$!
printf '%s\n' "$PID" > "$PID_FILE"
sleep 2
if kill -0 "$PID" 2>/dev/null; then
    echo "Workplace launch initiated (PID $PID, single Uvicorn process). Log: $LOG_FILE"
else
    rm -f "$PID_FILE"
    echo "Workplace failed to start. Recent log:"
    tail -n 40 "$LOG_FILE" || true
    exit 1
fi
