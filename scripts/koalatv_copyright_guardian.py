#!/usr/bin/env python3
from __future__ import annotations
"""Read-only KoalaTV copyright monitoring; writes local reports/fix plans only."""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
BASE = ROOT / "production" / "music_lyric_videos"
LEDGER = BASE / "upload_ledger.json"
REPORTS = ROOT / "reports"
LATEST = REPORTS / "copyright_guardian_latest.json"
FIX_PLAN = REPORTS / "copyright_fix_plan.json"

def read_json(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default

def video_id_from_event(event):
    value = event.get("video_id") or (event.get("upload_receipt") or {}).get("id")
    return str(value).strip() if value else ""

def fix_recommendation(reason):
    text = reason.casefold()
    if "strike" in text:
        action = "Open YouTube Studio > Copyright immediately; review the strike notice, deadlines and exact material. Consider counter-notification only if the owner has a good-faith legal basis; obtain qualified legal advice where appropriate."
        risk = "CRITICAL: deadlines and legal consequences may apply."
    elif "region" in text or "blocked" in text:
        action = "Open the video's Studio Copyright details and inspect the exact blocked territories and claimed segment. Verify territorial rights; consider replacing/removing the affected audio segment or accepting the territorial restriction."
        risk = "High: availability and monetization may be limited by territory."
    elif "rejection" in text or "rejected" in text or "failed" in text:
        action = "Open Studio video details and read the exact rejection/failure reason. Compare it with source, master and composition evidence. Correct the underlying asset/metadata issue; if the reason is a copyright restriction, replace the affected audio only after owner review."
        risk = "High: the upload may not be available."
    elif "deleted" in text or "missing" in text:
        action = "Check Studio > Content and Studio > Copyright for removal/takedown details. Preserve notices and deadlines; do not re-upload the same material. Owner decides whether to seek permission, replace the audio, or pursue a legally justified response."
        risk = "High: possible removal or takedown."
    elif "privacy" in text or "not public" in text:
        action = "Verify whether the owner intentionally changed visibility. If not, inspect Studio restrictions and copyright notices before deciding whether to restore public visibility."
        risk = "Medium: visibility is affected; the API does not explain the owner's intent."
    else:
        action = "Open Studio > Content > Restrictions and inspect the exact claim, claimant, matched segment, territories and available policy. Compare the claim against documented master/composition/synchronization permissions. Consider replace audio, trim/mute the segment, accept a restriction, or dispute only when the owner has valid grounds."
        risk = "Variable: the standard Data API cannot identify monetization-only claims or strike counts."
    return {"recommended_owner_action": action, "risk": risk, "owner_approval_required": True}

def main():
    now = datetime.now(timezone.utc)
    timestamp = now.isoformat().replace("+00:00", "Z")
    date_key = now.strftime("%Y-%m-%d")
    ledger = read_json(LEDGER, {"events": []})
    events = ledger.get("events", []) if isinstance(ledger, dict) else []
    tracked = {}
    for event in events:
        if isinstance(event, dict):
            vid = video_id_from_event(event)
            if vid:
                tracked[vid] = event
    previous = read_json(LATEST, {})
    previous_alerts = previous.get("alerts", []) if isinstance(previous, dict) else []
    previous_by_key = {(a.get("video_id"), a.get("reason_code")): a for a in previous_alerts if isinstance(a, dict)}\n    previous_keys = set(previous_by_key)
    result = {
        "generated_at": timestamp,
        "scope": "read_only_youtube_data_api_and_local_upload_ledger",
        "api_visibility_limit": "The standard YouTube Data API does not expose monetization-only Content ID claims, Studio Copyright column details, or strike counts. Absence of API alerts is NOT proof of no claims.",
        "status": "CHECKING", "counts": {}, "alerts": [], "new_alerts": [], "video_checks": [],
        "studio_check_required": True,
        "studio_check": "Owner: open YouTube Studio > Content (filter Copyright) and Studio > Copyright; note any claim, strike, or block. Strike counts and monetization-only claims cannot be read by AION.",
        "task_status": "needs_owner",
    }
    fix_items = []
    try:
        from modules.departments.youtube_ops import recent_uploads, youtube_post_upload_status, verify_upload_channel
        channel_identity = verify_upload_channel()
        recent_items = recent_uploads(department="youtube_copyright_guardian", limit=50)
        recent_by_id = {}
        for item in recent_items:
            vid = (item.get("contentDetails") or {}).get("videoId") or (item.get("snippet") or {}).get("resourceId", {}).get("videoId")
            if vid:
                recent_by_id[vid] = item
        ids = list(dict.fromkeys(list(tracked) + list(recent_by_id)))
        if not ids:
            raise RuntimeError("No ledger video IDs or recent channel uploads were available; refusing to report a clean channel.")
        previous_regions = {a.get("video_id"): set(a.get("blocked_regions") or []) for a in previous_alerts if isinstance(a, dict)}
        for vid in ids:
            event = tracked.get(vid, {})
            title = (recent_by_id.get(vid, {}).get("snippet") or {}).get("title") or (event.get("upload_receipt") or {}).get("snippet", {}).get("title") or event.get("track_title") or "Unknown title"
            try:
                status = youtube_post_upload_status(vid, department="youtube_copyright_guardian")
            except Exception as exc:
                result["video_checks"].append({"video_id": vid, "title": title, "url": "https://www.youtube.com/watch?v=" + vid, "ledger_present": vid in tracked, "recent_channel_upload": vid in recent_by_id, "readback_status": "CHECK_FAILED", "error": f"{type(exc).__name__}: {exc}"})
                result.setdefault("video_errors", []).append({"video_id": vid, "error": f"{type(exc).__name__}: {exc}"})
                continue
            row = {"video_id": vid, "title": title, "url": "https://www.youtube.com/watch?v=" + vid,
                   "ledger_present": vid in tracked, "recent_channel_upload": vid in recent_by_id, **status}
            result["video_checks"].append(row)
            reasons = []
            upload_status = str(status.get("upload_status") or "").lower()
            rejection = status.get("rejection_reason")
            privacy = status.get("privacy_status")
            blocked = sorted(set(status.get("blocked_regions") or []))
            if status.get("readback_status") == "VIDEO_NOT_RETURNED":
                reasons.append(("VIDEO_NOT_RETURNED", "Ledger video is not returned by YouTube API / channel lookup"))
            if upload_status in {"rejected", "failed", "deleted"}:
                reasons.append(("UPLOAD_" + upload_status.upper(), "YouTube reports uploadStatus=" + upload_status))
            if rejection:
                reasons.append(("REJECTION_REASON", "YouTube rejectionReason=" + str(rejection)))
            if blocked:
                reasons.append(("REGION_BLOCK", "YouTube currently blocks these territories: " + ", ".join(blocked)))
            if status.get("failure_reason"):
                reasons.append(("UPLOAD_FAILURE_REASON", "YouTube failureReason=" + str(status.get("failure_reason"))))
            if status.get("processing_failure_reason"):
                reasons.append(("PROCESSING_FAILURE", "YouTube processingFailureReason=" + str(status.get("processing_failure_reason"))))
            processing_issues = status.get("processing_issues") or []
            if processing_issues:
                reasons.append(("PROCESSING_ISSUES", "YouTube processing issues: " + json.dumps(processing_issues, ensure_ascii=False)[:1000]))
            if privacy and privacy != "public" and (event.get("privacy_status_requested") == "public" or event.get("public_url")):
                reasons.append(("UNEXPECTED_PRIVACY", "Expected public visibility but API reports " + privacy))
            for code, reason in reasons:
                previous_alert = previous_by_key.get((vid, code), {})
                alert = {"video_id": vid, "title": title, "url": row["url"], "reason_code": code,
                         "reason": reason, "first_seen": previous_alert.get("first_seen", timestamp), "last_seen": timestamp, "blocked_regions": blocked,
                         **fix_recommendation(reason)}
                result["alerts"].append(alert)
                if (vid, code) not in previous_keys:
                    result["new_alerts"].append(alert)
                fix_items.append(alert)
        count = len(result["alerts"])
        result["counts"] = {"ledger_video_ids": len(tracked), "recent_channel_uploads": len(recent_by_id),
                            "videos_checked": len(result["video_checks"]), "alerts": count,
                            "new_alerts": len(result["new_alerts"])}
        failed_checks = len(result.get("video_errors", []))
        result["counts"]["video_check_errors"] = failed_checks
        result["channel_identity"] = channel_identity
        result["status"] = "ALERT" if count else ("BLOCKED_CHECK" if failed_checks else "NO_API_VISIBLE_PROBLEMS")
        # The Data API cannot inspect all Studio claims/strikes; human Studio review remains outstanding.
        result["task_status"] = "needs_owner"
        if count >= 2:
            result["upload_batch_recommendation"] = "PAUSE further uploads until the owner reviews YouTube Studio."
            result["task_status"] = "needs_owner"
    except Exception as exc:
        message = str(exc)
        result["status"] = "BLOCKED_AUTH" if any(x in message.lower() for x in ("token", "auth", "401", "credential")) else "BLOCKED_CHECK"
        result["error"] = f"{type(exc).__name__}: {message}"
        result["task_status"] = "needs_owner"
        result["counts"] = {"ledger_video_ids": len(tracked), "videos_checked": len(result["video_checks"]), "alerts": len(result["alerts"])}
    REPORTS.mkdir(parents=True, exist_ok=True)
    FIX_PLAN.write_text(json.dumps({"generated_at": timestamp, "read_only": True, "owner_decides_every_action": True,
                                    "items": fix_items, "note": "Recommendations only; no YouTube video/channel state was changed."},
                                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    result["fix_plan_file"] = str(FIX_PLAN.relative_to(ROOT))
    LATEST.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = ["# KoalaTV Copyright Guardian", "", f"- Generated: {timestamp}", f"- Status: **{result['status']}**",
             f"- Videos checked: {result['counts'].get('videos_checked', 0)}",
             f"- Alerts: {result['counts'].get('alerts', 0)}", f"- New alerts: {result['counts'].get('new_alerts', 0)}", ""]
    if result.get("error"):
        lines += [f"- Error: {result['error']}", ""]
    if result["alerts"]:
        lines += ["## ALERTS — owner action required", ""]
        for alert in result["alerts"]:
            lines += [f"### {alert['title']} ({alert['video_id']})", f"- URL: {alert['url']}",
                      f"- Reason: {alert['reason']}", f"- First seen: {alert['first_seen']}",
                      f"- Risk: {alert['risk']}", f"- Recommended owner action: {alert['recommended_owner_action']}", ""]
        if len(result["alerts"]) >= 2:
            lines += ["**Upload batch:** pause further uploads until Studio review.", ""]
    else:
        lines += ["No API-visible problems were found in the checked fields. This is NOT a no-claims finding.", ""]
    lines += ["## Fix plan", "", f"Detailed owner-action recommendations: {FIX_PLAN.relative_to(ROOT)}", "",
              "## Studio check", "",
              "- [ ] Open YouTube Studio > Content (filter Copyright) and Studio > Copyright; note any claim, strike, or block.",
              "- [ ] Strike counts and monetization-only claims cannot be read by AION.", "",
              "Read-only guarantee: this agent did not edit, delete, publish, dispute, comment, retry or re-upload any video."]
    (REPORTS / f"copyright_guardian_{date_key}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Copyright Guardian: {result['status']}; {result['counts'].get('videos_checked', 0)} checked; {result['counts'].get('alerts', 0)} alerts.")
    return 0 if result["status"] in {"ALERT", "NO_API_VISIBLE_PROBLEMS"} else 2

if __name__ == "__main__":
    raise SystemExit(main())
