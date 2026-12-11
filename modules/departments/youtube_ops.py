"""AION YouTube operations connector with department-scoped permission checks.

Token files are local-only. OAuth scope union is shared by Google; this module
adds role-based guards and explicit human approval for consequential actions.
"""
import json
import os
import csv
import gzip
import io
import mimetypes
import re
import urllib.parse
import urllib.request
import urllib.error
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


def _write_secret_json_from_env(env_name, path):
    """Materialize a GitHub Actions/local environment JSON secret with private permissions."""
    raw = os.getenv(env_name, "").strip()
    if not raw:
        return False
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"{env_name} must contain valid JSON.") from exc
    if not isinstance(value, dict):
        raise RuntimeError(f"{env_name} must contain a JSON object.")
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    try:
        temp.chmod(0o600)
    except OSError:
        pass
    temp.replace(path)
    try:
        path.chmod(0o600)
    except OSError:
        pass
    return True


def _materialize_youtube_credentials():
    """Bridge the workflow's documented JSON secrets to the token files used by the API client."""
    _write_secret_json_from_env("YOUTUBE_TOKEN_JSON", TOKEN_FILE)
    _write_secret_json_from_env(
        "YOUTUBE_OAUTH_CLIENT_JSON", ROOT / "credentials" / "youtube_oauth.json"
    )


def _token(force_refresh=False):
    _materialize_youtube_credentials()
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
        raise RuntimeError("YOUTUBE_TOKEN_JSON.refresh_token is missing or the access token is expired; re-authorize the intended channel with offline access and update the YOUTUBE_TOKEN_JSON GitHub secret. YOUTUBE_OAUTH_CLIENT_JSON must remain the OAuth client credentials JSON.")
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



def search_public_channels(query, department="youtube_analyst", limit=10, region_code=None):
    """Discover public YouTube channel candidates for human-reviewed creator collaborations.

    Uses the authenticated channel_read permission. It never sends invitations,
    comments or messages. The search.list method has a 100-call daily bucket and each call costs 1 quota unit;
    callers should keep the daily search count small.
    """
    perms = _department_permissions(department)
    if "channel_read" not in perms.get("read", []):
        raise YouTubePermissionError("This department is not allowed to discover YouTube channels.")
    query = str(query or "").strip()
    if not query or len(query) > 100:
        raise ValueError("query must contain 1–100 characters.")
    limit = max(1, min(int(limit), 25))
    if region_code and not re.fullmatch(r"[A-Z]{2}", str(region_code)):
        raise ValueError("region_code must be a two-letter uppercase country code.")

    params = {
        "part": "snippet",
        "type": "channel",
        "q": query,
        "order": "relevance",
        "maxResults": limit,
    }
    if region_code:
        params["regionCode"] = region_code
    search = _request("GET", "search", params)
    items = search.get("items", [])
    channel_ids = list(dict.fromkeys(
        item.get("id", {}).get("channelId")
        for item in items
        if item.get("id", {}).get("channelId")
    ))
    if not channel_ids:
        return {"query": query, "candidates": []}

    details = _request("GET", "channels", {
        "part": "snippet,statistics,status",
        "id": channel_ids,
    })
    by_id = {item.get("id"): item for item in details.get("items", [])}
    candidates = []
    for item in items:
        snippet = item.get("snippet", {})
        channel_id = item.get("id", {}).get("channelId")
        channel = by_id.get(channel_id, {})
        channel_snippet = channel.get("snippet", snippet)
        stats = channel.get("statistics", {})
        status = channel.get("status", {})
        custom_url = channel_snippet.get("customUrl")
        candidates.append({
            "channel_id": channel_id,
            "title": channel_snippet.get("title") or snippet.get("title"),
            "description": channel_snippet.get("description") or snippet.get("description"),
            "custom_url": custom_url,
            "url": (
                "https://www.youtube.com/" + custom_url
                if custom_url else "https://www.youtube.com/channel/" + str(channel_id)
            ),
            "country": channel_snippet.get("country"),
            "published_at": channel_snippet.get("publishedAt"),
            "subscriber_count": stats.get("subscriberCount"),
            "hidden_subscriber_count": stats.get("hiddenSubscriberCount"),
            "view_count": stats.get("viewCount"),
            "video_count": stats.get("videoCount"),
            "channel_made_for_kids": status.get("madeForKids"),
            "search_query": query,
            "source": "YouTube Data API search.list + channels.list",
        })
    return {"query": query, "candidates": candidates}



