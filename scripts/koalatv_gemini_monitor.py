"""Hourly Gemini-first KoalaTV supervisor with bounded, idempotent recovery."""
from __future__ import annotations
import json
import os
import urllib.request
import urllib.error
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
STATE_PATH = ROOT / "production" / "koalatv" / "gemini_monitor_state.json"
REPO = os.getenv("GITHUB_REPOSITORY", "")
TOKEN = os.getenv("GITHUB_TOKEN", "")
GEMINI_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("AION_GEMINI_MODEL", "gemini-3.1-flash-lite")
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
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
    req = urllib.request.Request(
        url,
        data=json.dumps({
            "systemInstruction": {"parts": [{"text": "You are AION's hourly KoalaTV production supervisor. Analyze only supplied evidence. Never invent facts. Be strict about rights, child safety, hash-bound reviews and upload authorization. Return JSON only."}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.1, "responseMimeType": "application/json", "maxOutputTokens": 3500},
        }).encode(),
        headers={"x-goog-api-key": GEMINI_KEY, "Content-Type": "application/json"},
        method="POST",
    )
    # Retry only transient provider failures. Respect Retry-After when supplied;
    # never silently downgrade to deterministic output and call it an AI audit.
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=100) as response:
                result = json.loads(response.read().decode())
            break
        except urllib.error.HTTPError as exc:
            if exc.code not in {408, 425, 429, 500, 502, 503, 504} or attempt == 2:
                raise
            retry_after = exc.headers.get("Retry-After")
            try:
                delay = float(retry_after) if retry_after else (2 ** attempt) * 3
            except ValueError:
                delay = (2 ** attempt) * 3
            delay = max(1, min(delay, 20))
            print(f"Gemini transient HTTP {exc.code}; retry {attempt + 1}/2 in {delay:.0f}s", flush=True)
            time.sleep(delay)
    parts = [
        part.get("text", "")
        for candidate in result.get("candidates", [])
        for part in candidate.get("content", {}).get("parts", [])
        if part.get("text")
    ]
    if not parts:
        raise RuntimeError("Gemini returned no text content")
    return json.loads("\n".join(parts)), f"Gemini/{GEMINI_MODEL}"


def model_audit(prompt):
    """Require a real Gemini response; deterministic checks are never labelled AI supervision."""
    if not GEMINI_KEY:
        raise RuntimeError("GEMINI_API_KEY is not configured; live Gemini supervision cannot run.")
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
    """Deterministically inspect real media files and persisted upload receipts."""
    manifest_path = ROOT / "production" / "music_lyric_videos" / "weekly_manifest.json"
    manifest = read_json(manifest_path, {})
    entries = manifest.get("entries", []) if isinstance(manifest, dict) else []
    checked, missing = [], []
    for index, entry in enumerate(entries, 1):
        row = {"index": index, "artist": entry.get("artist"), "title": entry.get("title")}
        for field in ("audio_file", "lyrics_file", "background_file"):
            raw = entry.get(field)
            path = (ROOT / raw).resolve() if isinstance(raw, str) and raw.strip() else None
            exists = bool(path and ROOT.resolve() in path.parents and path.is_file() and path.stat().st_size > 0)
            row[field + "_present"] = exists
            if not exists:
                missing.append(f"entry {index} {field} missing")
        checked.append(row)
    render_root = ROOT / "production" / "music_lyric_videos" / "rendered"
    mp4_files = sorted(str(p.relative_to(ROOT)) for p in render_root.rglob("*.mp4") if p.is_file() and p.stat().st_size > 0) if render_root.exists() else []
    ledger = read_json(ROOT / "production" / "music_lyric_videos" / "upload_ledger.json", {})
    receipt_rows = []
    records = ledger.get("entries", {}) if isinstance(ledger, dict) else {}
    if isinstance(records, dict):
        for key, value in records.items():
            if isinstance(value, dict):
                video_id = value.get("video_id") or value.get("youtube_video_id")
                url = value.get("url") or value.get("youtube_url")
                uploaded_at = value.get("uploaded_at") or value.get("published_at")
                if video_id and url and uploaded_at:
                    receipt_rows.append({"key": key, "video_id": video_id, "url": url, "uploaded_at": uploaded_at})
    return {
        "manifest_entries": len(entries), "entries": checked, "missing_media": missing,
        "rendered_mp4_count": len(mp4_files), "rendered_mp4_files": mp4_files[:100],
        "upload_receipt_count": len(receipt_rows), "upload_receipts": receipt_rows[:100],
        "status": "production_evidence_present" if checked and not missing and mp4_files else "production_incomplete",
        "note": "File presence and ledger fields are evidence snapshots, not independent YouTube API verification. Upload success requires genuine API receipts and public-video verification."
    }


