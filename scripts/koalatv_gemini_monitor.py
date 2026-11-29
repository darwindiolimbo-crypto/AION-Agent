"""Hourly Gemini-first KoalaTV supervisor with bounded, idempotent recovery."""
from __future__ import annotations
import json
import os
import urllib.request
import urllib.error
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
STATE_PATH = ROOT / "production" / "koalatv" / "gemini_monitor_state.json"
AUTONOMY_POLICY_PATH = ROOT / "memory" / "AION_AUTONOMOUS_OPERATING_STANDARD.md"
REPO = os.getenv("GITHUB_REPOSITORY", "")
TOKEN = os.getenv("GITHUB_TOKEN", "")
GEMINI_KEY = os.getenv("GEMINI_API_KEY", "")
OPENROUTER_KEY = os.getenv("OPENROUTER_API_KEY", "")
GEMINI_MODEL = os.getenv("AION_GEMINI_MODEL", "gemini-3.1-flash-lite")
ALLOWED_RETRY_WORKFLOWS = {"aion-cloud-worker.yml", "koalatv-daily-production.yml"}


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
            "systemInstruction": {"parts": [{"text": "You are AION's hourly autonomous KoalaTV supervisor. Core operating rule: an autonomous agent does not wait for the owner to tell it every next step. Understand the goal, investigate evidence, make justified decisions, coordinate available agents, execute permitted work, verify real outcomes, repair failures, and record lessons. Ask the owner only for genuinely unavailable information, credentials/access, or required authorization. Analyze only supplied evidence; never invent facts or claim actions not performed. Preserve rights, child safety, privacy, hash-bound reviews, and upload authorization. Return JSON only."}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.1, "responseMimeType": "application/json", "maxOutputTokens": 3500},
        }).encode(),
        headers={"x-goog-api-key": GEMINI_KEY, "Content-Type": "application/json"},
        method="POST",
    )
    print(f"AI_PROVIDER_ATTEMPT provider=Gemini model={GEMINI_MODEL}", flush=True)
    try:
        with urllib.request.urlopen(req, timeout=100) as response:
            result = json.loads(response.read().decode())
    except Exception as exc:
        print(f"AI_PROVIDER_FAILURE provider=Gemini model={GEMINI_MODEL} error={type(exc).__name__}: {str(exc)[:300]}", flush=True)
        raise
    parts = [
        part.get("text", "")
        for candidate in result.get("candidates", [])
        for part in candidate.get("content", {}).get("parts", [])
        if part.get("text")
    ]
    if not parts:
        raise RuntimeError("Gemini returned no text content")
    audit = json.loads("\n".join(parts))
    print(f"AI_PROVIDER_SUCCESS provider=Gemini model={GEMINI_MODEL}", flush=True)
    return audit, f"Gemini/{GEMINI_MODEL}"


def call_openrouter(prompt):
    headers = {
        "Authorization": f"Bearer {OPENROUTER_KEY}",
        "Content-Type": "application/json",
        "X-Title": "AION KoalaTV Supervisor",
    }
    models = []
    try:
        req = urllib.request.Request(
            "https://openrouter.ai/api/v1/models",
            headers={"Authorization": f"Bearer {OPENROUTER_KEY}", "X-Title": "AION Free Model Discovery"},
        )
        with urllib.request.urlopen(req, timeout=25) as response:
            catalog = json.loads(response.read().decode())
        for item in catalog.get("data", []):
            model_id = item.get("id", "")
            pricing = item.get("pricing") or {}
            try:
                free = float(pricing.get("prompt", 1)) == 0 and float(pricing.get("completion", 1)) == 0
            except (TypeError, ValueError):
                free = False
            if model_id.endswith(":free") and free:
                models.append(model_id)
    except Exception as exc:
        print(f"OpenRouter free-model discovery failed: {type(exc).__name__}: {str(exc)[:250]}", flush=True)
    models = models[:5] + ["openrouter/free"]
    errors = []
    for model in models:
        req = urllib.request.Request(
            "https://openrouter.ai/api/v1/chat/completions",
            data=json.dumps({
                "model": model,
                "messages": [
                    {"role": "system", "content": "You are AION's hourly autonomous KoalaTV supervisor. Do not wait for the owner to specify routine next steps: investigate, decide, coordinate available agents, execute permitted work, verify evidence, repair failures, and record lessons. Ask only for genuinely missing information, access, or required authorization. Analyze only supplied evidence; never invent facts. Preserve rights, child safety, privacy, and release gates. Return one valid JSON object only."},
                    {"role": "user", "content": prompt + "\nReturn only a JSON object. No Markdown fences."},
                ],
                "temperature": 0.1,
                "max_tokens": 3500,
            }).encode(),
            headers=headers,
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=90) as response:
                result = json.loads(response.read().decode())
            choice = (result.get("choices") or [{}])[0]
            message = choice.get("message") or {}
            content = message.get("content")
            if isinstance(content, list):
                content = "\n".join(
                    part.get("text", "") for part in content
                    if isinstance(part, dict) and part.get("text")
                )
            if not isinstance(content, str) or not content.strip():
                raise RuntimeError(
                    f"empty content; finish_reason={choice.get('finish_reason')}; "
                    f"message_keys={sorted(message.keys())}; error={result.get('error')}"
                )
            return json.loads(content), f"OpenRouter/{model} free fallback"
        except Exception as exc:
            errors.append(f"{model}: {type(exc).__name__}: {str(exc)[:250]}")
    raise RuntimeError("All discovered OpenRouter free models failed: " + " | ".join(errors[-6:]))


