#!/usr/bin/env python3
"""Idempotent post-upload claim-monitor handoff for KoalaTV Account Manager.

The standard YouTube Data API does not expose full Content ID claim details.
This script creates durable review tasks from verified uploads; Account Manager
must obtain actual Studio/owner evidence, then invoke Gemini for each claim.
It never submits disputes, appeals, edits or takedowns.
"""
from __future__ import annotations
import json, os
from datetime import datetime, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
LEDGER=ROOT/"production/music_lyric_videos/upload_ledger.json"
TASKS=ROOT/"data/tasks.json"
REPORT=ROOT/"reports/koalatv_claim_monitor_handoff_latest.json"
AGENTS=["youtube_account_manager","gemini_monitor","music_rights_clearance","youtube_publisher","aion_developer_repair"]

def read(path, default):
    try: return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError: return default

def run():
    ledger=read(LEDGER,{"events":[]})
    events=ledger.get("events",[]) if isinstance(ledger,dict) else []
    uploads=[x for x in events if isinstance(x,dict) and x.get("video_id") and x.get("visibility_verified") is True and x.get("status") in {"published","uploaded_private","uploaded_unlisted"}]
    tasks=read(TASKS,[])
    if not isinstance(tasks,list): raise ValueError("data/tasks.json must be a list")
    existing={str(v) for t in tasks if isinstance(t,dict) for v in t.get("claim_monitor_video_ids",[])}
    new=[x for x in uploads if str(x["video_id"]) not in existing]
    created=[]
    for upload in new:
        vid=str(upload["video_id"])
        tid=max([int(t.get("id",0)) for t in tasks if isinstance(t,dict) and str(t.get("id","")).isdigit()]+[0])+1
        task={
          "id":tid,"department":"youtube","assigned_agents":AGENTS,"status":"pending","priority":"P0",
          "cadence":"immediate","immediate_execution":True,"claim_monitor_video_ids":[vid],
          "created":datetime.now(timezone.utc).isoformat().replace("+00:00","Z"),
          "goal":"Inspect and resolve the YouTube claim/restriction status for this verified KoalaTV upload.",
          "description":(
            "MANDATORY POST-UPLOAD CLAIM MONITOR — lead: youtube_account_manager. "
            "For this exact uploaded video, inspect YouTube Studio and record whether there is no claim, a Content ID claim, a takedown, a strike, or another restriction. "
            "Capture claimant/rightsholder, matched asset, match timestamps, territories, policy (monetize/track/block), dispute status, Studio evidence URL/screenshot reference and check time; never invent unavailable fields. "
            "For EVERY actual claim, ask the configured Gemini reasoning provider to investigate the exact evidence and current official YouTube guidance. Persist exact prompt, provider/model receipt, response, citations, confidence, case-specific options and risks. "
            "Evaluate: leave claim active; contact claimant/rightsholder or YouTube via an authorized contact route and request shared monetization where appropriate; use Studio trim/remove/mute/replace options; replace the audio/video; dispute or appeal only when documentary evidence supports misidentification, ownership, license, public-domain status or a valid legal exception. "
            "Record every outreach attempt, recipient, date, message, delivery evidence, claimant response, and actual monetization decision separately. A request is not approval; shared revenue exists only after YouTube/claimant confirms it. "
            "Never submit a dispute, appeal, counter-notification, removal, replacement or other irreversible change automatically. Provide recommendation and seek owner approval for consequential actions. Distinguish Content ID claims from takedowns/strikes. "
            "If detailed claim data is unavailable through the standard API, say so and obtain Studio/owner-provided evidence; do not report 'no claim' based only on an empty API field. "
            "Video: https://www.youtube.com/watch?v="+vid+"; video_id="+vid+"."
          )
        }
        tasks.append(task); created.append({"task_id":tid,"video_id":vid})
    if created: TASKS.write_text(json.dumps(tasks,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    report={"checked_at":datetime.now(timezone.utc).isoformat().replace("+00:00","Z"),"verified_uploads":len(uploads),"new_claim_monitor_tasks":created,"status":"TASKS_CREATED" if created else "NO_NEW_VERIFIED_UPLOADS"}
    REPORT.parent.mkdir(parents=True,exist_ok=True); REPORT.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report,indent=2)); return 0

if __name__=="__main__": raise SystemExit(run())