def collect():
    tasks = read_json(ROOT / "data" / "tasks.json", [])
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
        issue = gh("issues/11")
        comments = api("GET", issue.get("comments_url")) if issue.get("comments_url") else []
        issue["recent_comments"] = [
            {"created_at": c.get("created_at"), "body": (c.get("body") or "")[:3500]}
            for c in comments[-5:]
        ]
    except Exception as exc:
        issue = {"collection_error": f"{type(exc).__name__}: {str(exc)[:300]}"}
    return tasks, policy, workflows, issue


def main():
    if not REPO or not TOKEN:
        raise RuntimeError("GITHUB_REPOSITORY and GITHUB_TOKEN are required")
    now = datetime.now(timezone.utc).astimezone()
    REPORTS.mkdir(parents=True, exist_ok=True)
    tasks, policy, workflows, issue = collect()
    production_evidence = collect_production_evidence()
    state = read_json(STATE_PATH, {"retried_run_ids": []})
    prompt = f"""
AUDIT TIME: {now.isoformat()}
REPOSITORY: {REPO}
CANONICAL OPERATING POLICY:
{policy[:14000]}

CURRENT TASK QUEUE (full task objects):
{json.dumps(tasks, ensure_ascii=False)[:18000]}

GITHUB ACTIONS WORKFLOW STATES AND RECENT RUNS:
{json.dumps(workflows, ensure_ascii=False)[:14000]}

FIRST CHART VIDEO ISSUE #11, INCLUDING RECENT COMMENTS:
{json.dumps(issue, ensure_ascii=False)[:10000]}

DETERMINISTIC PRODUCTION EVIDENCE (do not override with model guesses):
{json.dumps(production_evidence, ensure_ascii=False)[:14000]}

RECOVERY HISTORY (do not retry IDs already present):
{json.dumps(state, ensure_ascii=False)[:4000]}

Audit every objective, task, agent assignment, cadence, workflow health, music chart/rights/render/review/publish stage using the deterministic production evidence above, Episode 5 task queue (legacy daily episode-slot automation is retired), and channel-growth reporting. Verify whether this very hourly supervisor workflow has a recent run and whether its schedule is active. Do not infer that Gemini was invoked from a cron alone. Identify missing files, missing evidence, failed runs, schedule mismatches, stale/duplicate tasks and unsafe release attempts.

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

You may place in retry_run_ids ONLY IDs in the supplied workflow runs whose conclusion is failure or cancelled, and only if evidence indicates a transient infrastructure/provider failure likely to succeed on retry. Never retry this supervisor workflow itself. Never retry a run already in recovery history. Do not retry missing credentials, rights denials, invalid approvals, deterministic code/test failures, or user-permission blockers. Maximum one run per workflow per audit. Never claim that a code defect was repaired merely by recommending a change. Keep the release gates intact. Do not request the owner to repeat instructions.
"""
    try:
        audit, provider = model_audit(prompt)
    except Exception as exc:
        failure_report = (
            "# KoalaTV Gemini Hourly Supervisor — PROVIDER BLOCKED\n\n"
            f"- Checked: {now.isoformat()}\n"
            f"- Error: {type(exc).__name__}: {str(exc)[:1200]}\n"
            "- No Gemini analysis or automated recovery was performed in this run.\n"
            "- Configure GEMINI_API_KEY as a GitHub Actions secret.\n"
        )
        (REPORTS / "koalatv_gemini_hourly_latest.md").write_text(failure_report, encoding="utf-8")
        print(failure_report)
        raise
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
        f"- Receipt-shaped ledger records: {production_evidence.get('upload_receipt_count')}",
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
