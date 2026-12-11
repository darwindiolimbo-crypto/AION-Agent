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

    print("\n=== COPY THESE INTO GITHUB ACTIONS SECRETS ===")
    print(f"YT_CLIENT_ID={installed.get('client_id', '')}")
    print(f"YT_CLIENT_SECRET={installed.get('client_secret', '')}")
    print(f"YT_REFRESH_TOKEN={creds.refresh_token or ''}")
    print("============================================\n")


if __name__ == "__main__":
    main()
