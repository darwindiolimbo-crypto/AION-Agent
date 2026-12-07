#!/usr/bin/env bash
set -euo pipefail
RUNTIME_DIR="${AION_RUNTIME_DIR:-/home/runner/aion-runtime}"
ENV_FILE="${AION_PROVIDER_ENV_FILE:-$RUNTIME_DIR/provider.env}"
mkdir -p "$RUNTIME_DIR"
touch "$ENV_FILE"
chmod 600 "$ENV_FILE"
read -r -s -p 'Gemini API key (leave blank to keep existing): ' GEMINI_API_KEY
printf '\n'
if [ -n "$GEMINI_API_KEY" ]; then
  tmp="${ENV_FILE}.tmp"
  grep -v -E '^(GEMINI_API_KEY|GROQ_API_KEY|OPENROUTER_API_KEY|OPENAI_API_KEY|AION_ALLOW_PAID|AION_GROQ_MODEL|AION_OPENROUTER_MODEL)=' "$ENV_FILE" > "$tmp" || true
  printf 'GEMINI_API_KEY=%s\n' "$GEMINI_API_KEY" >> "$tmp"
  mv "$tmp" "$ENV_FILE"
fi
# Remove non-Gemini provider credentials and paid-provider switches.
tmp="${ENV_FILE}.tmp"
grep -v -E '^(GROQ_API_KEY|OPENROUTER_API_KEY|OPENAI_API_KEY|AION_ALLOW_PAID|AION_GROQ_MODEL|AION_OPENROUTER_MODEL)=' "$ENV_FILE" > "$tmp" || true
mv "$tmp" "$ENV_FILE"
chmod 600 "$ENV_FILE"
if grep -q '^GEMINI_API_KEY=.' "$ENV_FILE"; then
  echo 'Gemini credential: present (value hidden)'
else
  echo 'Gemini credential: missing'
fi
echo "Saved securely to $ENV_FILE (permissions 600)."
