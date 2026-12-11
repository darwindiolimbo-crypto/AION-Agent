"""Run AION's controlled OpenCode repair agent for an explicitly selected Roblox task.

OpenCode can read and edit repository source, scripts, documentation, configuration,
and workflow files. Protected runtime/user data and production assets remain excluded.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = ROOT / "reports" / "opencode"
ALLOWED_PREFIXES = (
    ".opencode/", ".github/workflows/", "modules/", "scripts/", "docs/", "web/",
    "reports/opencode/",
)
PROTECTED_PREFIXES = (
    "data/", "reports/", "production/", "assets/", "memory/", "projects/",
)
PROTECTED_NAMES = (".env", "provider.env", "auth.json")


def fail(message: str, code: int = 2) -> int:
    print(f"OpenCode repair blocked: {message}", file=sys.stderr)
    return code


def load_json(path: Path):
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def changed_paths() -> list[str]:
    result = subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=all", "-z"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )
    paths = []
    for item in result.stdout.split("\0"):
        if not item:
            continue
        path = item[3:] if len(item) >= 4 else item
        if " -> " in path:
            raise RuntimeError("rename detected; manual review required")
        paths.append(path.replace("\\", "/"))
    return sorted(set(paths))


def allowed(path: str) -> bool:
    normalized = path.replace("\\", "/")
    name = Path(normalized).name.lower()
    if normalized.startswith(PROTECTED_PREFIXES):
        return normalized.startswith("reports/opencode/")
    if name in PROTECTED_NAMES or name.startswith(".env"):
        return False
    if any(token in name for token in ("secret", "credential", "token")):
        return False
    return normalized.startswith(ALLOWED_PREFIXES) or (
        "/" not in normalized and normalized.endswith(".py")
    ) or normalized in {"opencode.json", "config.json", "requirements-web.txt"}


def main() -> int:
    task_id = str(os.environ.get("AION_OPENCODE_TASK_ID", "")).strip()
    request = str(os.environ.get("AION_OPENCODE_REQUEST", "")).strip()
    google_api_key = os.environ.get("GOOGLE_GENERATIVE_AI_API_KEY", "").strip()
    openai_api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    allow_paid = os.environ.get("AION_ALLOW_PAID", "false").strip().lower() in {"1", "true", "yes", "on"}
    default_model = "openai/gpt-4.1-mini" if openai_api_key and allow_paid else "google/gemini-3.5-flash-lite"
    model = os.environ.get("AION_OPENCODE_MODEL", default_model).strip()

    scope_mode = os.environ.get("AION_OPENCODE_SCOPE", "task").strip().lower()
    if scope_mode == "workplace":
        if task_id != "workplace":
            return fail("Workplace scope requires AION_OPENCODE_TASK_ID=workplace.")
    elif scope_mode == "task":
        if not task_id.isdigit():
            return fail("AION_OPENCODE_TASK_ID must be a numeric task ID.")
    else:
        return fail("Unsupported OpenCode repair scope.")
    if not request:
        return fail("AION_OPENCODE_REQUEST is required; provide the exact defect and desired repair.")
    if len(request) > 8000:
        return fail("repair request exceeds 8000 characters.")
    if model.startswith("openai/"):
        if not allow_paid:
            return fail("OpenAI API usage is paid; set AION_ALLOW_PAID=true only after explicit owner authorization.")
        if not openai_api_key:
            return fail("OpenCode selected an OpenAI model, but OPENAI_API_KEY is unavailable in repository Actions secrets.")
        provider_name = "OpenAI"
    elif model.startswith("google/"):
        if not google_api_key:
            return fail("OpenCode selected a Google model, but GEMINI_API_KEY/GOOGLE_API_KEY is unavailable in repository Actions secrets.")
        provider_name = "Google Gemini"
    else:
        return fail("Unsupported OpenCode model provider. Use openai/ or google/.")

    task = None
    if scope_mode == "task":
        try:
            tasks = load_json(ROOT / "data" / "tasks.json")
            scope = load_json(ROOT / "data" / "active_task_scope.json")
        except (OSError, json.JSONDecodeError) as error:
            return fail(f"cannot read canonical task/scope state: {error}")
        task = next((item for item in tasks if str(item.get("id")) == task_id), None)
        if not task:
            return fail(f"task #{task_id} does not exist in data/tasks.json.")
        if task.get("department") != "roblox_story_game":
            return fail("OpenCode task repair is restricted to the active roblox_story_game department.")
        if "aion_developer_repair" not in task.get("assigned_agents", []):
            return fail("task is not assigned to aion_developer_repair.")
        allowed_ids = {str(value) for value in scope.get("allowed_task_ids", [])}
        if task_id not in allowed_ids:
            return fail("task ID is outside data/active_task_scope.json.")

    before = changed_paths()
    if before:
        return fail("working tree is not clean before repair; refusing to overwrite or mix existing changes: " + ", ".join(before[:20]))

    description = str(task.get("description", ""))[:14000] if task else "Dedicated Workplace source repair. Do not modify task state or production data."
    agent_name = "aion-workplace-repair" if scope_mode == "workplace" else "aion-repair"
    agent_instruction = (
        ".opencode/agents/aion-workplace-repair.md"
        if scope_mode == "workplace"
        else ".opencode/agents/aion-repair.md"
    )
    prompt = f"""AION {("WORKPLACE" if scope_mode == "workplace" else "TASK #" + task_id)} — CONTROLLED DEVELOPER REPAIR

