"""Hourly KoalaTV supervisor: verify releases, report real channel metrics, and safely retry missed production."""
from __future__ import annotations
import json
import os
import sys
import urllib.request
import urllib.error
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
TZ = ZoneInfo("Asia/Manila")
OUT = ROOT / "production" / "koalatv"
LEDGER = OUT / "upload_ledger.json"
STATE = OUT / "supervisor_state.json"
REPORTS = ROOT / "reports"


def _read_json(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def _write_credentials():
    missing = [k for k in ("YOUTUBE_TOKEN_JSON", "YOUTUBE_OAUTH_CLIENT_JSON") if not os.getenv(k)]
    if missing:
        return missing
    folder = ROOT / "credentials"
    folder.mkdir(exist_ok=True)
    for filename, env_name in (
        ("youtube_token.json", "YOUTUBE_TOKEN_JSON"),
        ("youtube_oauth.json", "YOUTUBE_OAUTH_CLIENT_JSON"),
    ):
        path = folder / filename
        path.write_text(os.environ[env_name], encoding="utf-8")
        path.chmod(0o600)
    return []


def _dispatch_production(reason, now):
    repo = os.getenv("GITHUB_REPOSITORY", "")
    token = os.getenv("GITHUB_TOKEN", "")
    if not repo or not token:
        return {"status": "blocked", "reason": "GITHUB_REPOSITORY or GITHUB_TOKEN unavailable"}
    state = _read_json(STATE, {})
    last = state.get("last_dispatch")
    if last:
        try:
            previous = datetime.fromisoformat(last)
            if now - previous < timedelta(hours=3):
                return {"status": "cooldown", "last_dispatch": last}
        except ValueError:
            pass
    api = f"https://api.github.com/repos/{repo}/actions/workflows/koalatv-daily-production.yml/runs?per_page=10"
    req = urllib.request.Request(api, headers={
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    })
    with urllib.request.urlopen(req, timeout=30) as response:
        runs = json.loads(response.read().decode("utf-8")).get("workflow_runs", [])
    active = [r for r in runs if r.get("status") in {"queued", "in_progress"}]
    if active:
        return {"status": "already_running", "run_id": active[0].get("id")}
    url = f"https://api.github.com/repos/{repo}/actions/workflows/koalatv-daily-production.yml/dispatches"
    body = json.dumps({"ref": "main"}).encode()
    dispatch = urllib.request.Request(url, data=body, method="POST", headers={
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "Content-Type": "application/json",
        "X-GitHub-Api-Version": "2022-11-28",
    })
    with urllib.request.urlopen(dispatch, timeout=30) as response:
        if response.status not in (201, 204):
            raise RuntimeError(f"Production workflow dispatch returned HTTP {response.status}")
    state["last_dispatch"] = now.isoformat()
    state["last_reason"] = reason
    OUT.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    return {"status": "dispatched", "reason": reason, "at": now.isoformat()}



def _dispatch_worker(reason, now):
    repo = os.getenv("GITHUB_REPOSITORY", "")
    token = os.getenv("GITHUB_TOKEN", "")
    if not repo or not token:
        return {"status": "blocked", "reason": "GITHUB_REPOSITORY or GITHUB_TOKEN unavailable"}
    if not os.getenv("OPENROUTER_API_KEY"):
        return {"status": "blocked_missing_free_worker_key", "reason": "OPENROUTER_API_KEY is not configured; no paid fallback is allowed"}
    state = _read_json(STATE, {})
    last = state.get("last_worker_dispatch")
    if last:
        try:
            previous = datetime.fromisoformat(last)
            if now - previous < timedelta(hours=3):
                return {"status": "cooldown", "last_dispatch": last}
        except ValueError:
            pass
    api = f"https://api.github.com/repos/{repo}/actions/workflows/aion-cloud-worker.yml/runs?per_page=10"
    req = urllib.request.Request(api, headers={
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    })
    with urllib.request.urlopen(req, timeout=30) as response:
        runs = json.loads(response.read().decode("utf-8")).get("workflow_runs", [])
    active = [r for r in runs if r.get("status") in {"queued", "in_progress"}]
    if active:
        return {"status": "already_running", "run_id": active[0].get("id")}
    url = f"https://api.github.com/repos/{repo}/actions/workflows/aion-cloud-worker.yml/dispatches"
    body = json.dumps({"ref": "main"}).encode()
    dispatch = urllib.request.Request(url, data=body, method="POST", headers={
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "Content-Type": "application/json",
        "X-GitHub-Api-Version": "2022-11-28",
    })
    with urllib.request.urlopen(dispatch, timeout=30) as response:
        if response.status not in (201, 204):
            raise RuntimeError(f"AION worker dispatch returned HTTP {response.status}")
    state["last_worker_dispatch"] = now.isoformat()
    state["last_worker_reason"] = reason
    OUT.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    return {"status": "dispatched", "reason": reason, "at": now.isoformat()}

def _episode_id(day, slot):
    return f"{day.isoformat()}-E{slot}"


def _expected_renditions(slot):
    """Owner-mandated platform formats for each daily episode."""
    if slot == 1:
        return ("shorts",)
    if slot == 2:
        return ("long", "shorts")
    raise ValueError(f"Unsupported Koala episode slot: {slot}")


def _weekly_tasks(tasks, week_key):
    """Accept the canonical cadence field as well as legacy schedule labels."""
    return [
        task for task in tasks
        if task.get("week_key") == week_key
        and (
            str(task.get("cadence", "")).lower() == "weekly"
            or "weekly" in str(task.get("schedule", "")).lower()
        )
    ]


def _index_uploads_by_rendition(uploads):
    """Index marker-tagged uploads separately; legacy marker-only videos are long-form."""
    indexed = {}
    for item in uploads:
        snippet = item.get("snippet", {})
        description = snippet.get("description") or ""
        video_id = (
            item.get("contentDetails", {}).get("videoId")
            or snippet.get("resourceId", {}).get("videoId")
        )
        if not video_id:
            continue
        for slot in (1, 2):
            marker = f"[AION_EPISODE_ID:"
            # Extract only exact episode markers; avoid guessing from titles.
            start = description.find(marker)
            while start >= 0:
                end = description.find("]", start)
                if end < 0:
                    break
                episode_id = description[start + len(marker):end]
                if episode_id.endswith(f"-E{slot}"):
                    if "[AION_RENDITION:shorts]" in description:
                        rendition = "shorts"
                    elif "[AION_RENDITION:long]" in description:
                        rendition = "long"
                    else:
                        rendition = "long"
                    indexed.setdefault(episode_id, {}).setdefault(rendition, video_id)
                start = description.find(marker, end + 1)
    return indexed


def _resolve_rendition_video_id(entry, rendition, slot, uploaded):
    """Resolve a rendition ID without mistaking the legacy primary ID for Shorts."""
    rendition_entry = (entry.get("renditions") or {}).get(rendition) or {}
    if rendition_entry.get("video_id"):
        return rendition_entry["video_id"]
    primary = entry.get("primary_rendition")
    if primary == rendition:
        return entry.get("video_id")
    # Legacy single-video ledger entries are long-form only, never Shorts.
    if not primary and rendition == "long" and slot == 2:
        return entry.get("video_id")
    return (uploaded or {}).get(rendition)


def main():
    now = datetime.now(TZ)
    REPORTS.mkdir(parents=True, exist_ok=True)
    lines = [
        "# KoalaTV Hourly Supervisor Audit",
        "",
        f"- Checked: {now.isoformat()}",
        "- Timezone: Asia/Manila",
        "- Production target: two episodes daily (08:00 and 18:00)",
        "- Growth objective: genuine viewers, subscribers, likes, shares, watch time and returning audience",
        "- Audience segments: subscribed viewers and new/non-subscribed viewers where Analytics exposes them",
        "",
    ]
    tasks = _read_json(ROOT / "data" / "tasks.json", [])
    week_key = f"{now.isocalendar().year}-W{now.isocalendar().week:02d}"
    weekly_tasks = [
        {"id": t.get("id"), "department": t.get("department"), "status": t.get("status"), "assignment_key": t.get("assignment_key")}
        for t in _weekly_tasks(tasks, week_key)
    ]
    pending_weekly = [t for t in weekly_tasks if t.get("status") == "pending"]
    lines += ["## Weekly department assignment audit", "",
              f"- ISO week: {week_key}",
              f"- Assigned tasks: {len(weekly_tasks)}",
              f"- Still pending: {len(pending_weekly)}"]
    for task in weekly_tasks:
        lines.append(f"- Task #{task.get('id')} ({task.get('department')}): {task.get('status')}")
    worker_recovery = None
    if pending_weekly:
        try:
            worker_recovery = _dispatch_worker("pending weekly department tasks", now)
        except Exception as exc:
            worker_recovery = {"status": "dispatch_failed", "error": f"{type(exc).__name__}: {str(exc)[:500]}"}
        lines.append(f"- Worker recovery: {json.dumps(worker_recovery, ensure_ascii=False)}")
    else:
        lines.append("- No pending weekly assignments.")
    lines.append("")
    missing_secrets = _write_credentials()
    if missing_secrets:
        lines += [
            "## YouTube authorization blocker",
            "",
            "Missing GitHub Actions secrets: " + ", ".join(missing_secrets),
            "No YouTube API calls or production retry were attempted. Add the secrets privately; never paste them into a chat.",
            "",
        ]
        result = {"checked_at": now.isoformat(), "status": "blocked_missing_youtube_secrets", "missing_secrets": missing_secrets, "weekly_assignments": weekly_tasks, "worker_recovery": worker_recovery}
    else:
        from modules.departments.youtube_ops import (
            channel_summary, recent_uploads, verify_public_video, analytics_report,
            draft_video_suggestion_comment, list_video_comments,
        )
        channel_items = channel_summary("youtube_account_manager")
        if not channel_items:
            raise RuntimeError("YouTube OAuth succeeded but the authorized channel returned no channel record.")
        channel = channel_items[0]
        stats = channel.get("statistics", {})
        snippet = channel.get("snippet", {})
        uploads = recent_uploads("youtube_account_manager", 50)
        uploads_by_rendition = _index_uploads_by_rendition(uploads)

        ledger = _read_json(LEDGER, {"episodes": {}})
        ledger_eps = ledger.get("episodes", {})
        missing = []
        verified = []
        format_violations = []
        for back in range(7):
            day = now.date() - timedelta(days=back)
            for slot, hour in ((1, 8), (2, 18)):
                if now < datetime(day.year, day.month, day.day, hour, 0, tzinfo=TZ):
                    continue
                eid = _episode_id(day, slot)
                entry = ledger_eps.get(eid, {})
                uploaded = uploads_by_rendition.get(eid, {})
                if slot == 1:
                    unexpected_long = _resolve_rendition_video_id(entry, "long", slot, uploaded)
                    if unexpected_long:
                        format_violations.append(f"{eid}: unexpected long-form upload {unexpected_long}; Episode 1 must be Shorts only")
                for rendition in _expected_renditions(slot):
                    video_id = _resolve_rendition_video_id(entry, rendition, slot, uploaded)
                    if not video_id:
                        missing.append(f"{eid}:{rendition}")
                        continue
                    is_public = verify_public_video(video_id, require_made_for_kids=True)
                    if is_public:
                        verified.append({
                            "episode_id": eid, "rendition": rendition, "video_id": video_id,
                            "url": f"https://youtube.com/watch?v={video_id}",
                        })
                    else:
                        missing.append(f"{eid}:{rendition} (not public/Made for Kids verified)")

        lines += [
            "## Verified channel baseline",
            "",
            f"- Channel: {snippet.get('title', 'Unknown')}",
            f"- Subscribers: {stats.get('subscriberCount', 'hidden/unavailable')}",
            f"- Lifetime channel views: {stats.get('viewCount', 'unavailable')}",
            f"- Public video count: {stats.get('videoCount', 'unavailable')}",
            f"- Recent uploads scanned: {len(uploads)}",
            "",
            "## Release schedule audit",
            "",
            f"- Verified public/Made-for-Kids renditions: {len(verified)}",
            f"- Missing or unverified required renditions: {', '.join(missing) if missing else 'None'}",
            f"- Episode 1 format violations: {', '.join(format_violations) if format_violations else 'None detected'}",
            "",
        ]
        for item in verified:
            lines.append(f"- {item['episode_id']} ({item['rendition']}): {item['url']}")
        # Weekly assignment status is reported even when YouTube authorization is missing.
        analytics = None
        start = (now.date() - timedelta(days=7)).isoformat()
        end = (now.date() - timedelta(days=1)).isoformat()
        try:
            analytics = analytics_report("youtube_analyst", start, end)
            lines += ["", "## Last 7 complete days of YouTube Analytics", "", f"- Period: {start} to {end}"]
            headers = analytics.get("columnHeaders", [])
            for row in analytics.get("rows", []) or []:
                lines.append("- " + ", ".join(f"{h.get('name')}: {v}" for h, v in zip(headers, row)))
            if not analytics.get("rows"):
                lines.append("- Analytics returned no rows for this period.")
        except Exception as exc:
            lines += ["", "## Analytics access blocker", "", f"- {type(exc).__name__}: {str(exc)[:500]}"]

        lines += [
            "",
            "## Account Manager actions",
            "",
            "- Completed by this audit: read channel statistics, scan recent uploads, verify due releases, and retrieve analytics where authorized.",
            "- Main objective: increase genuine unique viewers, returning viewers, subscribers, likes, shares and watch time; measure actual results, never promise a guaranteed growth rate.",
            "- Segment content strategy for existing/subscribed viewers and new/non-subscribed audiences using available Analytics, search intent, retention and traffic-source evidence. We cannot force YouTube to recommend a video.",
            "- Track views, watch time, average view duration, subscriber gains/losses, likes, shares, comments and traffic sources; report missing metrics instead of inventing them.",
            "- Draft next-video suggestion requests for each verified upload. Draft-only Community posts, support requests and collaboration messages; public comments and outreach are not sent automatically.",
            "- Support route: new/small channels should use YouTube Help Community, Send feedback or @TeamYouTube; Creator Support chat is eligibility-limited. Use the YouTube API Issue Tracker only for API-specific technical issues. No unsolicited mass email or invented support address.",
        ]
        for item in verified:
            lines.append(f"- Suggestion draft for {item['episode_id']}: {draft_video_suggestion_comment(item['episode_id'])}")
        if uploads:
            lines += ["", "## Comment-care audit", ""]
            for item in uploads[:3]:
                video_id = item.get("contentDetails", {}).get("videoId")
                if not video_id:
                    continue
                try:
                    comments = list_video_comments(video_id, "youtube_account_manager", 30)
                    lines.append(f"- {video_id}: read {len(comments)} recent top-level comments; no moderation action taken.")
                except Exception as exc:
                    lines.append(f"- {video_id}: comment read unavailable ({type(exc).__name__}).")

        dispatch = None
        if missing:
            try:
                dispatch = _dispatch_production("missing scheduled episode(s): " + ", ".join(missing), now)
            except Exception as exc:
                dispatch = {"status": "dispatch_failed", "error": f"{type(exc).__name__}: {str(exc)[:500]}"}
            lines += ["", "## Automatic recovery", "", f"- {json.dumps(dispatch, ensure_ascii=False)}"]
        else:
            lines += ["", "## Automatic recovery", "", "- No missing scheduled episodes; no retry was dispatched."]

        result = {
            "checked_at": now.isoformat(),
            "channel": snippet.get("title"),
            "subscriber_count": stats.get("subscriberCount"),
            "lifetime_views": stats.get("viewCount"),
            "public_video_count": stats.get("videoCount"),
            "verified_episodes": verified,
            "missing_episodes": missing,
            "analytics_period": [start, end],
            "production_recovery": dispatch,
            "weekly_assignments": weekly_tasks,
            "worker_recovery": worker_recovery,
        }

    report_path = REPORTS / "koalatv_hourly_supervisor_latest.md"
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, ensure_ascii=False))
    print(f"Supervisor report saved: {report_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
