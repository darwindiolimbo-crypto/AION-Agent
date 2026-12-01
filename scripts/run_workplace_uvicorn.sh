#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RUNTIME_DIR="${AION_RUNTIME_DIR:-/home/runner/aion-runtime}"
VENV="${RUNTIME_DIR}/web-venv"
AUTH_ENV="${RUNTIME_DIR}/workplace-auth.env"
HOST="${AION_WORKPLACE_HOST:-0.0.0.0}"
PORT="${AION_WORKPLACE_PORT:-8765}"

if [ ! -x "$VENV/bin/python" ]; then
    echo "Workplace Python environment not found: $VENV/bin/python" >&2
    exit 1
fi

# Load credentials from the private runtime file without printing them.
if [ -f "$AUTH_ENV" ]; then
    set -a
    # shellcheck disable=SC1090
    . "$AUTH_ENV"
    set +a
fi

if [ -z "${AION_WEB_USERNAME:-}" ] || [ -z "${AION_WEB_PASSWORD:-}" ]; then
    echo "Workplace authentication is not configured. Create $AUTH_ENV with AION_WEB_USERNAME and AION_WEB_PASSWORD." >&2
    exit 1
fi

cd "$ROOT"
# Multiple web processes share dispatcher state in SQLite.
export AION_WORKPLACE_STATE_DB="${AION_WORKPLACE_STATE_DB:-${RUNTIME_DIR}/workplace-worker-state.sqlite3}"
exec "$VENV/bin/python" -m uvicorn web.workplace:app \
    --host "$HOST" \
    --port "$PORT" \
    --workers "${AION_UVICORN_WORKERS:-3}"