CURRENT TASK DESCRIPTION (authoritative):
{description}

OWNER'S SPECIFIC REPAIR REQUEST:
{request}

Follow the project agent instructions in {agent_instruction} exactly.
You have repository read and write access for approved source, script, documentation,
configuration, and workflow files. Make the smallest safe coherent repair. Use only the
read-only diagnostic commands explicitly allowed by the agent permission policy; use
Python syntax compilation only for touched Python files when useful. Do not run tests,
smoke tests, broad linters, builds, renderers, arbitrary shell commands, package installs,
or destructive commands. Do not touch protected runtime/user data, task state, reports,
production media, secrets, credentials, environment files, or historical records.
Use only the selected OpenCode model provider recorded in this run. Inspect the final diff and report each action,
evidence, changed path, and unresolved issue. If the request is not a source-code defect,
do not force an edit; identify the correct owner and next action.

Return the required structured repair report. Do not claim tests or runtime verification.
"""

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    report_path = REPORT_DIR / f"{scope_mode}_{task_id}_{stamp}.json"

    env = {
        "PATH": os.environ.get("PATH", ""),
        "HOME": os.environ.get("HOME", ""),
        "LANG": os.environ.get("LANG", "C.UTF-8"),
        "CI": "true",
        "GOOGLE_GENERATIVE_AI_API_KEY": google_api_key,
        "OPENAI_API_KEY": openai_api_key,
        "AION_ALLOW_PAID": "true" if allow_paid else "false",
        "OPENCODE_DISABLE_AUTOUPDATE": "1",
        "PYTHONPYCACHEPREFIX": "/tmp/aion-opencode-pycache",
    }
    command = [
        "opencode", "run", "--standalone", "--agent", agent_name,
        "--model", model, "--format", "json", prompt,
    ]
    try:
        completed = subprocess.run(
            command, cwd=ROOT, env=env, text=True, capture_output=True,
            timeout=3300, check=False,
        )
    except subprocess.TimeoutExpired:
        return fail("OpenCode exceeded the 55-minute execution limit.")
    except OSError as error:
        return fail(f"OpenCode CLI could not start: {error}")

    stdout = completed.stdout
    stderr = completed.stderr
    for secret in (google_api_key, openai_api_key):
        if secret:
            stdout = stdout.replace(secret, "[REDACTED]")
            stderr = stderr.replace(secret, "[REDACTED]")
    receipt = {
        "task_id": int(task_id) if task_id.isdigit() else None,
        "scope": scope_mode,
        "agent": "aion_developer_repair",
        "tool": "OpenCode CLI",
        "provider": provider_name,
        "model": model,
        "started_at_utc": stamp,
        "exit_code": completed.returncode,
        "stdout": stdout[-30000:],
        "stderr": stderr[-12000:],
        "tests_run": False,
        "smoke_tests_run": False,
    }
    report_path.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if completed.returncode != 0:
        return fail(f"OpenCode exited with code {completed.returncode}; inspect {report_path.relative_to(ROOT)}.", completed.returncode or 1)

    try:
        changed = changed_paths()
    except (subprocess.CalledProcessError, RuntimeError) as error:
        return fail(f"cannot safely inspect changed paths: {error}")
    forbidden = [path for path in changed if not allowed(path)]
    if forbidden:
        return fail("OpenCode changed files outside the source allowlist; no files will be staged: " + ", ".join(forbidden[:30]))
    receipt["changed_paths"] = changed
    receipt["run_status"] = "completed_with_source_changes" if changed else "completed_no_source_changes"
    report_path.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if scope_mode == "workplace" and not changed:
        print("OpenCode made no Workplace source changes; refusing to report a successful repair.")
        print("OpenCode stdout (last 8000 chars):")
        print(stdout[-8000:])
        if stderr.strip():
            print("OpenCode stderr (last 3000 chars):", file=sys.stderr)
            print(stderr[-3000:], file=sys.stderr)
        return fail(f"zero Workplace source changes; inspect {report_path.relative_to(ROOT)}")
    print(f"OpenCode repair finished for {scope_mode} scope ({task_id}).")
    print(f"Changed source files: {len(changed)}")
    for path in changed:
        print(f"  {path}")
    print(f"Receipt: {report_path.relative_to(ROOT)}")
    print("Tests and smoke tests were not run.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
