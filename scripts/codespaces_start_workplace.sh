#!/usr/bin/env bash
# Start AION Workplace inside a GitHub Codespace.
# GitHub Codespaces provides SSH natively; this script does not expose port 22.
set -Eeuo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RUNTIME_DIR="${AION_RUNTIME_DIR:-$HOME/aion-runtime}"
LOG_DIR="$RUNTIME_DIR/logs"
PID_FILE="$RUNTIME_DIR/workplace-codespace.pid"
LOG_FILE="$LOG_DIR/workplace-codespace.log"

mkdir -p "$LOG_DIR" "$RUNTIME_DIR"

# Fail visibly instead of reporting a successful lifecycle hook with no server.
if [[ -z "${AION_WEB_USERNAME:-}" || -z "${AION_WEB_PASSWORD:-}" ]]; then
  echo "ERROR: AION Workplace credentials are missing."
  echo "Add AION_WEB_USERNAME and AION_WEB_PASSWORD as Codespaces secrets,"
  echo "grant this repository access, then stop and restart this Codespace."
  exit 1
fi

cd "$ROOT"
if ! python -c 'import fastapi, uvicorn' >/dev/null 2>&1; then
  echo "ERROR: Workplace Python dependencies are missing. Rebuild the Codespace container."
  exit 1
fi

if [[ -f "$PID_FILE" ]]; then
  old_pid="$(cat "$PID_FILE" 2>/dev/null || true)"
  if [[ "$old_pid" =~ ^[0-9]+$ ]] && kill -0 "$old_pid" 2>/dev/null; then
    if python - "$old_pid" <<'PY' >/dev/null 2>&1
import socket, sys
s = socket.create_connection(("127.0.0.1", 8765), timeout=2)
s.close()
PY
    then
      echo "AION Workplace is already listening on port 8765 (PID $old_pid)."
      exit 0
    fi
    echo "Removing stale Workplace PID file for process $old_pid."
  fi
  rm -f "$PID_FILE"
fi

if python - <<'PY' >/dev/null 2>&1
import socket
s = socket.socket()
try:
    s.bind(("0.0.0.0", 8765))
finally:
    s.close()
PY
then
  :
else
  echo "ERROR: Port 8765 is already occupied, but the saved Workplace process is not healthy."
  echo "Inspect the existing process before stopping anything."
  exit 1
fi

nohup env \
  AION_RUNTIME_DIR="$RUNTIME_DIR" \
  AION_WORKPLACE_HOST=0.0.0.0 \
  AION_WORKPLACE_PORT=8765 \
  AION_ALLOW_PAID=false \
  python -m uvicorn web.workplace:app --host 0.0.0.0 --port 8765 --workers 1 \
  >>"$LOG_FILE" 2>&1 </dev/null &
pid=$!
printf '%s\\n' "$pid" > "$PID_FILE"

ready=0
for attempt in {1..15}; do
  if ! kill -0 "$pid" 2>/dev/null; then
    break
  fi
  if python - <<'PY' >/dev/null 2>&1
import socket
s = socket.create_connection(("127.0.0.1", 8765), timeout=1)
s.close()
PY
  then
    ready=1
    break
  fi
  sleep 1
done

if [[ "$ready" != "1" ]]; then
  echo "ERROR: AION Workplace did not become ready. Recent log:"
  tail -n 60 "$LOG_FILE" || true
  rm -f "$PID_FILE"
  exit 1
fi

echo "AION Workplace is listening on port 8765 (private Codespaces forwarding)."
echo "Use the Ports tab to open AION Workplace. SSH is provided by Codespaces."
