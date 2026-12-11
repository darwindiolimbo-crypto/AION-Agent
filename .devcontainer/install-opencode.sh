#!/usr/bin/env bash
# Install OpenCode CLI in the Codespace user environment and make it available
# in both the current postCreate shell and future interactive bash sessions.
set -Eeuo pipefail

export OPENCODE_INSTALL_DIR="$HOME/.opencode/bin"
mkdir -p "$OPENCODE_INSTALL_DIR"

if ! command -v opencode >/dev/null 2>&1 && [[ ! -x "$OPENCODE_INSTALL_DIR/opencode" ]]; then
  curl -fsSL https://opencode.ai/v2/install | bash
fi

if [[ -x "$OPENCODE_INSTALL_DIR/opencode" ]]; then
  case ":$PATH:" in
    *":$OPENCODE_INSTALL_DIR:"*) ;;
    *) export PATH="$OPENCODE_INSTALL_DIR:$PATH" ;;
  esac
  if ! grep -Fq 'export PATH="$HOME/.opencode/bin:$PATH"' "$HOME/.bashrc" 2>/dev/null; then
    printf '\n# OpenCode CLI installed for AION development\nexport PATH="$HOME/.opencode/bin:$PATH"\n' >> "$HOME/.bashrc"
  fi
fi

if ! command -v opencode >/dev/null 2>&1; then
  echo "OpenCode installation completed without a discoverable CLI binary." >&2
  echo "Expected: $OPENCODE_INSTALL_DIR/opencode" >&2
  exit 1
fi

opencode --version
