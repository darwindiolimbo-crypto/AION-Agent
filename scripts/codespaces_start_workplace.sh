#!/usr/bin/env bash
# Start AION Workplace inside a GitHub Codespace.
# Refresh main only when the checkout is clean; never overwrite local runtime or user work.
set -Eeuo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RUNTIME_DIR="${AION_RUNTIME_DIR:-$HOME/aion-runtime}"
LOG_DIR="$RUNTIME_DIR/logs"
PID_FILE="$RUNTIME_DIR/workplace-codespace.pid"
LOG_FILE="$LOG_DIR/workplace-codespace.log"

mkdir -p "$LOG_DIR" "$RUNTIME_DIR"
cd "$ROOT"

# A long-lived Codespace does not automatically receive commits pushed to GitHub.
# Fast-forward only a clean main checkout. Dirty/untracked work is preserved untouched.
if [[ "$(git branch --show-current 2>/dev/null || true)" == "main" ]]; then
  if [[ -z "$(git status --porcelain --untracked-files=normal 2>/dev/null || true)" ]]; then
    if git fetch origin main >>"$LOG_FILE" 2>&1; then
      if ! git merge --ff-only origin/main >>"$LOG_FILE" 2>&1; then
        echo "WARNING: Could not fast-forward main; preserving current checkout." | tee -a "$LOG_FILE"
      fi
    else
      echo "WARNING: Could not fetch origin/main; preserving current checkout." | tee -a "$LOG_FILE"
    fi
  else
    echo "WARNING: Checkout has local changes; skipping update to preserve user work." | tee -a "$LOG_FILE"
  fi
else
  echo "WARNING: Checkout is not on main; skipping automatic update." | tee -a "$LOG_FILE"
fi

# The Codespaces-only auth bypass relies on GitHub's private forwarded-port access control.
# Keep port 8765 private in .devcontainer/devcontainer.json; never make it public.
if ! python -c 'import fastapi, uvicorn' >/dev/null 2>&1; then
  echo "ERROR: Workplace Python dependencies are missing. Rebuild the Codespace container."
  exit 1
fi

# Restart only the process recorded by this script, and only if it is our Uvicorn app.
# Never kill an unrelated process that happens to own port 8765.
if [[ -f "$PID_FILE" ]]; then
  old_pid="$(cat "$PID_FILE" 2>/dev/null || true)"
  if [[ "$old_pid" =~ ^[0-9]+$ ]] && kill -0 "$old_pid" 2>/dev/null; then
    old_command="$(ps -p "$old_pid" -o args= 2>/dev/null || true)"
    if [[ "$old_command" == *"uvicorn web.workplace:app"* ]]; then
      kill "$old_pid" 2>/dev/null || true
      for attempt in {1..10}; do
        kill -0 "$old_pid" 2>/dev/null || break
        sleep 1
      done
      if kill -0 "$old_pid" 2>/dev/null; then
        echo "ERROR: Managed Workplace process $old_pid did not stop; refusing to force-kill it."
        exit 1
      fi
    else
      echo "WARNING: PID file points to a different process; leaving it untouched."
      exit 1
    fi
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
  echo "ERROR: Port 8765 is occupied by an unmanaged process; refusing to stop it."
  exit 1
fi

nohup env \
  AION_RUNTIME_DIR="$RUNTIME_DIR" \
  AION_WORKPLACE_HOST=0.0.0.0 \
  AION_WORKPLACE_PORT=8765 \
  AION_ALLOW_PAID=false \
  AION_CODESPACES_PRIVATE_PORT_AUTH=true \
  python -m uvicorn web.workplace:app --host 0.0.0.0 --port 8765 --workers 1 \
  >>"$LOG_FILE" 2>&1 </dev/null &
pid=$!
printf '%s\n' "$pid" > "$PID_FILE"

ready=0
for attempt in {1..20}; do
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
  echo "ERROR: Workplace did not become ready. Recent log:"
  tail -n 60 "$LOG_FILE" || true
  rm -f "$PID_FILE"
  exit 1
fi

echo "AION Workplace is listening on port 8765 (private Codespaces forwarding)."
echo "Use the Ports tab to open AION Workplace. SSH is provided by Codespaces."
