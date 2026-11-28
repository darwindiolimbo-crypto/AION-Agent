"""AION YouTube operations connector with department-scoped permission checks.

Token files are local-only. OAuth scope union is shared by Google; this module
adds a role-based guard and explicit human approval for consequential actions.
"""
import json
import urllib.parse
import urllib.request
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOKEN_FILE = ROOT / "credentials" / "youtube_token.json"
PERMISSIONS_FILE = Path(__file__).with_name("youtube_permissions.json")
API = "https://www.googleapis.com/youtube/v3"


class YouTubePermissionError(PermissionError):
    pass


def _load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _token():
    if not TOKEN_FILE.exists():
        raise RuntimeError("YouTube token missing. Run youtube_connect.py first.")
    data = _load_json(TOKEN_FILE)
    token = data.get("access_token")
    if not token:
        raise RuntimeError("YouTube access token missing.")
    return token


def _department_permissions(department):
    config = _load_json(PERMISSIONS_FILE)
    entry = config.get("departments", {}).get(department)
    if not entry:
        raise YouTubePermissionError(f"Unknown YouTube department: {department}")
    return entry


def _request(method, endpoint, params=None, body=None):
    url = API + "/" + endpoint
    if params:
        url += "?" + urllib.parse.urlencode(params, doseq=True)
    payload = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        method=method,
        headers={
            "Authorization": "Bearer " + _token(),
            "Accept": "application/json",
            **({"Content-Type": "application/json"} if payload is not None else {}),
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            raw = response.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:1200]
        raise RuntimeError(f"YouTube API {exc.code}: {detail}") from exc


def channel_summary(department="youtube_account_manager"):
    perms = _department_permissions(department)
    if "channel_read" not in perms.get("read", []):
        raise YouTubePermissionError("This department is not allowed to read channel data.")
    result = _request("GET", "channels", {"part": "snippet,statistics,contentDetails", "mine": "true"})
    return result.get("items", [])


def recent_uploads(department="youtube_account_manager", limit=10):
    perms = _department_permissions(department)
    if "channel_read" not in perms.get("read", []):
        raise YouTubePermissionError("This department is not allowed to read channel data.")
    limit = max(1, min(int(limit), 50))
    channels = _request("GET", "channels", {"part": "contentDetails", "mine": "true"})
    items = channels.get("items", [])
    if not items:
        return []
    uploads_id = items[0].get("contentDetails", {}).get("relatedPlaylists", {}).get("uploads")
    if not uploads_id:
        return []
    playlist = _request("GET", "playlistItems", {"part": "snippet,contentDetails", "playlistId": uploads_id, "maxResults": limit})
    return playlist.get("items", [])


def analytics_report(department="youtube_analyst", start_date=None, end_date=None):
    # Analytics uses a different endpoint/API query and is kept read-only.
    perms = _department_permissions(department)
    if "analytics_read" not in perms.get("read", []):
        raise YouTubePermissionError("This department is not allowed to read analytics.")
    if not start_date or not end_date:
        raise ValueError("Provide start_date and end_date (YYYY-MM-DD).")
    params = urllib.parse.urlencode({
        "ids": "channel==MINE",
        "startDate": start_date,
        "endDate": end_date,
        "metrics": "views,estimatedMinutesWatched,averageViewDuration,subscribersGained,subscribersLost",
    })
    req = urllib.request.Request(
        "https://youtubeanalytics.googleapis.com/v2/reports?" + params,
        headers={"Authorization": "Bearer " + _token(), "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            return json.loads(response.read())
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:1200]
        raise RuntimeError(f"YouTube Analytics API {exc.code}: {detail}") from exc


def _require_write(department, scope_key, approval, action):
    perms = _department_permissions(department)
    if scope_key not in perms.get("write", []):
        raise YouTubePermissionError(f"{department} lacks write permission for {action}.")
    if not approval:
        raise YouTubePermissionError(f"Human approval required before {action}.")


def update_video_metadata(video_id, title=None, description=None, tags=None,
                         department="youtube_publisher", approved=False):
    _require_write(department, "video_comment_caption_management", approved, "metadata update")
    if title is None and description is None and tags is None:
        raise ValueError("At least one metadata field is required.")
    existing = _request("GET", "videos", {"part": "snippet", "id": video_id})
    items = existing.get("items", [])
    if not items:
        raise ValueError("Video not found or inaccessible.")
    snippet = dict(items[0].get("snippet", {}))
    if title is not None:
        snippet["title"] = title
    if description is not None:
        snippet["description"] = description
    if tags is not None:
        snippet["tags"] = tags
    return _request("PUT", "videos", {"part": "snippet"}, {
        "id": video_id,
        "snippet": snippet,
    })


def publish_video(video_id, department="youtube_publisher", approved=False):
    _require_write(department, "video_upload", approved, "publish/status update")
    return _request("PUT", "videos", {"part": "status"}, {
        "id": video_id,
        "status": {"privacyStatus": "public"},
    })


def delete_video(video_id, department="youtube_account_manager", approved=False):
    perms = _department_permissions(department)
    if "video_comment_caption_management" not in perms.get("delete", []):
        raise YouTubePermissionError("Delete permission is not granted to this department.")
    if not approved:
        raise YouTubePermissionError("Human approval required before video deletion.")
    return _request("DELETE", "videos", {"id": video_id})
