#!/usr/bin/env bash
# Deploy the checked-out AION Workplace source to a persistent Ubuntu host.
# Run from an extracted, immutable release directory; mutable state stays in
# $HOME/aion-runtime/shared and is never deleted by deployments.
set -euo pipefail

RELEASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RELEASE_ID="${AION_RELEASE_ID:-$(basename "$RELEASE_DIR")}"
APP_HOME="${AION_APP_HOME:-$HOME/AION-Agent}"
RUNTIME_DIR="${AION_RUNTIME_DIR:-$HOME/aion-runtime}"
SHARED_DIR="$RUNTIME_DIR/shared"
VENV="$RUNTIME_DIR/web-venv"
SERVICE_DIR="$HOME/.config/systemd/user"
SERVICE_FILE="$SERVICE_DIR/aion-workplace.service"
PREVIOUS_TARGET=""

if [[ ! -f "$RELEASE_DIR/web/workplace.py" || ! -f "$RELEASE_DIR/requirements-web.txt" ]]; then
  echo "This release does not contain the AION Workplace application." >&2
  exit 2
fi
if [[ -z "${AION_WEB_USERNAME:-}" || -z "${AION_WEB_PASSWORD:-}" ]]; then
  echo "AION_WEB_USERNAME and AION_WEB_PASSWORD must be loaded from the private runtime auth file." >&2
  exit 2
fi

mkdir -p "$APP_HOME/releases" "$RUNTIME_DIR" "$SHARED_DIR" "$SERVICE_DIR"
for name in data assets logs reports production promotion; do
  # Seed persistent state only when this shared directory does not exist.
  # Never copy tracked release data over an existing runtime data directory.
  if [[ ! -d "$SHARED_DIR/$name" ]]; then
    mkdir -p "$SHARED_DIR/$name"
    if [[ ! -L "$RELEASE_DIR/$name" && -d "$RELEASE_DIR/$name" ]]; then
      cp -a "$RELEASE_DIR/$name/." "$SHARED_DIR/$name/"
    fi
  fi
  if [[ -e "$RELEASE_DIR/$name" && ! -L "$RELEASE_DIR/$name" ]]; then
    mv "$RELEASE_DIR/$name" "$RELEASE_DIR/$name.release-source"
  fi
  ln -sfn "$SHARED_DIR/$name" "$RELEASE_DIR/$name"
done

if [[ ! -x "$VENV/bin/python" ]]; then
  python3 -m venv "$VENV"
fi
"$VENV/bin/python" -m pip install --disable-pip-version-check -r "$RELEASE_DIR/requirements-web.txt"

CURRENT="$APP_HOME/current"
if [[ -L "$CURRENT" ]]; then PREVIOUS_TARGET="$(readlink "$CURRENT")"; fi
NEXT_LINK="$APP_HOME/current.next"
ln -sfn "$RELEASE_DIR" "$NEXT_LINK"
mv -Tf "$NEXT_LINK" "$CURRENT"

cat > "$SERVICE_FILE" <<UNIT
[Unit]
Description=AION Workplace API
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
WorkingDirectory=$CURRENT
EnvironmentFile=$RUNTIME_DIR/workplace-auth.env
Environment=AION_RUNTIME_DIR=$RUNTIME_DIR
Environment=AION_WORKPLACE_HOST=0.0.0.0
Environment=AION_WORKPLACE_PORT=8765
Environment=AION_WORKPLACE_STATE_DB=$RUNTIME_DIR/workplace-worker-state.sqlite3
Environment=AION_ALLOW_PAID=false
ExecStart=$VENV/bin/python -m uvicorn web.workplace:app --host 0.0.0.0 --port 8765 --workers 3
Restart=always
RestartSec=5
TimeoutStopSec=20
NoNewPrivileges=true
UMask=0077

[Install]
WantedBy=default.target
UNIT
chmod 600 "$SERVICE_FILE"

# User services must be allowed to survive SSH logout and host reboot.
if command -v loginctl >/dev/null 2>&1 && [[ ! -e "/var/lib/systemd/linger/$USER" ]]; then
  sudo loginctl enable-linger "$USER"
fi
systemctl --user daemon-reload
systemctl --user enable aion-workplace.service
if ! systemctl --user restart aion-workplace.service; then
  if [[ -n "$PREVIOUS_TARGET" ]]; then
    ln -sfn "$PREVIOUS_TARGET" "$NEXT_LINK"
    mv -Tf "$NEXT_LINK" "$CURRENT"
    systemctl --user restart aion-workplace.service || true
  fi
  exit 1
fi

# Readiness check is limited to the authenticated status endpoint; no task is run.
HOST_IP="$(hostname -I | awk '{print $1}')"
if [[ -z "$HOST_IP" ]]; then
  echo "Could not determine an Ubuntu host network address for readiness verification." >&2
  exit 1
fi
ready=0
for _ in $(seq 1 20); do
  if curl --silent --show-error --fail --max-time 3 \
      --user "$AION_WEB_USERNAME:$AION_WEB_PASSWORD" \
      "http://$HOST_IP:8765/api/status" >/dev/null; then
    ready=1
    break
  fi
  sleep 2
done
if [[ "$ready" != 1 ]]; then
  echo "Workplace did not become healthy; inspect: journalctl --user -u aion-workplace.service -n 100" >&2
  if [[ -n "$PREVIOUS_TARGET" ]]; then
    ln -sfn "$PREVIOUS_TARGET" "$NEXT_LINK"
    mv -Tf "$NEXT_LINK" "$CURRENT"
    systemctl --user restart aion-workplace.service || true
  fi
  exit 1
fi

echo "AION Workplace deployed on Ubuntu. Release: $RELEASE_ID"
echo "Service: systemctl --user status aion-workplace.service"
echo "Persistent runtime: $RUNTIME_DIR (preserved across releases)"
echo "Listening on 0.0.0.0:8765 (Ubuntu network interfaces). Public HTTPS still requires DNS/TLS routing and firewall access."
