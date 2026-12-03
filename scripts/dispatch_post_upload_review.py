#!/usr/bin/env python3
"""Create a durable post-upload review task and notify every responsible AION agent + Gemini."""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

LEDGER = ROOT / "production/music_lyric_videos/upload_ledger.json"
TASKS = ROOT / "data/tasks.json"
REPORT = ROOT / "reports/post_upload_review_latest.json"

RESPONSIBLE = [
    "music_chart_researcher", "music_rights_clearance", "lyric_video_producer",
    "youtube_publisher", "youtube_account_manager", "gemini_monitor",
    "aion_developer_repair", "task_supervisor", "seo_specialist",
    "story_editor", "audience_growth_agent", "child_safety_reviewer",
]


def read(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


def run():
    ledger = read(LEDGER, {"events": []})
    events = ledger.get("events", []) if isinstance(ledger, dict) else []
    uploaded = [
        item for item in events if isinstance(item, dict)
        and item.get("video_id")
        and item.get("status") in {"published", "uploaded_private", "uploaded_unlisted"}
        and item.get("visibility_verified") is True
    ]
    if not uploaded:
        print(json.dumps({"status": "NO_VERIFIED_UPLOADS", "review_task_created": False}))
        return 0

    run_id = str(os.getenv("GITHUB_RUN_ID", "local-run"))
    tasks = read(TASKS, [])
    if not isinstance(tasks, list):
        raise ValueError("data/tasks.json must contain a task list.")
    existing = next((item for item in tasks if isinstance(item, dict)
                     and str(item.get("post_upload_run_id", "")) == run_id), None)
    task = existing
    if task is None:
        numeric_ids = [int(item["id"]) for item in tasks
                       if isinstance(item, dict) and str(item.get("id", "")).isdigit()]
        task_id = max(numeric_ids, default=0) + 1
        videos = [
            {"video_id": item["video_id"], "url": item.get("public_url"),
             "title": item.get("track_title"), "status": item.get("status"),
             "idempotency_key": item.get("idempotency_key")}
            for item in uploaded
        ]
        task = {
            "id": task_id,
            "department": "youtube",
            "assigned_agents": RESPONSIBLE,
            "supporting_agents": [],
            "goal": "Post-upload account review and cross-agent production/publishing handoff",
            "schedule": "immediate",
            "description": (
                "POST-UPLOAD REVIEW — the videos listed below have already been uploaded and "
                "their YouTube visibility was read back successfully. youtube_account_manager "
                "is the lead reviewer: inspect each live YouTube video, title, description, "
                "thumbnail, captions/audio sync, privacy/Made-for-Kids settings, channel identity, "
                "and any policy/copyright/quality warnings. Record per-video PASS/NEEDS_FIX with "
                "evidence and exact YouTube URLs. Do not delete, re-upload, or change visibility "
                "without a separate owner instruction. Then send the findings and required fixes "
                "to every assigned producing/publishing agent and Gemini Brain; obtain acknowledgments "
                "and persist each handoff. Gemini Monitor must consult the live Gemini provider "
                "when available and record its response; never fabricate a Gemini call. "
                "Uploaded videos:\\n" + json.dumps(videos, ensure_ascii=False)
            ),
            "status": "pending",
            "cadence": "immediate",
            "created": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "priority": "P0",
            "immediate_execution": True,
            "post_upload_run_id": run_id,
            "uploaded_video_ids": [item["video_id"] for item in uploaded],
            "agent_statuses": {agent: {"status": "pending"} for agent in RESPONSIBLE},
        }
        tasks.append(task)
        TASKS.parent.mkdir(parents=True, exist_ok=True)
        TASKS.write_text(json.dumps(tasks, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Persist direct inbox notifications. The durable task above is also committed
    # to main so cloud workers can dispatch it even if this runner is ephemeral.
    from modules.communication.store import send_message
    notices = []
    task_id = str(task["id"])
    run_correlation = "upload-review-" + run_id
    body = (
        "POST-UPLOAD REVIEW HANDOFF. These videos have already been uploaded and verified. "
        "youtube_account_manager leads the review; each responsible agent must inspect its "
        "production/publishing stage, report evidence or exact defects, and acknowledge this "
        "handoff. Gemini Brain is requested for an independent diagnosis and next-action plan. "
        "Do not claim review or Gemini execution until performed.\n"
        + json.dumps([{"video_id": x["video_id"], "url": x.get("public_url"),
                       "status": x.get("status")} for x in uploaded], ensure_ascii=False)
    )
    for recipient in RESPONSIBLE + ["gemini"]:
        try:
            message = send_message(
                sender="youtube_account_manager", recipient=recipient, task_id=task_id,
                message_type="post_upload_review", subject="KoalaTV uploaded video review and agent handoff",
                body=body, correlation_id=run_correlation,
                idempotency_key="postupload-" + run_id + "-" + recipient,
                metadata={"github_run_id": run_id, "video_count": len(uploaded),
                          "video_ids": [x["video_id"] for x in uploaded]},
            )
            notices.append({"recipient": recipient, "message_id": message.get("message_id"),
                            "status": message.get("status", "queued")})
        except Exception as exc:
            notices.append({"recipient": recipient, "status": "NOT_PERSISTED",
                            "error": type(exc).__name__ + ": " + str(exc)[:300]})

    report = {
        "status": "REVIEW_TASK_QUEUED",
        "created_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "task_id": task_id,
        "github_run_id": run_id,
        "verified_uploaded_video_count": len(uploaded),
        "video_ids": [x["video_id"] for x in uploaded],
        "notices": notices,
        "note": "Task is durable in data/tasks.json; inbox messages are best-effort in this workflow runtime.",
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
