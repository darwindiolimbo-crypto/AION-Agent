# AION Web Workplace

The workplace is a private browser interface for the existing AION Python project.
It provides authenticated AI chat, task tracking, department visibility, recent
logs, and a human-review queue. It does not execute arbitrary shell commands,
publish content, or send messages.

## Requirements

- Python 3.10+
- The project's existing Python dependencies and configured AI provider credentials
- The optional packages in `requirements-web.txt`
- HTTPS when accessed from outside the device

## Install and run in Debian PRoot

From the Debian shell, enter the project directory:

```bash
cd /workspace/AI-Agent
python3 -m venv .venv-web
. .venv-web/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-web.txt
```

Set a private username and a long random password in the same shell session.
Do not commit these values or paste them into chat:

```bash
export AION_WEB_USERNAME='your-private-username'
export AION_WEB_PASSWORD="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
```

The generated password is assigned silently to the current shell session and is not
saved in the repository. Store it in a password manager if you need to reuse it.

Start the workplace bound to localhost only:

```bash
.venv-web/bin/uvicorn web.workplace:app --host 127.0.0.1 --port 8787
```

Open `http://127.0.0.1:8787` on the same device. The browser will request
HTTP Basic authentication. Keep the process running while using the workplace.

## Remote HTTPS access

Do not change the server bind address to `0.0.0.0` and do not expose port 8787
directly. Put a Cloudflare Tunnel or another HTTPS reverse proxy in front of
`http://127.0.0.1:8787`. Enable MFA/access policies at the proxy as an additional
layer. Keep the AION username/password enabled even behind the proxy.

A Cloudflare named tunnel requires a Cloudflare account and a hostname in a
domain you control. Keep its tunnel credentials outside the repository. A
temporary Quick Tunnel URL is not a stable production address.

## Data and safety notes

- Task records are stored in the existing local `data/tasks.json` file, which
  is ignored by Git. Back it up separately if it contains important work.
- Chat uses the existing AION provider router and conversation memory.
- The approval queue only records a human decision for tasks already marked
  `review_required`. It does not trigger publishing or any external action.
- Task creation currently records work in the task store; it does not itself
  dispatch a GitHub Actions workflow or guarantee an agent has executed it.
- API keys and web credentials must remain in environment variables or ignored
  local secret files. Never place them in frontend code.
- The web server and the GitHub Actions runner are separate processes. Keep the
  runner tab open for workflow execution and use a separate Termux/PRoot session
  for the web server. A phone reboot or closing the sessions stops both.
