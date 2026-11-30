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
