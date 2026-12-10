"""Hourly KoalaTV supervisor: report channel metrics and audit the current Episode 5 task queue."""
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
    """Retired legacy daily episode-slot publishing; only the owner-approved Episode 5 task remains."""
    return {
        "status": "disabled_by_owner",
        "reason": "Legacy daily E1/E2 slot production and publishing have been retired.",
    }


def _dispatch_worker(reason, now, task_ids=None):
    repo = os.getenv("GITHUB_REPOSITORY", "")
    token = os.getenv("GITHUB_TOKEN", "")
    if not repo or not token:
        return {"status": "blocked", "reason": "GITHUB_REPOSITORY or GITHUB_TOKEN unavailable"}
    if not (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or os.getenv("GROQ_API_KEY")):
        return {"status": "blocked_missing_free_worker_key", "reason": "GEMINI_API_KEY or GROQ_API_KEY is not configured; paid fallback is disabled"}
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
    payload = {"ref": "main"}
    if task_ids:
        payload["inputs"] = {"task_ids": ",".join(str(x) for x in task_ids)}
    body = json.dumps(payload).encode()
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

COLLAB_CANDIDATES = ROOT / "promotion" / "youtube_collab_candidates.json"


def _refresh_creator_candidates(now):
    """Search a capped daily sample of public channels; never send invitations."""
    # The import inside main() is local to main; import here so this helper can resolve it.
    from modules.departments.youtube_ops import search_public_channels
    state = _read_json(STATE, {})
    previous = state.get("last_creator_candidate_search")
    if previous:
        try:
            last = datetime.fromisoformat(str(previous).replace("Z", "+00:00"))
            if last.tzinfo is None:
                last = last.replace(tzinfo=TZ)
            if now - last.astimezone(TZ) < timedelta(hours=20):
                return _read_json(COLLAB_CANDIDATES, {
                    "status": "not_yet_refreshed",
                    "candidate_count": 0,
                    "candidates": [],
                })
        except ValueError:
            pass

    queries = (
        "original family animation",
        "independent children's animation",
        "family friendly cartoon creator",
    )
    candidates = []
    seen = set()
    errors = []
    for query in queries:
        try:
            response = search_public_channels(
                query, department="youtube_account_manager", limit=10
            )
            for item in response.get("candidates", []):
                channel_id = item.get("channel_id")
                if not channel_id or channel_id in seen:
                    continue
                seen.add(channel_id)
                item["retrieved_at"] = now.isoformat()
                item["candidate_status"] = "uncontacted_not_invited"
                candidates.append(item)
        except Exception as exc:
            errors.append(f"{query}: {type(exc).__name__}: {str(exc)[:250]}")

    result = {
        "checked_at": now.isoformat(),
        "queries": list(queries),
        "status": "ready" if candidates else "blocked" if errors else "no_results",
        "candidate_count": len(candidates),
        "candidates": candidates,
        "errors": errors,
        "note": (
            "Public YouTube channels are discovery candidates only. No invitations or messages were sent. "
            "The Growth Agent must check content quality, adult-audience fit, Made-for-Kids designation, "
            "recent activity, and a public business contact before preparing an invitation."
        ),
    }
    COLLAB_CANDIDATES.parent.mkdir(parents=True, exist_ok=True)
    COLLAB_CANDIDATES.write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    # Persist the attempt timestamp even if zero candidates were returned, limiting quota use to once/day.
    state["last_creator_candidate_search"] = now.isoformat()
    OUT.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    return result




