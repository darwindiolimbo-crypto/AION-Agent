#!/usr/bin/env bash
# Start AION Workplace inside a GitHub Codespace.
# Refresh main only when the checkout is clean; never overwrite local runtime or user work.
set -Eeuo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RUNTIME_DIR="${AION_RUNTIME_DIR:-$HOME/aion-runtime}"
PORT="${AION_WORKPLACE_PORT:-8765}"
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

# Install OpenCode on every Codespace start as well as on first container creation.
# This also repairs long-lived Codespaces after main has been fast-forwarded above.
# Installation failure must not prevent the Workplace web app from starting.
if [[ -f "$ROOT/.devcontainer/install-opencode.sh" ]]; then
  if bash "$ROOT/.devcontainer/install-opencode.sh" >>"$LOG_FILE" 2>&1; then
    echo "OpenCode CLI is available for this Codespace session." | tee -a "$LOG_FILE"
  else
    echo "WARNING: OpenCode CLI installation failed; Workplace startup will continue." | tee -a "$LOG_FILE"
  fi
else
  echo "WARNING: OpenCode installer is absent from this checkout; Workplace startup will continue." | tee -a "$LOG_FILE"
fi

# The Codespaces-only auth bypass relies on GitHub's private forwarded-port access control.
# Keep port 8765 private in .devcontainer/devcontainer.json; never make it public.
if ! python -c 'import fastapi, uvicorn' >/dev/null 2>&1; then
  echo "ERROR: Workplace Python dependencies are missing. Rebuild the Codespace container."
  exit 1
fi

# Replace stale Workplace instances from this exact checkout, regardless of which
# historical launcher created them. Older launchers used workplace.pid and three
# Uvicorn workers; this Codespaces launcher uses workplace-codespace.pid and one.
# Match both the application command and checkout working directory before stopping.
while read -r candidate_pid candidate_args; do
  [[ "$candidate_pid" =~ ^[0-9]+$ ]] || continue
  [[ "$candidate_args" == *"uvicorn web.workplace:app"* ]] || continue
  [[ "$candidate_args" == *"--port $PORT"* ]] || continue
  candidate_root="$(readlink -f "/proc/$candidate_pid/cwd" 2>/dev/null || true)"
  [[ "$candidate_root" == "$ROOT" ]] || continue

  echo "Stopping stale AION Workplace process $candidate_pid from this checkout." | tee -a "$LOG_FILE"
  kill "$candidate_pid" 2>/dev/null || true
  for attempt in {1..20}; do
    kill -0 "$candidate_pid" 2>/dev/null || break
    sleep 0.25
  done
  if kill -0 "$candidate_pid" 2>/dev/null; then
    echo "ERROR: Workplace process $candidate_pid did not stop; refusing to force-kill it." | tee -a "$LOG_FILE"
    exit 1
  fi
done < <(ps -eo pid=,args=)

# Never overwrite a live PID file that belongs to a different process.
if [[ -f "$PID_FILE" ]]; then
  old_pid="$(cat "$PID_FILE" 2>/dev/null || true)"
  if [[ "$old_pid" =~ ^[0-9]+$ ]] && kill -0 "$old_pid" 2>/dev/null; then
    echo "ERROR: Codespaces PID file points to unrelated live process $old_pid; preserving it." | tee -a "$LOG_FILE"
    exit 1
  fi
  rm -f "$PID_FILE"
fi

APP_COMMIT="$(git rev-parse --short HEAD 2>/dev/null || echo unknown)"
echo "Starting AION Workplace from checkout $ROOT at commit $APP_COMMIT." | tee -a "$LOG_FILE"

if AION_WORKPLACE_PORT="$PORT" python - <<'PY' >/dev/null 2>&1
import os
import socket
s = socket.socket()
try:
    s.bind(("0.0.0.0", int(os.environ["AION_WORKPLACE_PORT"])))
finally:
    s.close()
PY
then
  :
else
  echo "ERROR: Port $PORT is occupied by an unmanaged process; refusing to stop it."
  exit 1
fi

nohup env \
  AION_RUNTIME_DIR="$RUNTIME_DIR" \
  AION_WORKPLACE_HOST=0.0.0.0 \
  AION_WORKPLACE_PORT="$PORT" \
  AION_ALLOW_PAID=false \
  AION_CODESPACES_PRIVATE_PORT_AUTH=true \
  python -m uvicorn web.workplace:app --host 0.0.0.0 --port "$PORT" --workers 1 \
  >>"$LOG_FILE" 2>&1 </dev/null &
pid=$!
printf '%s\n' "$pid" > "$PID_FILE"

ready=0
for attempt in {1..20}; do
  if ! kill -0 "$pid" 2>/dev/null; then
    break
  fi
  if python - "$PORT" <<'PY' >/dev/null 2>&1
import socket
import sys
s = socket.create_connection(("127.0.0.1", int(sys.argv[1])), timeout=1)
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

echo "AION Workplace is listening on port $PORT (private Codespaces forwarding)."
echo "Use the Ports tab to open AION Workplace. SSH is provided by Codespaces."
