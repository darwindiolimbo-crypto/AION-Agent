"""Hourly Gemini-first KoalaTV supervisor with bounded, idempotent recovery."""
from __future__ import annotations
import json
import os
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
REPORTS = ROOT / "reports"
STATE_PATH = ROOT / "production" / "koalatv" / "gemini_monitor_state.json"
REPO = os.getenv("GITHUB_REPOSITORY", "")
TOKEN = os.getenv("GITHUB_TOKEN", "")
ALLOWED_RETRY_WORKFLOWS = {"aion-cloud-worker.yml"}


def read_json(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def api(method, url, payload=None):
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {TOKEN}",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "AION-KoalaTV-Gemini-Supervisor",
    }
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=35) as response:
        raw = response.read()
        return json.loads(raw.decode()) if raw else {}


def gh(path):
    return api("GET", f"https://api.github.com/repos/{REPO}/{path}")


def call_gemini(prompt):
    """Use AION's shared Gemini router so every caller shares one quota/backoff policy."""
    from modules.brain.router import ask_with_metadata

    receipt = ask_with_metadata(
        prompt,
        provider="gemini",
        history=[],
        system_prompt=(
            "You are AION's hourly KoalaTV production supervisor. Analyze only supplied evidence. "
            "Never invent facts. Do not pre-classify source-use permission or predict Content ID. Be strict about asset integrity, technical QA, hash-bound reviews and upload "
            "authorization. Return JSON only."
        ),
    )
    if str(receipt.get("provider", "")).casefold() != "gemini":
        raise RuntimeError("The hourly supervisor did not receive a verified Gemini provider response.")
    answer = str(receipt.get("text", "")).strip()
    if not answer:
        raise RuntimeError("Gemini returned no text content")
    model = str(receipt.get("model") or "configured-model")
    return json.loads(answer), f"Gemini/{model}"


def model_audit(prompt):
    """Require a real Gemini response; deterministic checks are never labelled AI supervision."""
    # The shared router loads the configured runtime key and applies the central retry policy.
    audit, provider = call_gemini(prompt)
    if not isinstance(audit, dict):
        raise RuntimeError("Gemini response was not a JSON object.")
    required = {"overall_status", "summary", "findings", "retry_run_ids", "blockers", "next_actions"}
    missing = required.difference(audit)
    if missing:
        raise RuntimeError("Gemini response missing required fields: " + ", ".join(sorted(missing)))
    if audit.get("overall_status") not in {"healthy", "attention", "blocked"}:
        raise RuntimeError("Gemini returned an invalid overall_status.")
    return audit, provider

