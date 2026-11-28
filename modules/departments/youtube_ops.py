"""AION YouTube operations connector with department-scoped permission checks.

Token files are local-only. OAuth scope union is shared by Google; this module
adds role-based guards and explicit human approval for consequential actions.
"""
import json
import mimetypes
import re
import urllib.parse
import urllib.request
import urllib.error
from pathlib import Path

from modules.departments.metadata_workflow import validate_agent_approval

ROOT = Path(__file__).resolve().parents[2]
TOKEN_FILE = ROOT / "credentials" / "youtube_token.json"
PERMISSIONS_FILE = Path(__file__).with_name("youtube_permissions.json")
API = "https://www.googleapis.com/youtube/v3"
UPLOAD_API = "https://www.googleapis.com/upload/youtube/v3"
DEFAULT_CHUNK_SIZE = 8 * 1024 * 1024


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



def list_video_comments(video_id, department="youtube_account_manager", limit=100):
    """Read top-level comments for a video; no comments are changed."""
    perms = _department_permissions(department)
    if "video_comment_caption_management" not in perms.get("read", []):
        raise YouTubePermissionError("This department is not allowed to read comments.")
    limit = max(1, min(int(limit), 100))
    return _request("GET", "commentThreads", {
        "part": "snippet,replies",
        "videoId": video_id,
        "maxResults": limit,
        "order": "time",
    }).get("items", [])


def moderate_comment(comment_id, moderation_status,
                     department="youtube_account_manager", approved=False):
    """Hold, publish, or mark a comment as spam after exact human approval."""
    _require_write(
        department, "video_comment_caption_management", approved,
        "comment moderation"
    )
    allowed = {"heldForReview", "published", "rejected"}
    if moderation_status not in allowed:
        raise ValueError(
            "moderation_status must be heldForReview, published, or rejected."
        )
    if not isinstance(comment_id, str) or not comment_id.strip():
        raise ValueError("A comment ID is required.")
    return _request(
        "POST", "comments/setModerationStatus",
        {"id": comment_id, "moderationStatus": moderation_status},
    )


def draft_video_suggestion_comment(video_title):
    """Prepare, but never post, a viewer-facing request for future video ideas."""
    title = str(video_title or "this video").strip()
    return (
        f"🐨🍌 Thanks for watching {title}! What should Koala do in the next "
        "episode? Share your ideas below — we may turn a suggestion into a "
        "future adventure!"
    )

def analytics_report(department="youtube_analyst", start_date=None, end_date=None):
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
    if approval is not True:
        raise YouTubePermissionError(
            f"Human approval required before {action}; pass approved=True only "
            "after the user approves this exact action and its details."
        )


def upload_video_file(file_path, title, description="", category_id="22",
                      tags=None, privacy_status="public",
                      department="youtube_publisher", approved=False,
                      agent_approval=None, chunk_size=DEFAULT_CHUNK_SIZE):
    """Upload a local video using YouTube's resumable, chunked upload API.

    Uploads may proceed with either explicit human approval (approved=True)
    or a specialist approval record bound to the exact file and metadata.
    Uploads default to public visibility.
    """
    if agent_approval is not None:
        perms = _department_permissions(department)
        if "video_upload" not in perms.get("write", []):
            raise YouTubePermissionError(
                f"{department} lacks write permission for video upload."
            )
    else:
        _require_write(department, "video_upload", approved, "video upload")

    path = Path(file_path).expanduser()
    if not path.is_file():
        raise FileNotFoundError(f"Video file not found: {path}")
    file_size = path.stat().st_size
    if file_size <= 0:
        raise ValueError("Video file is empty.")
    if not isinstance(title, str) or not title.strip() or len(title) > 100:
        raise ValueError("title must contain 1–100 characters.")
    if not isinstance(description, str) or len(description) > 5000:
        raise ValueError("description must be 5000 characters or fewer.")
    if not isinstance(category_id, str) or not category_id.strip():
        raise ValueError("category_id must be a non-empty YouTube category ID.")
    if privacy_status not in ("private", "unlisted", "public"):
        raise ValueError("privacy_status must be private, unlisted, or public.")
    if tags is None:
        tags = []
    if not isinstance(tags, list) or any(not isinstance(tag, str) for tag in tags):
        raise ValueError("tags must be a list of strings.")
    if agent_approval is not None:
        validate_agent_approval(
            agent_approval, path, title, description, category_id, tags
        )
    if not 256 * 1024 <= int(chunk_size) <= 64 * 1024 * 1024:
        raise ValueError("chunk_size must be between 256 KiB and 64 MiB.")

    metadata = {
        "snippet": {
            "title": title.strip(),
            "description": description,
            "categoryId": category_id,
            **({"tags": tags} if tags else {}),
        },
        "status": {"privacyStatus": privacy_status},
    }
    mime_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    initiate_url = UPLOAD_API + "/videos?" + urllib.parse.urlencode({
        "uploadType": "resumable",
        "part": "snippet,status",
    })
    initiate = urllib.request.Request(
        initiate_url,
        data=json.dumps(metadata).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": "Bearer " + _token(),
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Type": mime_type,
            "X-Upload-Content-Length": str(file_size),
        },
    )
    try:
        with urllib.request.urlopen(initiate, timeout=30) as response:
            upload_url = response.headers.get("Location")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:1200]
        raise RuntimeError(f"YouTube upload initiation {exc.code}: {detail}") from exc
    if not upload_url:
        raise RuntimeError("YouTube did not return a resumable upload URL.")

    offset = 0
    with path.open("rb") as video:
        while offset < file_size:
            video.seek(offset)
            chunk = video.read(min(int(chunk_size), file_size - offset))
            if not chunk:
                raise RuntimeError(f"Video read stopped unexpectedly at byte {offset}.")
            end = offset + len(chunk) - 1
            req = urllib.request.Request(
                upload_url,
                data=chunk,
                method="PUT",
                headers={
                    "Content-Type": mime_type,
                    "Content-Length": str(len(chunk)),
                    "Content-Range": f"bytes {offset}-{end}/{file_size}",
                },
            )
            try:
                with urllib.request.urlopen(req, timeout=120) as response:
                    raw = response.read()
                    if response.status in (200, 201):
                        return json.loads(raw) if raw else {}
                    raise RuntimeError(
                        f"Unexpected YouTube upload response: HTTP {response.status}."
                    )
            except urllib.error.HTTPError as exc:
                if exc.code == 308:
                    received = exc.headers.get("Range", "")
                    match = re.fullmatch(r"bytes=0-(\d+)", received.strip())
                    next_offset = int(match.group(1)) + 1 if match else 0
                    if next_offset <= offset:
                        raise RuntimeError(
                            "YouTube resumable upload made no forward progress; "
                            f"server reported Range={received!r}."
                        ) from exc
                    offset = next_offset
                    continue
                detail = exc.read().decode("utf-8", errors="replace")[:1200]
                raise RuntimeError(
                    f"YouTube video upload {exc.code} at byte {offset}: {detail}"
                ) from exc
    raise RuntimeError("YouTube upload ended without a completed video response.")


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
    if approved is not True:
        raise YouTubePermissionError("Human approval required before video deletion.")
    return _request("DELETE", "videos", {"id": video_id})
