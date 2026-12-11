#!/usr/bin/env python3
"""Fail-fast, secret-safe preflight for the configured YouTube Publisher channel."""
from __future__ import annotations
import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

REQUIRED = ("YOUTUBE_TOKEN_JSON", "YOUTUBE_OAUTH_CLIENT_JSON", "YOUTUBE_CHANNEL_ID")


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
        from modules.departments.youtube_ops import _token, verify_upload_channel
        channel = verify_upload_channel()
        # Scope inspection must use the access token that just authenticated the
        # channel. Forcing a refresh here incorrectly rejects valid access tokens
        # when OAuth did not return a refresh_token; refresh is only needed when
        # the access token expires or an API request returns 401.
        access_token = _token()
        refresh_token_available = bool(token.get("refresh_token"))
        tokeninfo_url = "https://oauth2.googleapis.com/tokeninfo?" + urllib.parse.urlencode({
            "access_token": access_token,
        })
        request = urllib.request.Request(tokeninfo_url, headers={"Accept": "application/json"})
        with urllib.request.urlopen(request, timeout=20) as response:
            token_info = json.loads(response.read().decode("utf-8"))
        granted_scopes = set(str(token_info.get("scope", "")).split())
        upload_scope = "https://www.googleapis.com/auth/youtube.upload"
        if upload_scope not in granted_scopes:
            print(json.dumps({
                "status": "BLOCKED_YOUTUBE_UPLOAD_SCOPE_MISSING",
                "channel": channel,
                "required_scope": upload_scope,
                "granted_scopes": sorted(granted_scopes),
                "next_action": "Re-authorize the intended channel with the YouTube upload scope and update YOUTUBE_TOKEN_JSON.",
            }, indent=2))
            return 2
    except Exception as exc:
        error_text = str(exc)
        next_action = "Correct OAuth scopes or YOUTUBE_CHANNEL_ID, then rerun preflight."
        if "YouTube refresh token missing" in error_text:
            next_action = (
                "Update the GitHub Actions secret YOUTUBE_TOKEN_JSON with the authorized-user token JSON "
                "containing refresh_token. Re-authorize with offline access (access_type=offline and consent). "
                "Keep YOUTUBE_OAUTH_CLIENT_JSON as the OAuth client credentials JSON; do not put the refresh "
                "token there. Then rerun this preflight."
            )
        print(json.dumps({
            "status": "BLOCKED_CHANNEL_AUTH_CHECK",
            "error": f"{type(exc).__name__}: {error_text[:700]}",
            "next_action": next_action,
        }, indent=2))
        return 2
    print(json.dumps({
        "status": "YOUTUBE_CHANNEL_AND_UPLOAD_SCOPE_VERIFIED",
        "channel": channel,
        "upload_scope": "https://www.googleapis.com/auth/youtube.upload",
        "refresh_token_available": refresh_token_available,
        "refresh_warning": (
            None if refresh_token_available else
            "Current access token authenticated successfully, but AION cannot renew it after expiry. "
            "A fresh offline-access grant is required before long-term unattended publishing."
        ),
        "quota_or_account_upload_limit": "NOT_TESTED_NO_UPLOAD_ATTEMPTED",
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