def channel_summary(department="youtube_account_manager"):
    perms = _department_permissions(department)
    if "channel_read" not in perms.get("read", []):
        raise YouTubePermissionError("This department is not allowed to read channel data.")
    result = _request("GET", "channels", {"part": "snippet,statistics,contentDetails,status", "mine": "true"})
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




def video_release_details(video_id, department="youtube_account_manager"):
    """Read public release status and Made-for-Kids designation for one known video."""
    perms = _department_permissions(department)
    if "channel_read" not in perms.get("read", []):
        raise YouTubePermissionError("This department is not allowed to read video release details.")
    if not isinstance(video_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{6,20}", video_id):
        raise ValueError("A valid YouTube video ID is required.")
    result = _request("GET", "videos", {
        "part": "snippet,status,statistics",
        "id": video_id,
    })
    items = result.get("items", [])
    if not items:
        return None
    item = items[0]
    snippet = item.get("snippet", {})
    status = item.get("status", {})
    statistics = item.get("statistics", {})
    return {
        "video_id": item.get("id"),
        "title": snippet.get("title"),
        "description": snippet.get("description", ""),
        "published_at": snippet.get("publishedAt"),
        "privacy_status": status.get("privacyStatus"),
        "made_for_kids": status.get("madeForKids"),
        "self_declared_made_for_kids": status.get("selfDeclaredMadeForKids"),
        "view_count": statistics.get("viewCount"),
        "url": "https://www.youtube.com/watch?v=" + item.get("id", ""),
    }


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

def analytics_report(department="youtube_analyst", start_date=None, end_date=None,
                     dimensions=None, metrics=None, filters=None, sort=None,
                     max_results=None):
    """Query YouTube Analytics with optional dimensions, filters and token refresh."""
    perms = _department_permissions(department)
    if "analytics_read" not in perms.get("read", []):
        raise YouTubePermissionError("This department is not allowed to read analytics.")
    if not start_date or not end_date:
        raise ValueError("Provide start_date and end_date (YYYY-MM-DD).")
    params = {
        "ids": "channel==MINE",
        "startDate": start_date,
        "endDate": end_date,
        "metrics": metrics or (
            "views,estimatedMinutesWatched,averageViewDuration,"
            "subscribersGained,subscribersLost,likes,shares,comments"
        ),
    }
    if dimensions:
        params["dimensions"] = dimensions
    if filters:
        params["filters"] = filters
    if sort:
        params["sort"] = sort
    if max_results is not None:
        params["maxResults"] = int(max_results)
    url = "https://youtubeanalytics.googleapis.com/v2/reports?" + urllib.parse.urlencode(params)
    try:
        with _open_with_refresh(url, None, "GET", {"Accept": "application/json"}, 30) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:1200]
        raise RuntimeError(f"YouTube Analytics API {exc.code}: {detail}") from exc



def analytics_consistency_check(report):
    """Flag major arithmetic disagreement between views, watch time and average duration."""
    headers = [item.get("name") for item in report.get("columnHeaders", [])]
    rows = report.get("rows") or []
    if not rows:
        return {"status": "unavailable", "reason": "No period-summary row."}
    values = dict(zip(headers, rows[0]))
    try:
        views = float(values["views"])
        watch_minutes = float(values["estimatedMinutesWatched"])
        average_seconds = float(values["averageViewDuration"])
    except (KeyError, TypeError, ValueError):
        return {
            "status": "unavailable",
            "reason": "The report omitted views, estimatedMinutesWatched or averageViewDuration.",
        }
    if views <= 0 or average_seconds <= 0:
        return {"status": "not_applicable", "views": views}
    expected_minutes = views * average_seconds / 60.0
    variance = abs(watch_minutes - expected_minutes) / max(expected_minutes, 0.001)
    return {
        "status": "consistent" if variance <= 0.25 else "inconsistent",
        "views": views,
        "reported_watch_minutes": watch_minutes,
        "expected_watch_minutes_from_average_duration": round(expected_minutes, 2),
        "relative_variance": round(variance, 4),
        "reason": (
            "Reported watch time differs from views × average view duration by more than 25%; "
            "flag this period for verification before using it to rank experiments."
            if variance > 0.25 else
            "Views, average duration and watch time are within a 25% arithmetic tolerance."
        ),
    }


