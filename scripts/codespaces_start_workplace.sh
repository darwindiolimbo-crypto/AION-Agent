#!/usr/bin/env bash
# Start AION Workplace inside a GitHub Codespace.
# Codespaces provides SSH access natively; this script only starts the authenticated web UI.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RUNTIME_DIR="${AION_RUNTIME_DIR:-$HOME/aion-runtime}"
LOG_DIR="$RUNTIME_DIR/logs"
PID_FILE="$RUNTIME_DIR/workplace-codespace.pid"
LOG_FILE="$LOG_DIR/workplace-codespace.log"

if [[ -z "${AION_WEB_USERNAME:-}" || -z "${AION_WEB_PASSWORD:-}" ]]; then
  echo "AION Workplace not started: configure Codespaces secrets AION_WEB_USERNAME and AION_WEB_PASSWORD, then restart the Codespace."
  exit 0
fi

mkdir -p "$LOG_DIR" "$RUNTIME_DIR"
if [[ -f "$PID_FILE" ]]; then
  old_pid="$(cat "$PID_FILE" 2>/dev/null || true)"
  if [[ "$old_pid" =~ ^[0-9]+$ ]] && kill -0 "$old_pid" 2>/dev/null; then
    echo "AION Workplace already running (PID $old_pid)."
    exit 0
  fi
  rm -f "$PID_FILE"
fi

cd "$ROOT"
nohup env \
  AION_RUNTIME_DIR="$RUNTIME_DIR" \
  AION_WORKPLACE_HOST=0.0.0.0 \
  AION_WORKPLACE_PORT=8765 \
  AION_ALLOW_PAID=false \
  python -m uvicorn web.workplace:app --host 0.0.0.0 --port 8765 --workers 1 \
  >>"$LOG_FILE" 2>&1 </dev/null &
pid=$!
printf '%s\n' "$pid" > "$PID_FILE"
sleep 2
if ! kill -0 "$pid" 2>/dev/null; then
  echo "AION Workplace failed to start. See $LOG_FILE"
  tail -n 40 "$LOG_FILE" || true
  exit 1
fi
echo "AION Workplace started in this Codespace on port 8765 (private forwarding)."
echo "SSH is provided by GitHub Codespaces; no public SSH daemon or port 22 is opened."
