import json
import time
import secrets
import hashlib
import base64
import urllib.parse
import urllib.request
import urllib.error
import subprocess
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler

CREDENTIALS = Path("credentials/youtube_oauth.json")
TOKEN_FILE = Path("credentials/youtube_token.json")
REDIRECT = "http://localhost:8765/"
SCOPES = [
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]
SCOPE = " ".join(SCOPES)

if not CREDENTIALS.exists():
    raise SystemExit("OAuth credentials file not found.")

config = json.loads(CREDENTIALS.read_text())
client = config.get("installed") or config.get("web")

if not client:
    raise SystemExit("Invalid OAuth client JSON.")

client_id = client["client_id"]
client_secret = client["client_secret"]

verifier = secrets.token_urlsafe(64)
challenge = base64.urlsafe_b64encode(
    hashlib.sha256(verifier.encode()).digest()
).decode().rstrip("=")

state = secrets.token_urlsafe(24)

params = {
    "client_id": client_id,
    "redirect_uri": REDIRECT,
    "response_type": "code",
    "scope": SCOPE,
    "access_type": "offline",
    "prompt": "consent",
    "state": state,
    "code_challenge": challenge,
    "code_challenge_method": "S256"
}

auth_url = (
    "https://accounts.google.com/o/oauth2/v2/auth?"
    + urllib.parse.urlencode(params)
)

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        query = urllib.parse.parse_qs(
            urllib.parse.urlparse(self.path).query
        )

        if query.get("state", [""])[0] != state:
            self.server.result = {"error": "Invalid OAuth state"}
            message = "Invalid authorization state."
        elif "error" in query:
            self.server.result = {
                "error": query["error"][0]
            }
            message = "Google authorization was not completed."
        elif "code" in query:
            self.server.result = {
                "code": query["code"][0]
            }
            message = "AION authorization received. Return to Termux."
        else:
            self.server.result = {"error": "Missing authorization code"}
            message = "Missing authorization code."

        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(
            ("<h2>" + message + "</h2>").encode()
        )

    def log_message(self, *args):
        pass

print("=== AION YOUTUBE CONNECTOR ===")
print("Starting local OAuth callback...")

server = HTTPServer(("127.0.0.1", 8765), Handler)
server.timeout = 1
server.result = None

print("Opening Google authorization...")
try:
    subprocess.Popen(["termux-open-url", auth_url])
except Exception:
    print("\nOpen this URL in your browser:\n")
    print(auth_url)

deadline = time.time() + 300

while server.result is None and time.time() < deadline:
    server.handle_request()

server.server_close()

if not server.result:
    raise SystemExit("Authorization timed out. Run the script again.")

if "error" in server.result:
    raise SystemExit("OAuth error: " + server.result["error"])

print("Authorization code received. Exchanging securely...")

payload = urllib.parse.urlencode({
    "code": server.result["code"],
    "client_id": client_id,
    "client_secret": client_secret,
    "redirect_uri": REDIRECT,
    "grant_type": "authorization_code",
    "code_verifier": verifier
}).encode()

request = urllib.request.Request(
    "https://oauth2.googleapis.com/token",
    data=payload,
    headers={"Content-Type": "application/x-www-form-urlencoded"}
)

try:
    with urllib.request.urlopen(request, timeout=30) as response:
        token = json.loads(response.read())
except urllib.error.HTTPError as e:
    print("Google token exchange failed:", e.code)
    print(e.read().decode(errors="replace")[:1000])
    raise SystemExit(1)

if not token.get("access_token"):
    raise SystemExit("Google did not return an access token.")

TOKEN_FILE.write_text(json.dumps(token, indent=2))
TOKEN_FILE.chmod(0o600)

print("Access token saved securely.")

api_url = (
    "https://www.googleapis.com/youtube/v3/channels?"
    + urllib.parse.urlencode({
        "part": "snippet",
        "mine": "true"
    })
)

api_request = urllib.request.Request(
    api_url,
    headers={"Authorization": "Bearer " + token["access_token"]}
)

try:
    with urllib.request.urlopen(api_request, timeout=30) as response:
        result = json.loads(response.read())
except urllib.error.HTTPError as e:
    print("Channel lookup failed:", e.code)
    print(e.read().decode(errors="replace")[:1000])
    raise SystemExit(1)

items = result.get("items", [])

if not items:
    print("OAuth succeeded, but no YouTube channel was returned.")
    raise SystemExit(1)

channel = items[0]["snippet"]

print("\n=== YOUTUBE CONNECTION SUCCESSFUL ===")
print("Channel:", channel.get("title", "Unknown"))
print("Channel ID:", items[0]["id"])
print("AION scopes: channel read, video upload/manage, comment/caption management, analytics read")
print("Write/publish actions require human approval in AION.")
print("Token file:", TOKEN_FILE)
print("Publishing scope: ENABLED after OAuth consent")