def growth_analytics_bundle(department="youtube_analyst", start_date=None, end_date=None):
    """Return separate summary, daily uniques, subscription split and traffic reports.

    Daily uniques are per-day estimates. Do not add these rows to approximate
    a period-wide distinct-viewer total. Use Studio's period figure when available.
    """
    period_summary = analytics_report(
        department, start_date, end_date,
        metrics=(
            "views,estimatedMinutesWatched,averageViewDuration,"
            "averageViewPercentage,subscribersGained,subscribersLost,"
            "likes,shares,comments"
        ),
    )
    # YouTube Analytics API does not expose a queryable unique-viewers metric.
    # Keep daily views, and explicitly mark unique viewers unavailable rather than failing
    # the entire analytics bundle with the unsupported "uniques" metric.
    daily_views = analytics_report(
        department, start_date, end_date,
        dimensions="day", metrics="views",
    )
    audience_split = analytics_report(
        department, start_date, end_date,
        dimensions="subscribedStatus",
        metrics="views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage",
    )
    traffic_sources = analytics_report(
        department, start_date, end_date,
        dimensions="insightTrafficSourceType",
        metrics="views,estimatedMinutesWatched",
        sort="-views", max_results=25,
    )
    external_referrers = analytics_report(
        department, start_date, end_date,
        dimensions="insightTrafficSourceDetail",
        metrics="views,estimatedMinutesWatched",
        filters="insightTrafficSourceType==EXT_URL",
        sort="-views", max_results=25,
    )
    content_type_split = analytics_report(
        department, start_date, end_date,
        dimensions="creatorContentType",
        metrics="views,engagedViews,estimatedMinutesWatched,averageViewDuration",
        sort="-views", max_results=25,
    )
    return {
        "period_summary": period_summary,
        "consistency_check": analytics_consistency_check(period_summary),
        "daily_views": daily_views,
        "daily_unique_viewers": {
            "status": "unavailable_via_youtube_analytics_api",
            "reason": "Unique viewers is shown in YouTube Studio but is not a supported reports.query metric. Do not substitute daily views.",
        },
        "subscribed_status": audience_split,
        "traffic_sources": traffic_sources,
        "external_referrers": external_referrers,
        "content_type_split": content_type_split,
        "channel_reach": channel_reach_report(department, start_date, end_date),
        "metric_notes": {
            "unique_viewers": (
                "Unavailable from the YouTube Analytics reports.query metrics used here; retrieve from YouTube Studio. Do not sum daily unique viewers into a period unique-viewer total, and do not infer unique viewers from daily views."
            ),
            "impressions_ctr": (
                "Read from channel_reach_basic_a1 only when an existing YouTube Reporting API job "
                "returns report rows; otherwise mark unavailable."
            ),
            "retention": (
                "Use video_retention_report per video; average view duration is not a retention curve."
            ),
        },
    }


def video_retention_report(video_id, department="youtube_analyst",
                           start_date=None, end_date=None):
    """Retrieve audience-retention points for one video."""
    if not isinstance(video_id, str) or not video_id.strip():
        raise ValueError("A valid video_id is required.")
    if not start_date or not end_date:
        raise ValueError("Provide start_date and end_date (YYYY-MM-DD).")
    perms = _department_permissions(department)
    if "analytics_read" not in perms.get("read", []):
        raise YouTubePermissionError("This department is not allowed to read analytics.")
    params = {
        "ids": "channel==MINE",
        "startDate": start_date,
        "endDate": end_date,
        "dimensions": "elapsedVideoTimeRatio",
        "metrics": "audienceWatchRatio,relativeRetentionPerformance",
        "filters": "video==" + video_id,
    }
    url = "https://youtubeanalytics.googleapis.com/v2/reports?" + urllib.parse.urlencode(params)
    try:
        with _open_with_refresh(url, None, "GET", {"Accept": "application/json"}, 30) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:1200]
        raise RuntimeError(f"YouTube retention API {exc.code}: {detail}") from exc