def main():
    now = datetime.now(TZ)
    REPORTS.mkdir(parents=True, exist_ok=True)
    tasks = _read_json(ROOT / "data" / "tasks.json", [])
    scope = _read_json(ROOT / "data" / "active_task_scope.json", {})
    if not isinstance(scope, dict) or "pause_all_other_departments" not in scope:
        raise RuntimeError("Canonical active task scope is unavailable; hourly supervisor actions are disabled.")
    allowed_task_ids = {str(value) for value in scope.get("allowed_task_ids", [])}
    strict_music_focus = scope.get("pause_all_other_departments") is True
    lines = [
        "# KoalaTV Hourly Supervisor Audit",
        "",
        f"- Checked: {now.isoformat()}",
        "- Timezone: Asia/Manila",
        (
            "- Owner focus: strict task-ID allowlist " + ", ".join(sorted(allowed_task_ids)) + "; animation, growth campaigns, creator discovery and unrelated work are paused."
            if strict_music_focus else
            "- Owner focus: canonical active task scope governs dispatch and reporting."
        ),
        (
            "- Account Manager activity is limited to KoalaTV Top 10 release verification."
            if strict_music_focus else
            "- Account Manager may perform owner-authorized channel management and growth reporting."
        ),
        "",
    ]
    week_key = f"{now.isocalendar().year}-W{now.isocalendar().week:02d}"
    task4 = next((t for t in tasks if str(t.get("id")) == "4"), None)
    if strict_music_focus:
        weekly_tasks = [
            {"id": task.get("id"), "department": task.get("department"),
             "status": task.get("status"), "assignment_key": task.get("assignment_key")}
            for task in tasks if str(task.get("id")) in allowed_task_ids
        ]
    else:
        weekly_tasks = [
            {"id": t.get("id"), "department": t.get("department"), "status": t.get("status"), "assignment_key": t.get("assignment_key")}
            for t in tasks if t.get("week_key") == week_key and t.get("schedule") == "weekly"
        ]
    pending_weekly = [t for t in weekly_tasks if t.get("status") == "pending"]
    task4_pending = bool(task4 and "4" in allowed_task_ids and task4.get("status") == "pending")
    lines += ["## Weekly department assignment audit", "",
              f"- ISO week: {week_key}",
              f"- Assigned tasks: {len(weekly_tasks)}",
              f"- Still pending: {len(pending_weekly)}"]
    for task in weekly_tasks:
        lines.append(f"- Task #{task.get('id')} ({task.get('department')}): {task.get('status')}")
    worker_recovery = None
    if pending_weekly or task4_pending:
        try:
            reason = "priority KoalaTV music production Task 4 pending" if task4_pending else "pending weekly department tasks"
            worker_recovery = _dispatch_worker(reason, now, task_ids=["4"] if task4_pending else None)
        except Exception as exc:
            worker_recovery = {"status": "dispatch_failed", "error": f"{type(exc).__name__}: {str(exc)[:500]}"}
        lines.append(f"- Worker recovery: {json.dumps(worker_recovery, ensure_ascii=False)}")
    else:
        lines.append("- No pending weekly assignments or priority Task 4 recovery needed.")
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
            channel_summary, recent_uploads, verify_public_video,
            growth_analytics_bundle, video_retention_report, video_release_details,
            search_public_channels,
        )
        try:
            channel_items = channel_summary("youtube_account_manager")
            if not channel_items:
                raise RuntimeError("YouTube OAuth succeeded but the authorized channel returned no channel record.")
        except Exception as exc:
            detail = f"{type(exc).__name__}: {str(exc)[:900]}"
            invalid_grant = "invalid_grant" in detail.casefold() or "token has been expired or revoked" in detail.casefold()
            status = "blocked_youtube_reauthorization_required" if invalid_grant else "blocked_youtube_api"
            lines += [
                "## YouTube account baseline — BLOCKED",
                "",
                f"- Status: {status}",
                f"- Evidence: {detail}",
                (
                    "- The stored YouTube refresh token was rejected. The channel owner must complete a fresh OAuth authorization with offline access; AION cannot repair a revoked refresh token in code."
                    if invalid_grant else
                    "- The authenticated YouTube channel read failed. No channel metrics or release verification are being reported as successful."
                ),
                "- No YouTube upload, deletion, privacy change or copyright dispute was attempted by this read-only baseline.",
                "",
            ]
            result = {
                "checked_at": now.isoformat(),
                "status": status,
                "error": detail,
                "weekly_assignments": weekly_tasks,
                "worker_recovery": worker_recovery,
            }
            report_path = REPORTS / "koalatv_hourly_supervisor_latest.md"
            report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            print(json.dumps(result, indent=2, ensure_ascii=False))
            print(f"Supervisor report saved: {report_path.relative_to(ROOT)}")
            return 2
        channel = channel_items[0]
        stats = channel.get("statistics", {})
        snippet = channel.get("snippet", {})
        creator_candidates = (
            {"status": "disabled_by_owner_scope", "candidate_count": 0, "candidates": [], "errors": []}
            if strict_music_focus else _refresh_creator_candidates(now)
        )
        if strict_music_focus:
            lines += [
                "",
                "## Creator discovery and collaboration (paused)",
                "",
                "- Status: disabled_by_owner_scope",
                "- No public creator searches, collaboration candidate collection or outreach preparation was performed.",
            ]
        else:
            lines += [
                "",
                "## Public Creator Collaboration Candidate Search",
                "",
                f"- Status: {creator_candidates.get('status', 'unavailable')}",
                f"- Candidate channels found: {creator_candidates.get('candidate_count', 0)}",
                "- Source: authenticated YouTube Data API; no invitations or messages sent.",
            ]
        for candidate in (creator_candidates.get("candidates", [])[:15] if not strict_music_focus else []):
            lines.append(
                f"- {candidate.get('title')} | {candidate.get('url')} | "
                f"Subscribers: {candidate.get('subscriber_count', 'hidden/unavailable')} | "
                f"Made for Kids: {candidate.get('channel_made_for_kids', 'UNAVAILABLE')} | "
                f"Videos: {candidate.get('video_count', 'UNAVAILABLE')}"
            )
        for error in (creator_candidates.get("errors", []) if not strict_music_focus else []):
            lines.append(f"- Search warning: {error}")

        # Start the 30-day view campaign at the first verified channel snapshot.
        # Use a lifetime-view counter delta only after preserving its starting value.
        state = _read_json(STATE, {})
        campaign_state = state.get("campaign_30d", {})
        current_lifetime = stats.get("viewCount")
        campaign_progress = None
        if current_lifetime is not None and not strict_music_focus:
            try:
                current_lifetime_int = int(current_lifetime)
                if not campaign_state.get("baseline_lifetime_views") and campaign_state.get("baseline_lifetime_views") != 0:
                    campaign_state = {
                        "started_at": now.isoformat(),
                        "baseline_lifetime_views": current_lifetime_int,
                        "target_views": 15000,
                        "duration_days": 30,
                    }
                    state["campaign_30d"] = campaign_state
                    OUT.mkdir(parents=True, exist_ok=True)
                    STATE.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
                baseline_lifetime = int(campaign_state.get("baseline_lifetime_views"))
                started_at = datetime.fromisoformat(campaign_state["started_at"])
                elapsed_days = max(0, (now.date() - started_at.astimezone(TZ).date()).days)
                days_remaining = max(0, int(campaign_state.get("duration_days", 30)) - elapsed_days)
                campaign_views = max(0, current_lifetime_int - baseline_lifetime)
                campaign_progress = {
                    "started_at": started_at.isoformat(),
                    "baseline_lifetime_views": baseline_lifetime,
                    "current_lifetime_views": current_lifetime_int,
                    "campaign_views_from_counter_delta": campaign_views,
                    "target_views": int(campaign_state.get("target_views", 15000)),
                    "elapsed_days": elapsed_days,
                    "days_remaining": days_remaining,
                    "required_daily_pace": (
                        max(0, int(campaign_state.get("target_views", 15000)) - campaign_views)
                        / days_remaining if days_remaining else None
                    ),
                }
            except (TypeError, ValueError, KeyError):
                campaign_progress = None
        uploads = recent_uploads("youtube_account_manager", 50)
        # Only pitch videos whose public visibility is verified from YouTube.
        public_promo_videos = []
        seen_promo_ids = set()
        for upload in (uploads[:20] if not strict_music_focus else []):
            video_id = upload.get("contentDetails", {}).get("videoId")
            if not video_id or video_id in seen_promo_ids:
                continue
            seen_promo_ids.add(video_id)
            try:
                details = video_release_details(video_id, "youtube_account_manager")
                if details and details.get("privacy_status") == "public":
                    public_promo_videos.append(details)
            except Exception as exc:
                lines.append(
                    f"- Promotion catalog: {video_id} could not be verified "
                    f"({type(exc).__name__}: {str(exc)[:180]})."
                )
        if not strict_music_focus:
            promotion_catalog = ROOT / "promotion" / "verified_public_videos.json"
            promotion_catalog.parent.mkdir(parents=True, exist_ok=True)
            promotion_catalog.write_text(
                json.dumps({
                    "checked_at": now.isoformat(),
                    "channel_title": snippet.get("title"),
                    "channel_made_for_kids": channel.get("status", {}).get("madeForKids"),
                    "videos": public_promo_videos,
                }, indent=2, ensure_ascii=False) + "\\n",
                encoding="utf-8",
            )
        # Do not reconstruct or dispatch retired daily episode-slot IDs.
        # The owner has explicitly retired all prior episode production/remediation work.
        missing = []
        verified = []

        lines += [
            "",
            "## 30-day genuine views campaign",
            "",
        ]
        if campaign_progress:
            lines += [
                f"- Campaign start: {campaign_progress['started_at']}",
                f"- Baseline lifetime view counter: {campaign_progress['baseline_lifetime_views']}",
                f"- Current lifetime view counter: {campaign_progress['current_lifetime_views']}",
                f"- Estimated campaign views from counter delta: {campaign_progress['campaign_views_from_counter_delta']}",
                f"- Target: {campaign_progress['target_views']:,} genuine views",
                f"- Elapsed days: {campaign_progress['elapsed_days']}; remaining days: {campaign_progress['days_remaining']}",
                f"- Remaining daily pace required: {campaign_progress['required_daily_pace']:.1f} views/day" if campaign_progress["required_daily_pace"] is not None else "- Remaining daily pace: campaign window ended",
                "- Note: campaign views are the change in the channel lifetime counter since the saved baseline; this is not a Studio campaign metric and can be affected by counter adjustments.",
            ]
        else:
            lines.append(
                "- 30-day growth campaign is paused by the active Top 10 owner scope."
                if strict_music_focus else
                "- Campaign baseline unavailable; the 30-day pace cannot be calculated until a verified lifetime-view counter is captured."
            )
        lines += [
            "## Verified channel baseline",
            "",
            f"- Channel: {snippet.get('title', 'Unknown')}",
            f"- Subscribers: {stats.get('subscriberCount', 'hidden/unavailable')}",
            f"- Lifetime channel views: {stats.get('viewCount', 'unavailable')}",
            f"- Public video count: {stats.get('videoCount', 'unavailable')}",
            f"- Recent uploads scanned: {len(uploads)}",
            "",
            "## Promotion-ready public video catalog",
            "",
            f"- Channel-level Made-for-Kids: {channel.get('status', {}).get('madeForKids', 'UNAVAILABLE')}",
            f"- Public videos verified for promotion: {len(public_promo_videos)}",
        ]
        for video in public_promo_videos[:10]:
            lines.append(
                f"- {video.get('title')} | {video.get('url')} | "
                f"Made-for-Kids: {video.get('made_for_kids', 'UNAVAILABLE')} | "
                f"Views: {video.get('view_count', 'UNAVAILABLE')}"
            )
        lines += [
            "",
            "## Animation queue policy",
            "",
            "- Legacy daily episode-slot schedule: RETIRED by owner.",
            "- Only the separately queued Episode 5 assignment remains active.",
            "",
        ]
        for item in verified:
            lines.append(f"- {item['episode_id']}: {item['url']}")
        # Campaign metrics remain separate from lifetime channel totals.
        analytics = None
        start = (now.date() - timedelta(days=7)).isoformat()
        end = (now.date() - timedelta(days=1)).isoformat()
        try:
            if strict_music_focus:
                raise RuntimeError("Growth analytics are disabled by the active Top 10 owner scope.")
            analytics = growth_analytics_bundle("youtube_analyst", start, end)
            lines += ["", "## Last 7 complete days of YouTube Analytics", "", f"- Period: {start} to {end}"]

            for section, heading in (
                ("period_summary", "Period summary"),
                ("daily_unique_viewers", "Daily unique viewers (do not sum these rows)"),
                ("subscribed_status", "Subscribed vs unsubscribed activity"),
                ("traffic_sources", "Traffic sources"),
                ("external_referrers", "External partner / website referrers"),
                ("content_type_split", "Shorts vs long-form vs other content types"),
            ):
                report = analytics.get(section, {})
                lines += ["", f"### {heading}"]
                headers = report.get("columnHeaders", [])
                rows = report.get("rows", []) or []
                if rows:
                    for row in rows:
                        lines.append("- " + ", ".join(f"{h.get('name')}: {v}" for h, v in zip(headers, row)))
                else:
                    lines.append("- No rows returned or metric unavailable for this period.")

            consistency = analytics.get("consistency_check", {})
            lines += [
                "",
                "### Analytics arithmetic sanity check",
                f"- Status: {consistency.get('status', 'unavailable')}",
                f"- Views: {consistency.get('views', 'UNAVAILABLE')}",
                f"- Reported watch minutes: {consistency.get('reported_watch_minutes', 'UNAVAILABLE')}",
                f"- Watch minutes implied by views × average duration: {consistency.get('expected_watch_minutes_from_average_duration', 'UNAVAILABLE')}",
                f"- Check: {consistency.get('reason', 'UNAVAILABLE')}",
            ]

            notes = analytics.get("metric_notes", {})
            lines += [
                "",
                "### Metric caveats",
                f"- Unique viewers: {notes.get('unique_viewers', 'UNAVAILABLE')}",
                f"- Impressions CTR: {notes.get('impressions_ctr', 'UNAVAILABLE')}",
                f"- Retention: {notes.get('retention', 'UNAVAILABLE')}",
            ]

            reach = analytics.get("channel_reach", {})
            lines += [
                "",
                "### Thumbnail reach and CTR (YouTube Reporting API)",
                f"- Status: {reach.get('status', 'unavailable')}",
            ]
            if reach.get("rows"):
                for row in reach["rows"][:30]:
                    lines.append(
                        "- " + ", ".join(
                            f"{key}: {row.get(key)}"
                            for key in (
                                "date", "video_id", "video_thumbnail_impressions",
                                "video_thumbnail_impressions_ctr"
                            )
                            if row.get(key) not in (None, "")
                        )
                    )
            else:
                lines.append(f"- {reach.get('message', 'No reach rows available; CTR remains unavailable.')}")

            lines += ["", "### Recent individual-video retention"]
            retention_candidates = [
                item.get("contentDetails", {}).get("videoId")
                for item in uploads[:3]
                if item.get("contentDetails", {}).get("videoId")
            ]
            if not retention_candidates:
                lines.append("- No recent video IDs available.")
            for video_id in retention_candidates:
                try:
                    retention = video_retention_report(video_id, "youtube_analyst", start, end)
                    rows = retention.get("rows", []) or []
                    headers = retention.get("columnHeaders", [])
                    lines.append(f"- {video_id}: " + (
                        "; ".join(
                            ", ".join(f"{h.get('name')}: {v}" for h, v in zip(headers, row))
                            for row in rows[:8]
                        ) if rows else "No retention rows returned."
                    ))
                except Exception as exc:
                    lines.append(f"- {video_id}: retention unavailable ({type(exc).__name__}: {str(exc)[:250]}).")
        except Exception as exc:
            if strict_music_focus:
                lines += [
                    "",
                    "## Growth analytics paused by owner scope",
                    "",
                    "- No audience-growth analytics, creator discovery, collaboration candidate or campaign work was performed.",
                ]
            else:
                lines += ["", "## Analytics access blocker", "", f"- {type(exc).__name__}: {str(exc)[:500]}"]

        if strict_music_focus:
            lines += [
                "",
                "## Account Manager actions",
                "",
                "- This supervisor performs read-only checks only; weekly Top 10 release QA and post-upload channel review remain attached to Task #4.",
                "- No subscriber-growth campaign, recommendations campaign, creator discovery, collaboration preparation or outreach is active.",
            ]
        else:
            lines += [
                "",
                "## Account Manager actions",
                "",
                "- Completed by this audit: read channel statistics, scan recent uploads, verify due releases, and retrieve analytics where authorized.",
                "- Primary objective: 15,000 genuine YouTube views in 30 days; views are the target, and unique viewers/subscribers/watch time/retention are separate supporting metrics.",
                "- Use the saved 30-day campaign counter delta and pace calculation above. Do not use lifetime views as campaign views or promise a growth rate.",
                "- Segment discovery by verified traffic sources and subscribedStatus; identify one acquisition opportunity and one retention issue from measured evidence.",
                "- Made-for-Kids restrictions apply: do not rely on video comments, cards, end screens or channel posts when the channel/video audience setting disables them.",
                "- Draft next-video requests and collaboration pitches for adult parents, educators and creators through verified public business contacts; drafts only, no messages sent.",
                "- Use the Creator Collaborations feature for up to 10 eligible collaborators when the channel/video and owner approval permit it. Use Shorts Related Video links to route a teaser to the public full episode where eligible.",
                "- Support requests must use official Help Community/Send feedback routes; do not invent a support email or send unsolicited mass email.",
            ]

        dispatch = None
        if missing:
            try:
                dispatch = _dispatch_production("missing scheduled episode(s): " + ", ".join(missing), now)
            except Exception as exc:
                dispatch = {"status": "dispatch_failed", "error": f"{type(exc).__name__}: {str(exc)[:500]}"}
            lines += ["", "## Automatic recovery", "", f"- {json.dumps(dispatch, ensure_ascii=False)}"]
        else:
            lines += ["", "## Automatic recovery", "", "- Legacy daily episode production is disabled; no episode workflow was dispatched."]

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