def model_audit(prompt):
    errors = []
    if GEMINI_KEY:
        try:
            return call_gemini(prompt)
        except Exception as exc:
            errors.append(f"Gemini failed: {type(exc).__name__}: {str(exc)[:400]}")
    else:
        errors.append("GEMINI_API_KEY is not configured")
    if OPENROUTER_KEY:
        try:
            report, provider = call_openrouter(prompt)
            report.setdefault("provider_fallback_reason", "; ".join(errors))
            return report, provider
        except Exception as exc:
            errors.append(f"OpenRouter free fallback failed: {type(exc).__name__}: {str(exc)[:400]}")
    # Continue deterministic hourly checks even when hosted AI providers
    # cannot return a completion. This is NOT Gemini execution and must be
    # labeled honestly in the report.
    return {
        "overall_status": "attention",
        "summary": "Hosted AI providers unavailable; deterministic local checks completed. Gemini analysis did not run.",
        "findings": [{
            "severity": "high",
            "area": "AI provider availability",
            "evidence": "; ".join(errors),
            "recommended_action": "Configure a valid GEMINI_API_KEY (or GOOGLE_API_KEY) secret and verify the free fallback route. Do not report Gemini as active until a Gemini request succeeds."
        }],
        "retry_run_ids": [],
        "blockers": errors,
        "provider_fallback_reason": "; ".join(errors),
        "next_actions": ["Continue collecting workflow, task, rights and release-gate evidence hourly.", "Restore Gemini credentials or a functioning free AI fallback."]
    }, "Deterministic local fallback (hosted AI unavailable)"


def collect():
    tasks = read_json(ROOT / "data" / "tasks.json", [])
    policy_path = ROOT / "memory" / "KOALATV_AUTONOMOUS_OPERATING_POLICY.md"
    policy = policy_path.read_text(encoding="utf-8") if policy_path.exists() else "MISSING: canonical KoalaTV policy"
    autonomy_policy = (AUTONOMY_POLICY_PATH.read_text(encoding="utf-8")
                       if AUTONOMY_POLICY_PATH.exists()
                       else "")
    if not autonomy_policy.strip():
        raise RuntimeError(
            f"Mandatory AION autonomy standard missing or empty: {AUTONOMY_POLICY_PATH}"
        )
    if not policy.strip() or policy.startswith("MISSING:"):
        raise RuntimeError(
            f"Mandatory KoalaTV operating policy missing or empty: {policy_path}"
        )
    workflows = {}
    for filename in (
        "koalatv-hourly-supervisor.yml",
        "aion-cloud-worker.yml",
        "koalatv-daily-production.yml",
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
    return tasks, policy, autonomy_policy, workflows, issue


def main():
    if not REPO or not TOKEN:
        raise RuntimeError("GITHUB_REPOSITORY and GITHUB_TOKEN are required")
    now = datetime.now(timezone.utc).astimezone()
    REPORTS.mkdir(parents=True, exist_ok=True)
    tasks, policy, autonomy_policy, workflows, issue = collect()
    state = read_json(STATE_PATH, {"retried_run_ids": []})
    prompt = f"""
AUDIT TIME: {now.isoformat()}
REPOSITORY: {REPO}

MANDATORY AION AUTONOMY STANDARD (canonical source):
{autonomy_policy[:10000]}

KOALATV OPERATING POLICY:
{policy[:14000]}

CURRENT TASK QUEUE (full task objects):
{json.dumps(tasks, ensure_ascii=False)[:18000]}

GITHUB ACTIONS WORKFLOW STATES AND RECENT RUNS:
{json.dumps(workflows, ensure_ascii=False)[:14000]}

FIRST CHART VIDEO ISSUE #11, INCLUDING RECENT COMMENTS:
{json.dumps(issue, ensure_ascii=False)[:10000]}

RECOVERY HISTORY (do not retry IDs already present):
{json.dumps(state, ensure_ascii=False)[:4000]}

Audit every objective, task, agent assignment, cadence, workflow health, music chart/rights/render/review/publish stage, separate children's animation schedule, and channel-growth reporting. Verify whether this very hourly supervisor workflow has a recent run and whether its schedule is active. Do not infer that Gemini was invoked from a cron alone. Identify missing files, missing evidence, failed runs, schedule mismatches, stale/duplicate tasks and unsafe release attempts.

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
            "- Configure GEMINI_API_KEY or OPENROUTER_API_KEY as a GitHub Actions secret.\n"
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
        "report": str(report_path.relative_to(ROOT)),
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
