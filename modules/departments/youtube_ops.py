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
import subprocess
from datetime import datetime, timedelta, timezone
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


def _token(force_refresh=False):
    if not TOKEN_FILE.exists():
        raise RuntimeError("YouTube token missing. Configure YOUTUBE_TOKEN_JSON in GitHub Actions secrets.")
    data = _load_json(TOKEN_FILE)
    token = data.get("access_token")
    expiry = data.get("expiry") or data.get("expires_at")
    expired = not token
    if expiry:
        try:
            parsed = datetime.fromisoformat(str(expiry).replace("Z", "+00:00"))
            expired = parsed <= datetime.now(timezone.utc) + timedelta(minutes=3)
        except ValueError:
            expired = True
    elif data.get("expires_in") is not None and data.get("issued_at"):
        try:
            issued = datetime.fromisoformat(str(data["issued_at"]).replace("Z", "+00:00"))
            expired = issued + timedelta(seconds=int(data["expires_in"])) <= datetime.now(timezone.utc) + timedelta(minutes=3)
        except (ValueError, TypeError):
            expired = True
    if not force_refresh and not expired:
        return token
    refresh_token = data.get("refresh_token")
    if not refresh_token:
        if token and not force_refresh:
            return token
        raise RuntimeError("YouTube refresh token missing; re-authorize the channel with offline access.")
    oauth_path = ROOT / "credentials" / "youtube_oauth.json"
    if not oauth_path.exists():
        raise RuntimeError("YouTube OAuth client JSON missing.")
    oauth = _load_json(oauth_path)
    client = oauth.get("installed") or oauth.get("web") or oauth
    token_uri = client.get("token_uri", "https://oauth2.googleapis.com/token")
    payload = urllib.parse.urlencode({
        "client_id": client["client_id"],
        "client_secret": client["client_secret"],
        "refresh_token": refresh_token,
        "grant_type": "refresh_token",
    }).encode()
    req = urllib.request.Request(token_uri, data=payload, method="POST",
        headers={"Content-Type": "application/x-www-form-urlencoded"})
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            refreshed = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"YouTube OAuth refresh failed ({exc.code}): {detail}") from exc
    if not refreshed.get("access_token"):
        raise RuntimeError("YouTube OAuth refresh returned no access token.")
    data["access_token"] = refreshed["access_token"]
    data["token_type"] = refreshed.get("token_type", data.get("token_type", "Bearer"))
    data["expires_in"] = refreshed.get("expires_in", 3600)
    data["expiry"] = (datetime.now(timezone.utc) + timedelta(seconds=int(data["expires_in"]))).isoformat().replace("+00:00", "Z")
    data["refresh_token"] = refreshed.get("refresh_token", refresh_token)
    tmp = TOKEN_FILE.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    tmp.replace(TOKEN_FILE)
    try:
        TOKEN_FILE.chmod(0o600)
    except OSError:
        pass
    return data["access_token"]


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
    for attempt in range(2):
        req = urllib.request.Request(
            url, data=payload, method=method,
            headers={
                "Authorization": "Bearer " + _token(force_refresh=bool(attempt)),
                "Accept": "application/json",
                **({"Content-Type": "application/json"} if payload is not None else {}),
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as response:
                raw = response.read()
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as exc:
            if exc.code == 401 and attempt == 0:
                continue
            detail = exc.read().decode("utf-8", errors="replace")[:1200]
            raise RuntimeError(f"YouTube API {exc.code}: {detail}") from exc
    raise RuntimeError("YouTube API authorization failed after token refresh.")


def _open_with_refresh(url, data, method, headers, timeout):
    """Open an OAuth-protected request, refreshing and retrying once on 401."""
    for attempt in range(2):
        request_headers = dict(headers)
        request_headers["Authorization"] = "Bearer " + _token(force_refresh=bool(attempt))
        req = urllib.request.Request(url, data=data, method=method, headers=request_headers)
        try:
            return urllib.request.urlopen(req, timeout=timeout)
        except urllib.error.HTTPError as exc:
            if exc.code == 401 and attempt == 0:
                continue
            raise
    raise RuntimeError("YouTube authorization failed after token refresh.")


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
        "metrics": "views,estimatedMinutesWatched,averageViewDuration,subscribersGained,subscribersLost,likes,shares,comments",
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
                      agent_approval=None, chunk_size=DEFAULT_CHUNK_SIZE,
                      thumbnail_path=None, made_for_kids=False):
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
            agent_approval, path, title, description, category_id, tags,
            thumbnail_path=thumbnail_path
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
        "status": {"privacyStatus": privacy_status,
                   **({"selfDeclaredMadeForKids": True} if made_for_kids else {})},
    }
    mime_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    initiate_url = UPLOAD_API + "/videos?" + urllib.parse.urlencode({
        "uploadType": "resumable",
        "part": "snippet,status",
    })
    initiate_headers = {
        "Content-Type": "application/json; charset=UTF-8",
        "X-Upload-Content-Type": mime_type,
        "X-Upload-Content-Length": str(file_size),
    }
    try:
        with _open_with_refresh(
            initiate_url, json.dumps(metadata).encode("utf-8"), "POST",
            initiate_headers, 30
        ) as response:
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