def collect_production_evidence():
    """Inspect the renderer's real output path and the upload ledger's event schema."""
    manifest_path = ROOT / "production" / "music_lyric_videos" / "weekly_manifest.json"
    manifest = read_json(manifest_path, {})
    entries = manifest.get("entries", []) if isinstance(manifest, dict) else []
    checked, missing = [], []
    asset_fields = (
        "audio_file", "lyrics_file", "srt_file", "background_file",
    )
    for index, entry in enumerate(entries, 1):
        row = {"index": index, "artist": entry.get("artist"), "title": entry.get("title")}
        for field in asset_fields:
            raw = entry.get(field)
            asset_path = (ROOT / raw).resolve() if isinstance(raw, str) and raw.strip() else None
            exists = bool(
                asset_path
                and ROOT.resolve() in asset_path.parents
                and asset_path.is_file()
                and asset_path.stat().st_size > 0
            )
            row[field + "_present"] = exists
            if not exists:
                missing.append(f"entry {index} {field} missing")
        checked.append(row)

    # This is the exact OUTPUT directory used by scripts/koalatv_offline_top10.py.
    render_root = ROOT / "production" / "music_lyric_videos" / "rendered_offline_top10"
    mp4_files = sorted(
        str(path.relative_to(ROOT))
        for path in render_root.rglob("*.mp4")
        if path.is_file() and path.stat().st_size > 0
    ) if render_root.exists() else []

    ledger = read_json(ROOT / "production" / "music_lyric_videos" / "upload_ledger.json", {})
    events = ledger.get("events", []) if isinstance(ledger, dict) else []
    if not isinstance(events, list):
        events = []
    receipt_rows, valid_release_receipts = [], []
    invalidated_receipts, uncertain_uploads, rejected_uploads = [], [], []
    for index, event in enumerate(events, 1):
        if not isinstance(event, dict):
            continue
        status = str(event.get("status", "")).casefold()
        release_validity = str(event.get("release_validity", "")).upper()
        api_receipt = event.get("upload_receipt")
        api_receipt = api_receipt if isinstance(api_receipt, dict) else {}
        video_id = event.get("video_id") or api_receipt.get("id")
        public_url = event.get("public_url")
        uploaded_at = event.get("uploaded_at")
        api_receipt_matches = bool(
            video_id and api_receipt.get("id") and str(api_receipt.get("id")) == str(video_id)
        )
        visibility_verified = event.get("visibility_verified") is True and bool(public_url)
        if api_receipt_matches:
            row = {
                "event_index": index,
                "territory": event.get("territory"),
                "rank": event.get("rank"),
                "status": event.get("status"),
                "release_validity": event.get("release_validity"),
                "video_id": video_id,
                "public_url": public_url,
                "uploaded_at": uploaded_at,
                "api_receipt_matches_video_id": True,
                "visibility_verified": visibility_verified,
            }
            receipt_rows.append(row)
            is_invalidated = status.startswith("invalidated") or release_validity == "INVALID"
            if is_invalidated:
                invalidated_receipts.append(row)
            elif (
                visibility_verified
                and uploaded_at
                and status in {"published", "uploaded_private", "uploaded_unlisted"}
                and release_validity != "INVALID"
            ):
                valid_release_receipts.append(row)
        elif status == "upload_uncertain":
            uncertain_uploads.append({
                "event_index": index,
                "territory": event.get("territory"),
                "rank": event.get("rank"),
                "status": event.get("status"),
                "error": event.get("error"),
                "video_id": video_id,
            })
        elif status == "upload_rejected":
            rejected_uploads.append({
                "event_index": index,
                "territory": event.get("territory"),
                "rank": event.get("rank"),
                "status": event.get("status"),
                "error": event.get("error"),
                "video_id": video_id,
            })

    expected_entry_count = 20
    assets_complete = len(checked) == expected_entry_count and not missing
    renders_complete = len(mp4_files) >= expected_entry_count
    return {
        "expected_manifest_entries": expected_entry_count,
        "manifest_entries": len(entries),
        "entries": checked,
        "missing_media": missing,
        "source_asset_package_complete": assets_complete,
        "render_root": str(render_root.relative_to(ROOT)),
        "rendered_mp4_count": len(mp4_files),
        "rendered_mp4_files": mp4_files[:100],
        "rendered_count_at_least_manifest_count": renders_complete,
        "upload_ledger_schema": "events" if isinstance(ledger, dict) and isinstance(ledger.get("events"), list) else "unrecognized",
        "upload_event_count": len(events),
        "upload_receipt_count": len(receipt_rows),
        "valid_release_receipt_count": len(valid_release_receipts),
        "invalidated_upload_receipt_count": len(invalidated_receipts),
        "upload_uncertain_count": len(uncertain_uploads),
        "upload_rejected_count": len(rejected_uploads),
        "upload_receipts": receipt_rows[:100],
        "valid_release_receipts": valid_release_receipts[:100],
        "invalidated_upload_receipts": invalidated_receipts[:100],
        "upload_uncertain_events": uncertain_uploads[:100],
        "upload_rejected_events": rejected_uploads[:100],
        "status": (
            "production_evidence_present"
            if assets_complete and renders_complete
            else "production_incomplete"
        ),
        "note": (
            "Historical YouTube API receipts, release validity, and public read-back are reported separately. "
            "An invalidated upload is not a valid release; a rejected initiation is not an uncertain upload or receipt. "
            "Stored visibility_verified records the upload-time readback only; it is not a current post-invalidation visibility check. File-presence checks do not replace independent QA, hash-bound approvals or YouTube public read-back."
        ),
    }