def channel_reach_report(department="youtube_analyst", start_date=None, end_date=None):
    """Read an existing YouTube Reporting API Reach job; never creates or deletes jobs."""
    perms = _department_permissions(department)
    if "analytics_read" not in perms.get("read", []):
        raise YouTubePermissionError("This department is not allowed to read analytics.")
    if not start_date or not end_date:
        raise ValueError("Provide start_date and end_date (YYYY-MM-DD).")

    base = "https://youtubereporting.googleapis.com/v1"
    try:
        auth = {"Authorization": "Bearer " + _token(), "Accept": "application/json"}
    except Exception as exc:
        return {
            "status": "blocked",
            "report_type_id": "channel_reach_basic_a1",
            "rows": [],
            "message": f"{type(exc).__name__}: {str(exc)[:500]}",
        }

    def get_json(url):
        req = urllib.request.Request(url, headers=auth)
        with urllib.request.urlopen(req, timeout=45) as response:
            return json.loads(response.read().decode("utf-8"))

    try:
        jobs = get_json(base + "/jobs?pageSize=100").get("jobs", [])
        reach_jobs = [
            job for job in jobs
            if job.get("reportTypeId") == "channel_reach_basic_a1"
        ]
        if not reach_jobs:
            return {
                "status": "job_not_configured",
                "report_type_id": "channel_reach_basic_a1",
                "rows": [],
                "message": (
                    "Create the channel_reach_basic_a1 reporting job in YouTube Studio/API "
                    "once; this worker will only read existing jobs and reports."
                ),
            }

        start_at = datetime.strptime(start_date, "%Y-%m-%d").replace(
            tzinfo=timezone.utc
        ).isoformat().replace("+00:00", "Z")
        end_at = (
            datetime.strptime(end_date, "%Y-%m-%d") + timedelta(days=1)
        ).replace(tzinfo=timezone.utc).isoformat().replace("+00:00", "Z")

        rows = []
        report_meta = []
        for job in reach_jobs:
            query = urllib.parse.urlencode({
                "pageSize": 100,
                "startTimeAtOrAfter": start_at,
                "startTimeBefore": end_at,
            })
            url = base + "/jobs/" + urllib.parse.quote(job["id"], safe="") + "/reports?" + query
            reports = get_json(url).get("reports", [])
            for report in reports:
                download_url = report.get("downloadUrl")
                if not download_url:
                    continue
                request = urllib.request.Request(
                    download_url,
                    headers={
                        "Authorization": "Bearer " + _token(),
                        "Accept-Encoding": "gzip",
                    },
                )
                with urllib.request.urlopen(request, timeout=90) as response:
                    raw = response.read()
                if raw.startswith(b"\x1f\x8b"):
                    raw = gzip.decompress(raw)
                reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
                rows.extend(list(reader))
                report_meta.append({
                    "job_id": job.get("id"),
                    "report_id": report.get("id"),
                    "start_time": report.get("startTime"),
                    "end_time": report.get("endTime"),
                })

        return {
            "status": "ready" if rows else "waiting_for_data",
            "report_type_id": "channel_reach_basic_a1",
            "reports": report_meta,
            "rows": rows,
        }
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError,
            json.JSONDecodeError, OSError, KeyError, ValueError, RuntimeError) as exc:
        return {
            "status": "blocked",
            "report_type_id": "channel_reach_basic_a1",
            "rows": [],
            "message": f"{type(exc).__name__}: {str(exc)[:500]}",
        }


def _require_write(department, scope_key, approval, action):
    perms = _department_permissions(department)
    if scope_key not in perms.get("write", []):
        raise YouTubePermissionError(f"{department} lacks write permission for {action}.")
    if approval is not True:
        raise YouTubePermissionError(
            f"Human approval required before {action}; pass approved=True only "
            "after the user approves this exact action and its details."
        )