def upload_short_file(file_path, title, description="", category_id="22",
                      tags=None, privacy_status="public",
                      department="youtube_publisher", approved=False,
                      agent_approval=None, chunk_size=DEFAULT_CHUNK_SIZE,
                      thumbnail_path=None, made_for_kids=False):
    """Validate a vertical short-form video, then upload through the same approval gate.

    The helper requires FFprobe to be installed. It deliberately fails closed
    when media metadata cannot be inspected or the asset is not vertical.
    """
    path = Path(file_path).expanduser()
    if not path.is_file():
        raise FileNotFoundError(f"Short video file not found: {path}")
    try:
        result = subprocess.run(
            [
                "ffprobe", "-v", "error", "-show_entries",
                "format=duration:stream=codec_type,width,height",
                "-of", "json", str(path),
            ],
            check=True, capture_output=True, text=True, timeout=30,
        )
        media = json.loads(result.stdout)
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError) as exc:
        raise RuntimeError(
            "Cannot validate YouTube Short: FFprobe is required and must read the video."
        ) from exc

    video_streams = [
        stream for stream in media.get("streams", [])
        if stream.get("codec_type") == "video"
    ]
    if not video_streams:
        raise ValueError("Short video must contain a video stream.")
    width = int(video_streams[0].get("width") or 0)
    height = int(video_streams[0].get("height") or 0)
    if width <= 0 or height <= 0 or height <= width:
        raise ValueError(
            f"YouTube Short must be vertical (height > width); got {width}x{height}."
        )
    duration = float(media.get("format", {}).get("duration") or 0)
    if duration <= 0 or duration > 180:
        raise ValueError(
            f"YouTube Short duration must be greater than 0 and no more than 180 seconds; got {duration:.2f}s."
        )

    return upload_video_file(
        file_path=path,
        title=title,
        description=description,
        category_id=category_id,
        tags=tags,
        privacy_status=privacy_status,
        department=department,
        approved=approved,
        agent_approval=agent_approval,
        chunk_size=chunk_size,
        thumbnail_path=thumbnail_path,
        made_for_kids=made_for_kids,
    )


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


def verify_public_video(video_id, require_made_for_kids=False):
    """Verify the exact video ID is public and, when requested, child-directed."""
    if not isinstance(video_id, str) or not video_id.strip():
        return False
    result = _request("GET", "videos", {"part": "status,snippet", "id": video_id})
    items = result.get("items", [])
    if not items or items[0].get("id") != video_id:
        return False
    status = items[0].get("status", {})
    if status.get("privacyStatus") != "public":
        return False
    if require_made_for_kids and status.get("selfDeclaredMadeForKids") is not True:
        return False
    return True


def upload_thumbnail_file(video_id, thumbnail_path, approval, video_path,
                          title, description, category_id, tags):
    """Set the hash-approved thumbnail after all four release reviews pass."""
    perms = _department_permissions("youtube_publisher")
    if "video_upload" not in perms.get("write", []):
        raise YouTubePermissionError("Publisher lacks video upload permission for thumbnail.")
    validate_agent_approval(
        approval, video_path, title, description, category_id, tags,
        thumbnail_path=thumbnail_path,
    )
    path = Path(thumbnail_path)
    if not path.is_file() or path.stat().st_size <= 0:
        raise FileNotFoundError("Approved thumbnail image is missing.")
    url = UPLOAD_API + "/thumbnails/set?" + urllib.parse.urlencode({"videoId": video_id})
    headers = {
        "Content-Type": mimetypes.guess_type(path.name)[0] or "image/jpeg",
        "Content-Length": str(path.stat().st_size),
    }
    try:
        with _open_with_refresh(url, path.read_bytes(), "POST", headers, 60) as response:
            raw = response.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:1000]
        raise RuntimeError(f"YouTube thumbnail upload {exc.code}: {detail}") from exc

