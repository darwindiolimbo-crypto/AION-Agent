from __future__ import annotations

import json
from pathlib import Path
from google_auth_oauthlib.flow import InstalledAppFlow

# Channel identity verification requires readonly access; publishing requires upload access.
SCOPES = [
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/youtube.upload",
]


def main() -> None:
    secret_path = Path("client_secret.json")
    if not secret_path.exists():
        raise FileNotFoundError(
            "Place your OAuth Desktop App client_secret.json in the current folder first."
        )

    flow = InstalledAppFlow.from_client_secrets_file(str(secret_path), SCOPES)
    # prompt="consent" + access_type="offline" ensures Google returns a refresh_token
    creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")

    raw_cfg = json.loads(secret_path.read_text(encoding="utf-8"))
    installed = raw_cfg.get("installed") or raw_cfg.get("web") or {}

    token_secret = {
        "access_token": creds.token,
        "refresh_token": creds.refresh_token,
        "token_type": creds.token_type or "Bearer",
        "expiry": creds.expiry.isoformat().replace("+00:00", "Z") if creds.expiry else None,
    }
    print("\\n=== UPDATE THESE TWO GITHUB ACTIONS SECRETS ===")
    print("YOUTUBE_TOKEN_JSON=" + json.dumps(token_secret, separators=(",", ":")))
    print("YOUTUBE_OAUTH_CLIENT_JSON=" + json.dumps(raw_cfg, separators=(",", ":")))
    print("Required scopes: " + " ".join(SCOPES))
    print("Keep both JSON values private; never commit them.")
    print("==============================================\\n")


if __name__ == "__main__":
    main()
