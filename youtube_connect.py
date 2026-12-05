from __future__ import annotations

import json
import os
import random
import time
from pathlib import Path
from typing import Any

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
RETRIABLE_STATUS = {500, 502, 503, 504}


def _json_secret(name: str) -> dict[str, Any]:
    raw = os.environ.get(name, "").strip()
    if not raw: return {}
    try: value = json.loads(raw)
    except json.JSONDecodeError as exc: raise RuntimeError(f"{name} must contain valid JSON.") from exc
    if not isinstance(value, dict): raise RuntimeError(f"{name} must contain a JSON object.")
    return value

def _get_credentials(token_file: str = "token.json") -> Credentials:
    client_id = os.environ.get("YT_CLIENT_ID", "").strip()
    client_secret = os.environ.get("YT_CLIENT_SECRET", "").strip()
    refresh_token = os.environ.get("YT_REFRESH_TOKEN", "").strip()
    if not (client_id and client_secret and refresh_token):
        raw_client = _json_secret("YOUTUBE_OAUTH_CLIENT_JSON")
        client = raw_client.get("installed") or raw_client.get("web") or raw_client
        token = _json_secret("YOUTUBE_TOKEN_JSON")
        client_id = client_id or str(client.get("client_id") or token.get("client_id") or "").strip()
        client_secret = client_secret or str(client.get("client_secret") or token.get("client_secret") or "").strip()
        refresh_token = refresh_token or str(token.get("refresh_token") or "").strip()
        if not refresh_token and Path(token_file).is_file():
            saved = json.loads(Path(token_file).read_text(encoding="utf-8"))
            refresh_token = str(saved.get("refresh_token") or "").strip()
    if not (client_id and client_secret and refresh_token):
        raise RuntimeError("Missing YouTube OAuth data: provide YT_* variables or YOUTUBE_OAUTH_CLIENT_JSON and YOUTUBE_TOKEN_JSON.")
    creds = Credentials(token=None, refresh_token=refresh_token,
        token_uri=str(client.get("token_uri") or "https://oauth2.googleapis.com/token") if 'client' in locals() else "https://oauth2.googleapis.com/token",
        client_id=client_id, client_secret=client_secret, scopes=SCOPES)
    # Always exchange the refresh token: token=None has no usable access token.
    creds.refresh(Request())
    return creds

def _normalize_tags(tags: list[str] | None, max_total_chars: int = 480) -> list[str]:
    clean: list[str] = []
    used_chars = 0
    for raw in tags or []:
        t = " ".join(str(raw).replace("#", "").split()).strip()
        if not t or t.lower() in {x.lower() for x in clean}:
            continue
        if used_chars + len(t) > max_total_chars:
            break
        clean.append(t)
        used_chars += len(t)
    return clean


def upload_video(
    file_path: str,
    title: str,
    description: str = "",
    tags: list[str] | None = None,
    *,
    category_id: str = "22",
    privacy_status: str | None = None,
    made_for_kids: bool = False,
    contains_synthetic_media: bool = True,
    max_retries: int = 5,
) -> dict[str, Any]:
    src = Path(file_path)
    if not src.exists() or src.stat().st_size == 0:
        raise FileNotFoundError(f"Video file missing or empty: {file_path}")

    chosen_privacy = (
        privacy_status
        or os.environ.get("AION_YT_PRIVACY", "unlisted").strip().lower()
    )
    if chosen_privacy not in {"public", "unlisted", "private"}:
        chosen_privacy = "unlisted"

    creds = _get_credentials()
    youtube = build("youtube", "v3", credentials=creds, cache_discovery=False)

    body: dict[str, Any] = {
        "snippet": {
            "title": title.strip()[:100] or "AION Automated Episode",
            "description": description.strip()[:5000],
            "tags": _normalize_tags(tags),
            "categoryId": str(category_id),
        },
        "status": {
            "privacyStatus": chosen_privacy,
            "selfDeclaredMadeForKids": bool(made_for_kids),
            "containsSyntheticMedia": bool(contains_synthetic_media),
        },
        "paidProductPlacementDetails": {
            "hasPaidProductPlacement": False,
        },
    }

    media = MediaFileUpload(str(src), chunksize=1024 * 1024, resumable=True)
    request = youtube.videos().insert(
        part="snippet,status,paidProductPlacementDetails",
        body=body,
        media_body=media,
    )

    response: dict[str, Any] | None = None
    attempt = 0

    while response is None:
        try:
            _, response = request.next_chunk()
        except HttpError as err:
            status_code = err.resp.status if err.resp is not None else 0
            reason = ""
            try:
                reason = json.loads(err.content.decode("utf-8")).get("error", {}).get("errors", [{}])[0].get("reason", "")
            except Exception:
                reason = str(err)

            if reason == "quotaExceeded":
                raise RuntimeError("YouTube Data API quotaExceeded: stop upload retries for this run.") from err

            if status_code in RETRIABLE_STATUS and attempt < max_retries:
                attempt += 1
                sleep_sec = (2 ** attempt) + random.uniform(0, 1.5)
                time.sleep(sleep_sec)
            else:
                raise RuntimeError(f"YouTube upload HttpError ({status_code}, {reason}): {err}") from err
        except Exception as err:
            if attempt < max_retries:
                attempt += 1
                sleep_sec = (2 ** attempt) + random.uniform(0, 1.5)
                time.sleep(sleep_sec)
            else:
                raise RuntimeError(f"YouTube upload failed after {max_retries} retries: {err}") from err

    video_id = response.get("id", "")
    if not video_id:
        raise RuntimeError(f"YouTube upload completed without video id: {response}")

    # Verify the upload by reading the resource back through YouTube Data API.
    readback = youtube.videos().list(part="snippet,status", id=video_id).execute()
    items = readback.get("items") or []
    if not items:
        raise RuntimeError(f"YouTube accepted upload {video_id}, but read-back returned no video.")
    uploaded = items[0]
    actual_privacy = str(uploaded.get("status", {}).get("privacyStatus", ""))
    actual_title = str(uploaded.get("snippet", {}).get("title", ""))
    if actual_privacy != chosen_privacy or not actual_title:
        raise RuntimeError("YouTube upload read-back did not confirm expected title and privacy.")
    return {"video_id": video_id, "watch_url": f"https://www.youtube.com/watch?v={video_id}",
        "privacy_status": actual_privacy, "verified": True,
        "verification": {"method": "youtube_data_api_videos_list", "video_id": video_id,
            "title": actual_title, "privacy_status": actual_privacy}}
