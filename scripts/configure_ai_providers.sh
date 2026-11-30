#!/usr/bin/env bash
set -euo pipefail

RUNTIME_DIR="${AION_RUNTIME_DIR:-/home/runner/aion-runtime}"
ENV_FILE="${AION_PROVIDER_ENV_FILE:-$RUNTIME_DIR/provider.env}"
mkdir -p "$RUNTIME_DIR"
touch "$ENV_FILE"
chmod 600 "$ENV_FILE"

set_secret() {
    local name="$1"
    local value="$2"
    local tmp="${ENV_FILE}.tmp"
    if [ -n "$value" ]; then
        grep -v -E "^$name=" "$ENV_FILE" > "$tmp" || true
        printf '%s=%s\n' "$name" "$value" >> "$tmp"
        mv "$tmp" "$ENV_FILE"
        chmod 600 "$ENV_FILE"
    fi
}

printf 'Enter API keys. Leave a key blank to keep its existing value.\n'
read -r -s -p 'Gemini API key: ' GEMINI_API_KEY
printf '\n'
read -r -s -p 'Groq API key: ' GROQ_API_KEY
printf '\n'
read -r -s -p 'OpenAI API key: ' OPENAI_API_KEY
printf '\n'
read -r -p 'Allow paid OpenAI API requests? [y/N]: ' ALLOW_PAID

set_secret GEMINI_API_KEY "$GEMINI_API_KEY"
set_secret GROQ_API_KEY "$GROQ_API_KEY"
set_secret OPENAI_API_KEY "$OPENAI_API_KEY"

if [[ "$ALLOW_PAID" =~ ^[Yy]([Ee][Ss])?$ ]]; then
    set_secret AION_ALLOW_PAID true
else
    set_secret AION_ALLOW_PAID false
fi

printf '\nProvider credential presence (values are never displayed):\n'
for name in GEMINI_API_KEY GROQ_API_KEY OPENAI_API_KEY; do
    if grep -q "^$name=.+" "$ENV_FILE"; then
        printf '  %s: present\n' "$name"
    else
        printf '  %s: missing\n' "$name"
    fi
done
if grep -q '^AION_ALLOW_PAID=true$' "$ENV_FILE"; then
    printf '  OpenAI paid access: enabled\n'
else
    printf '  OpenAI paid access: disabled (safe default)\n'
fi
printf '\nSaved securely to %s (permissions 600).\n' "$ENV_FILE"