def collect():
    scope = read_json(ROOT / "data" / "active_task_scope.json", None)
    if (
        not isinstance(scope, dict)
        or "pause_all_other_departments" not in scope
        or not isinstance(scope.get("allowed_task_ids"), list)
    ):
        raise RuntimeError("Canonical active task scope is unavailable or invalid; Gemini monitor cannot audit or recover.")
    allowed_task_ids = {str(value) for value in scope["allowed_task_ids"]}
    all_tasks = read_json(ROOT / "data" / "tasks.json", [])
    tasks = [
        item for item in all_tasks
        if isinstance(item, dict) and str(item.get("id")) in allowed_task_ids
    ]
    policy_path = ROOT / "memory" / "KOALATV_AUTONOMOUS_OPERATING_POLICY.md"
    policy = policy_path.read_text(encoding="utf-8") if policy_path.exists() else "MISSING: canonical KoalaTV policy"
    workflows = {}
    for filename in (
        "koalatv-hourly-supervisor.yml",
        "aion-cloud-worker.yml",
    ):
        try:
            wf = gh(f"actions/workflows/{filename}")
            runs = gh(f"actions/workflows/{filename}/runs?per_page=8").get("workflow_runs", [])
            workflows[filename] = {
                "workflow_state": wf.get("state"),
                "runs": [{
                    "id": r.get("id"),
                    "name": r.get("name"),
                    "status": r.get("status"),
                    "conclusion": r.get("conclusion"),
                    "created_at": r.get("created_at"),
                    "html_url": r.get("html_url"),
                    "run_attempt": r.get("run_attempt"),
                } for r in runs],
            }
        except Exception as exc:
            workflows[filename] = {"collection_error": f"{type(exc).__name__}: {str(exc)[:300]}"}
    issue = {}
    try:
        issue = gh("issues/54")
        comments = api("GET", issue.get("comments_url")) if issue.get("comments_url") else []
        issue["recent_comments"] = [
            {"created_at": c.get("created_at"), "body": (c.get("body") or "")[:3500]}
            for c in comments[-5:]
        ]
    except Exception as exc:
        issue = {"collection_error": f"{type(exc).__name__}: {str(exc)[:300]}"}
    return tasks, scope, policy, workflows, issue