def verify_upload_channel():
    """Fail closed unless OAuth is bound to the explicitly configured target channel."""
    expected_channel_id = os.getenv("YOUTUBE_CHANNEL_ID", "").strip()
    if not expected_channel_id:
        raise RuntimeError(
            "YOUTUBE_CHANNEL_ID is missing. Set it as a GitHub Actions secret so AION "
            "can verify the authorized OAuth account is your intended channel before upload."
        )
    result = _request("GET", "channels", {
        "part": "id,snippet",
        "mine": "true",
    })
    items = result.get("items", [])
    match = next(
        (item for item in items if item.get("id") == expected_channel_id),
        None,
    )
    if match is None:
        actual = [str(item.get("id", "")) for item in items if item.get("id")]
        raise RuntimeError(
            "YouTube OAuth account does not match YOUTUBE_CHANNEL_ID. "
            f"Expected {expected_channel_id}; authorized channel IDs: {actual or 'none'}."
        )
    return {
        "channel_id": expected_channel_id,
        "channel_title": match.get("snippet", {}).get("title", ""),
    }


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

    verified_channel = verify_upload_channel()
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
                        result = json.loads(raw) if raw else {}
                        if isinstance(result, dict):
                            result["verified_channel"] = verified_channel
                        return result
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


def youtube_post_upload_status(video_id, department="youtube_account_manager"):
    """Read actual YouTube processing/upload state; standard Data API does not expose Content ID claims."""
    if not isinstance(video_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{6,20}", video_id):
        raise ValueError("A valid YouTube video ID is required.")
    perms = _department_permissions(department)
    if "channel_read" not in perms.get("read", []):
        raise YouTubePermissionError(
            f"{department} is not allowed to read YouTube video processing status."
        )
    result = _request("GET", "videos", {
        "part": "status,processingDetails,snippet,contentDetails",
        "id": video_id,
    })
    items = result.get("items", [])
    if not items or items[0].get("id") != video_id:
        return {
            "video_id": video_id,
            "readback_status": "VIDEO_NOT_RETURNED",
            "content_id_claim_status": "NOT_EXPOSED_BY_STANDARD_YOUTUBE_DATA_API",
            "claim_check_required_in_studio": True,
        }
    item = items[0]
    status = item.get("status", {})
    processing = item.get("processingDetails", {})
    return {
        "video_id": video_id,
        "readback_status": "READ_BACK",
        "upload_status": status.get("uploadStatus"),
        "privacy_status": status.get("privacyStatus"),
        "blocked_regions": item.get("contentDetails", {}).get("regionRestriction", {}).get("blocked", []),
        "region_restriction": item.get("contentDetails", {}).get("regionRestriction", {}),
        "failure_reason": status.get("failureReason"),
        "rejection_reason": status.get("rejectionReason"),
        "processing_status": processing.get("processingStatus"),
        "processing_failure_reason": processing.get("processingFailureReason"),
        "processing_issues": processing.get("processingIssues", []),
        "content_id_claim_status": "NOT_EXPOSED_BY_STANDARD_YOUTUBE_DATA_API",
        "claim_check_required_in_studio": True,
        "claim_check_note": (
            "No claim/no-claim conclusion can be drawn from these fields. "
            "Account Manager must inspect actual YouTube Studio evidence after processing."
        ),
        "checked_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
    }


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
                          title, description, category_id, tags,
                          music_asset_paths=None):
    """Set the hash-approved thumbnail after all four release reviews pass."""
    perms = _department_permissions("youtube_publisher")
    if "video_upload" not in perms.get("write", []):
        raise YouTubePermissionError("Publisher lacks video upload permission for thumbnail.")
    if music_asset_paths is not None:
        from modules.departments.metadata_workflow import validate_music_release_approval
        validate_music_release_approval(
            approval, music_asset_paths, title, description, category_id, tags
        )
        approved_thumbnail = Path(music_asset_paths["thumbnail"]).resolve()
        if approved_thumbnail != Path(thumbnail_path).resolve():
            raise ValueError("Thumbnail upload path does not match the independently approved music package.")
    else:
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

