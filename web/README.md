# AION Workplace

Authenticated browser dashboard for the existing AION agent.

## Install
From the repository root in Debian/PRoot:

```bash
python -m pip install -r requirements-web.txt
export AION_WEB_USERNAME='your-login'
export AION_WEB_PASSWORD='a-long-unique-password'
python -m uvicorn web.workplace:app --host 127.0.0.1 --port 8765
```

Open http://127.0.0.1:8765 on the same device. The browser requests HTTP Basic credentials.

## Remote access
Keep the app bound to 127.0.0.1. For remote access, use an HTTPS reverse proxy or Cloudflare Tunnel and protect the hostname with Cloudflare Access/MFA. Never expose the development server directly or commit credentials.

## Safety boundaries
Chat uses the existing AION provider router and its free-only default. Tasks are written to the existing task ledger. Approval decisions are audit records only; they do not publish, send messages, make purchases, or execute arbitrary commands. The web server is a separate long-running process from the GitHub Actions runner.

## Target one pending task

The general `POST /api/worker/start` endpoint starts the eligible queue. To run one specific pending task, use the authenticated targeted endpoint:

```bash
curl --fail-with-body -sS -u "$AION_WEB_USERNAME:$AION_WEB_PASSWORD" \
  -X POST http://127.0.0.1:8765/api/tasks/4/run
```

The targeted endpoint:
- accepts only a positive task ID that exists and is pending;
- rejects tasks 5 and 34, which have dedicated dispatch workflows;
- checks task dependencies and local-worker enablement;
- makes a real, minimal Gemini request and requires the exact preflight response before starting;
- persists the sanitized Gemini provider/model/request ID/latency/timestamp receipt;
- starts the worker with `AION_TASK_IDS=<requested-id>`, a one-task limit, paid providers disabled, and the reserved-task exclusions preserved;
- restores the Workplace process environment after the worker exits.

A failed Gemini preflight returns HTTP 502 and does not start the task. An already-running worker returns `started: false`; it does not start a second worker. The endpoint is available after the updated Workplace source is pulled and the Workplace process is restarted.
