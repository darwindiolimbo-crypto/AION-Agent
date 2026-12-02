#!/usr/bin/env python3
"""Fail-fast, secret-safe preflight for the configured YouTube Publisher channel."""
from __future__ import annotations
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

REQUIRED = ("YOUTUBE_TOKEN_JSON", "YOUTUBE_OAUTH_CLIENT_JSON")


def main():
    missing = [name for name in REQUIRED if not os.getenv(name, "").strip()]
    if missing:
        print(json.dumps({
            "status": "BLOCKED_MISSING_GITHUB_SECRETS",
            "missing": missing,
            "next_action": "Add the listed values in repository Settings > Secrets and variables > Actions.",
        }, indent=2))
        return 2
    for name in REQUIRED[:2]:
        try:
            value = json.loads(os.environ[name])
        except json.JSONDecodeError:
            print(json.dumps({"status": "BLOCKED_INVALID_JSON_SECRET", "secret": name}))
            return 2
        if not isinstance(value, dict):
            print(json.dumps({"status": "BLOCKED_INVALID_JSON_SECRET", "secret": name}))
            return 2
    token = json.loads(os.environ["YOUTUBE_TOKEN_JSON"])
    if not token.get("access_token") and not token.get("refresh_token"):
        print(json.dumps({
            "status": "BLOCKED_TOKEN_MISSING",
            "secret": "YOUTUBE_TOKEN_JSON",
            "next_action": "Re-authorize the intended YouTube channel with offline access and upload scope.",
        }, indent=2))
        return 2
    try:
        from modules.departments.youtube_ops import verify_upload_channel
        channel = verify_upload_channel()
    except Exception as exc:
        print(json.dumps({
            "status": "BLOCKED_CHANNEL_AUTH_CHECK",
            "error": f"{type(exc).__name__}: {str(exc)[:700]}",
            "next_action": "Correct OAuth scopes/token refresh, or set YOUTUBE_CHANNEL_ID if you want an explicit channel match, then rerun preflight.",
        }, indent=2))
        return 2
    print(json.dumps({"status": "YOUTUBE_CHANNEL_AUTHENTICATED", "channel": channel, "upload_scope": "verified"}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