def main():
    if not REPO or not TOKEN:
        raise RuntimeError("GITHUB_REPOSITORY and GITHUB_TOKEN are required")
    now = datetime.now(timezone.utc).astimezone()
    REPORTS.mkdir(parents=True, exist_ok=True)
    tasks, active_scope, policy, workflows, issue = collect()
    production_evidence = collect_production_evidence()
    state = read_json(STATE_PATH, {"retried_run_ids": []})
    prompt = f"""
AUDIT TIME: {now.isoformat()}
REPOSITORY: {REPO}
CANONICAL ACTIVE OWNER SCOPE:
{json.dumps(active_scope, ensure_ascii=False)[:3000]}

CANONICAL OPERATING POLICY:
{policy[:14000]}

CURRENT TASKS (filtered to explicitly allowed task IDs only):
{json.dumps(tasks, ensure_ascii=False)[:12000]}

GITHUB ACTIONS WORKFLOW STATES AND RECENT RUNS:
{json.dumps(workflows, ensure_ascii=False)[:14000]}

TASK #4 ISSUE #54, INCLUDING RECENT COMMENTS:
{json.dumps(issue, ensure_ascii=False)[:10000]}

DETERMINISTIC PRODUCTION EVIDENCE (do not override with model guesses):
{json.dumps(production_evidence, ensure_ascii=False)[:14000]}

RECOVERY HISTORY (do not retry IDs already present):
{json.dumps(state, ensure_ascii=False)[:4000]}

TARGETED DISPATCH FACTS — verified in current main:
- Workplace already implements authenticated POST /api/tasks/{{task_id}}/run in web/workplace.py.
- That route validates the task ID, active scope, pending status and dependencies; requires the local worker and Gemini; performs a live Gemini preflight; and starts the worker with the single task ID filter.
- cloud_worker.py supports AION_TASK_IDS. The generic POST /api/worker/start route is not the only dispatch path.
- The literal chat slash command /task-run with --owner/--peers/--scope parsing is not implemented. If reporting a gap, name only that command/parser gap; never claim the targeted API endpoint is absent.
- Do not recommend implementing an API endpoint that already exists.

OWNER APPROVAL BOUNDARIES:
- The owner has already authorized the existing weekly Top 10 asset-intake and production workflow. Do not ask for confirmation merely to initialize routine discovery or intake.
- Do not add new features, workflows, code changes, or agent assignments without explicit owner approval.
- Do not delete, privatize, unlist, purge, or reset historical YouTube videos or ledger records without explicit owner approval. Preserve invalidated receipts as historical evidence.
- An internal invalidation status does not prove a video was removed or is currently public. State only the last recorded upload-time visibility unless a fresh per-video YouTube read-back exists.
- The current MP3 adapter imports exact owner-supplied Android Music/repository MP3 filenames; it verifies MP3 codec, full-track duration and SHA-256. It does not require audio_rights_evidence_file and performs no network search or download. Do not report a nonexistent permission-file dependency or invent source URLs.
- Do not add artwork source-use permission attestation as a release gate. Verify Gemini provenance, file integrity and QA only.

Audit only the explicitly allowed owner-scope task IDs, currently Task #4 for weekly Top 10 music. Review chart reference freshness, exact full-length MP3 assets and source provenance, sourced lyrics with audio-derived LRC/SRT, unique Gemini-generated JPGs from Gemini Apps or Gemini API with matching evidence, Termux FFmpeg render outputs, independent approvals, owner upload authorization, API receipts and last recorded YouTube visibility. For invalidated historical uploads, distinguish upload-time visibility from current visibility; never claim a video was removed, privatized or remains public without a fresh per-video YouTube read-back. Do not create, request or recommend unrelated growth, creator-discovery, animation or general-channel work. Verify whether this hourly supervisor workflow has a recent run and its schedule is active. Do not infer Gemini invocation from a cron alone. Identify missing files, missing evidence, failed runs, schedule mismatches, stale/duplicate chart entries and unsafe release attempts.

Return one JSON object with EXACT keys:
{{
 "overall_status":"healthy|attention|blocked",
 "summary":"concise factual summary",
 "findings":[{{"severity":"critical|high|medium|low","area":"...","evidence":"...","recommended_action":"..."}}],
 "retry_run_ids":[integer],
 "blockers":["..."],
 "provider_status":"Gemini used or exact fallback/unavailable reason",
 "next_actions":["..."]
}}

You may place in retry_run_ids ONLY IDs in the supplied workflow runs whose conclusion is failure or cancelled, and only if evidence indicates a transient infrastructure/provider failure likely to succeed on retry. Never retry this supervisor workflow itself. Never retry a run already in recovery history. Do not retry missing credentials, rights denials, invalid approvals, deterministic code/test failures, or user-permission blockers. Maximum one run per workflow per audit. Never claim that a code defect was repaired merely by recommending a change. Keep technical media QA, hash-bound independent reviews, explicit owner release authorization and YouTube post-upload monitoring. Do not add pre-upload master/composition/lyrics permission checks. Do not request the owner to repeat instructions.
"""
    try:
        audit, provider = model_audit(prompt)
    except Exception as exc:
        failure_report = (
            "# KoalaTV Gemini Hourly Supervisor — PROVIDER BLOCKED\n\n"
            f"- Checked: {now.isoformat()}\n"
            f"- Error: {type(exc).__name__}: {str(exc)[:1200]}\n"
            "- No Gemini analysis or automated recovery was performed in this run.\n"
            + (
                "- GEMINI_API_KEY is missing; configure it as a GitHub Actions secret.\n"
                if not os.getenv("GEMINI_API_KEY")
                else "- GEMINI_API_KEY is present; this is a Gemini provider/service failure, not a missing-secret error. Retry after the provider recovers.\n"
            )
        )
        (REPORTS / "koalatv_gemini_hourly_latest.md").write_text(failure_report, encoding="utf-8")
        print(failure_report, flush=True)
        # Keep the step failed so callers cannot record AI supervision success,
        # but avoid a duplicate Python traceback after the useful blocker report.
        raise SystemExit(2)
    audit = audit if isinstance(audit, dict) else {}
    audit["provider_used"] = provider
    retried = set(state.get("retried_run_ids", []))
    run_index = {}
    for filename, wf in workflows.items():
        if filename not in ALLOWED_RETRY_WORKFLOWS:
            continue
        for run in wf.get("runs", []):
            run_index[str(run.get("id"))] = (filename, run)
    retry_results = []
    for raw_id in audit.get("retry_run_ids", [])[:3]:
        run_id = str(raw_id)
        candidate = run_index.get(run_id)
        if not candidate or run_id in retried:
            continue
        filename, run = candidate
        if run.get("conclusion") not in {"failure", "cancelled"}:
            continue
        try:
            api("POST", f"https://api.github.com/repos/{REPO}/actions/runs/{run_id}/rerun-failed-jobs", {})
            retried.add(run_id)
            retry_results.append({"run_id": run_id, "workflow": filename, "status": "rerun_failed_jobs_requested", "url": run.get("html_url")})
        except Exception as exc:
            retry_results.append({"run_id": run_id, "workflow": filename, "status": "retry_failed", "error": f"{type(exc).__name__}: {str(exc)[:300]}"})
    state["retried_run_ids"] = sorted(retried)[-100:]
    state["last_checked_at"] = now.isoformat()
    state["last_provider"] = provider
    state["last_status"] = audit.get("overall_status", "attention")
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# KoalaTV Gemini Hourly Supervisor",
        "",
        f"- Checked: {now.isoformat()}",
        f"- AI supervisor: {provider}",
        f"- Overall status: {audit.get('overall_status', 'attention')}",
        f"- Summary: {audit.get('summary', 'No summary returned')}",
        "",
        "## Findings",
    ]
    for item in audit.get("findings", []):
        if isinstance(item, dict):
            lines.append(f"- [{item.get('severity','unknown')}] {item.get('area','')}: {item.get('evidence','')} — Action: {item.get('recommended_action','')}")
    lines += ["", "## Automatic recovery attempts"]
    lines += [f"- Run {x['run_id']} ({x['workflow']}): {x['status']} {x.get('url','')} {x.get('error','')}" for x in retry_results] or ["- No safe transient retry was justified."]
    lines += ["", "## Deterministic production evidence", "",
        f"- Status: {production_evidence.get('status')}",
        f"- Manifest entries inspected: {production_evidence.get('manifest_entries')}",
        f"- Non-empty rendered MP4 files: {production_evidence.get('rendered_mp4_count')}",
        f"- Upload ledger schema: {production_evidence.get('upload_ledger_schema')}",
        f"- Historical API receipts: {production_evidence.get('upload_receipt_count')}",
        f"- Valid release receipts: {production_evidence.get('valid_release_receipt_count')}",
        f"- Invalidated uploads with API receipts: {production_evidence.get('invalidated_upload_receipt_count')}",
        f"- Definitively rejected upload attempts without API receipts: {production_evidence.get('upload_rejected_count')}",
        f"- Upload-uncertain events without API receipts: {production_evidence.get('upload_uncertain_count')}",
        f"- Missing media fields: {len(production_evidence.get('missing_media', []))}"]
    lines += [f"- {x}" for x in production_evidence.get("missing_media", [])[:50]]
    lines += ["", "## Blockers"]
    lines += [f"- {x}" for x in audit.get("blockers", [])] or ["- None reported."]
    lines += ["", "## Next actions"]
    lines += [f"- {x}" for x in audit.get("next_actions", [])] or ["- Continue next hourly audit."]
    if audit.get("provider_fallback_reason"):
        lines += ["", "## Provider fallback detail", "", audit["provider_fallback_reason"]]
    report = "\n".join(lines) + "\n"
    report_path = REPORTS / "koalatv_gemini_hourly_latest.md"
    report_path.write_text(report, encoding="utf-8")
    print(json.dumps({
        "checked_at": now.isoformat(),
        "provider": provider,
        "overall_status": audit.get("overall_status"),
        "findings": audit.get("findings", []),
        "retry_results": retry_results,
        "blockers": audit.get("blockers", []),
        "production_evidence": production_evidence,
        "report": str(report_path.relative_to(ROOT)),
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
