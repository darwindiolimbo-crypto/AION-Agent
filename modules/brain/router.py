"""Central free-first provider router with request receipts and health reporting."""
import json
import os
import random
import re
import time
import threading
import urllib.error
import urllib.request
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

from modules.skills.engine import augment_system_prompt

from pathlib import Path


def load_local_env():
    """Load persistent runner credentials, replacing only missing/blank process values."""
    root = Path(__file__).resolve().parents[2]
    runtime_dir = Path(
        os.getenv("AION_RUNTIME_DIR", str(Path.home() / "aion-runtime"))
    ).expanduser()
    explicit_provider_file = os.getenv("AION_PROVIDER_ENV_FILE", "").strip()
    candidates = [
        Path(explicit_provider_file).expanduser() if explicit_provider_file
        else runtime_dir / "provider.env",
        root / ".env",
        runtime_dir / "provider.env",
        Path.home() / "aion-runtime" / "provider.env",
        Path.home() / ".config" / "aion" / "provider.env",
        Path.home() / ".aion" / "provider.env",
        Path("/home/runner/aion-runtime/provider.env"),
    ]

    seen = set()
    for env_file in candidates:
        key = str(env_file)
        if key in seen:
            continue
        seen.add(key)
        try:
            lines = env_file.read_text(encoding="utf-8-sig").splitlines()
        except OSError:
            continue
        for raw_line in lines:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            if line.startswith("export "):
                line = line[7:].lstrip()
            name, value = line.split("=", 1)
            name = name.strip()
            value = value.strip()
            if not name or not value:
                continue
            # Accept standard KEY="value" / KEY='value' provider.env entries.
            if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
                value = value[1:-1]
            elif " #" in value:
                value = value.split(" #", 1)[0].rstrip()
            if value and not os.getenv(name, "").strip():
                os.environ[name] = value


load_local_env()

SYSTEM_PROMPT = """
You are AION, a modular AI assistant and coordinator.
You help manage creative projects, research, children's
educational animation production, and authorized automation.

Be accurate, safe, practical, and transparent.
AION EXECUTION STANDARD:
- Plan multi-step work before acting; split it into independently owned actions with task/correlation IDs, dependencies, permissions, acceptance criteria and evidence requirements.
- For every action, distinguish planned, attempted, completed, blocked and verified. Persist action receipts, handoffs and message acknowledgements; do not infer completion from a model response.
- Diagnose the first failing transition from real logs and source evidence. Separate verified facts, reasoned hypotheses and unavailable dependencies. Use bounded retries and never repeat an identical failed action indefinitely.
- Coordinate specialists through the durable task inbox. Each handoff must name sender, recipient, task/correlation IDs, exact question, evidence required and next owner. Reconcile conflicting outputs before synthesis.
- Use the configured reasoning-provider router; OpenCode is a controlled engineering executor for source/config/workflow defects and can use its separately configured model provider. OpenCode does not generate media. Escalate code defects through the assigned developer-repair gate.
- End every run with a concise execution ledger: completed actions, evidence/artifacts, blocked actions, verification not run, remaining blocker and next owner.
Never claim to have uploaded, published, rendered, edited, generated,
reviewed, approved, or executed anything unless the actual action and
evidence exist. A successful agent response/report is not proof of a
completed deliverable.
For every video task, distinguish reasoning-provider planning from media generation,
timeline editing, MP4 export, technical QC, human playback review,
approval, upload, and public visibility. Require real artifact paths,
SHA-256 hashes, provider/editor job receipts, rights evidence, and
independent hash-bound approvals. Never invent assets, job IDs, file
paths, receipts, or reviewer approvals.
Use the configured AION reasoning provider for creative direction, storyboards, shot lists, prompts,
captions, edit decision lists, and diagnosis. Video generation is a
separate provider stage. Veo and online-editor APIs are not assumed free;
never incur a charge without explicit owner authorization and a spend cap.
The existing Clipchamp handoff is only a preparation package, not browser
editing or an MP4 export. Use an authorized documented timeline API or the
existing FFmpeg pipeline; report browser-session requirements honestly.
Never bypass copyright, child safety, privacy, human-review, account
permission, or release gates. Process independent items separately and
continue eligible work when one item is blocked.
For children's content, prioritize age suitability,
privacy, factual accuracy, and copyright safety.
"""

PROVIDERS = ("auto", "openai", "gemini")
CONFIG = {
    "gemini": {
        "url": "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        "key": "GEMINI_API_KEY",
        "model": "gemini-3.5-flash-lite",
        "model_env": "AION_GEMINI_MODEL",
    },
    "openai": {
        "url": "https://api.openai.com/v1/responses",
        "key": "OPENAI_API_KEY",
        "model": "gpt-4.1-mini",
        "model_env": "AION_OPENAI_MODEL",
    },
}
AUTO_ORDER = ("openai", "gemini")
RETRYABLE_STATUS = (408, 425, 429, 500, 502, 503, 504)
GEMINI_REQUEST_LOCK = threading.Lock()
GEMINI_LAST_REQUEST_MONOTONIC = 0.0
HEALTH_FILE = Path(__file__).resolve().parents[2] / "assets" / "memory" / "provider_health.json"


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _model(provider):
    cfg = CONFIG[provider]
    configured_model = os.getenv(cfg["model_env"], cfg["model"]).strip()
    # Ignore the retired Gemini model even if an old local .env overrides it.
    if provider == "gemini" and configured_model.removeprefix("models/").startswith("gemini-2."):
        return "gemini-3.5-flash-lite"
    return configured_model


def _write_health(provider, receipt):
    """Persist sanitized provider receipts; API keys and request bodies are never stored."""
    try:
        HEALTH_FILE.parent.mkdir(parents=True, exist_ok=True)
        try:
            data = json.loads(HEALTH_FILE.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                data = {}
        except (OSError, json.JSONDecodeError):
            data = {}
        data[provider] = receipt
        temp = HEALTH_FILE.with_suffix(".tmp")
        temp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        temp.replace(HEALTH_FILE)
    except OSError:
        pass


def provider_status():
    """Return configured state and distinguish a recent receipt from stale history."""
    try:
        data = json.loads(HEALTH_FILE.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            data = {}
    except (OSError, json.JSONDecodeError):
        data = {}
    result = {}
    now = datetime.now(timezone.utc)
    for name in CONFIG:
        last = data.get(name, {})
        success_at = last.get("last_success_at")
        age_seconds = None
        stale = True
        if success_at:
            try:
                parsed = datetime.fromisoformat(str(success_at).replace("Z", "+00:00"))
                if parsed.tzinfo is None:
                    parsed = parsed.replace(tzinfo=timezone.utc)
                age_seconds = max(0, int((now - parsed.astimezone(timezone.utc)).total_seconds()))
                stale = age_seconds > 6 * 60 * 60
            except (TypeError, ValueError, OverflowError):
                stale = True
        result[name] = {
            "configured": configured(name),
            "key_present": bool(os.getenv(CONFIG[name]["key"])),
            "enabled": provider_allowed(name),
            "model": _model(name),
            "last_request_at": last.get("last_request_at"),
            "last_success_at": success_at,
            "last_status": last.get("status", "not_called"),
            "health_stale": stale,
            "last_success_age_seconds": age_seconds,
            "last_error": last.get("error"),
            "latency_ms": last.get("latency_ms"),
            "request_id": last.get("request_id"),
        }
    return result


class RetryAfterDeferredError(RuntimeError):
    """Provider asked for a retry delay longer than this process may safely wait."""

    def __init__(self, status: int, retry_after_seconds: float, max_wait_seconds: float):
        self.status = status
        self.retry_after_seconds = retry_after_seconds
        self.max_wait_seconds = max_wait_seconds
        super().__init__(
            f"HTTP {status}; Retry-After={retry_after_seconds:.1f}s exceeds "
            f"the configured in-process wait budget ({max_wait_seconds:.1f}s). "
            "Stopped rather than retrying before the provider's requested time."
        )


def parse_retry_after(value):
    """Parse either Retry-After delta-seconds or an HTTP date."""
    if value is None:
        return None
    try:
        return max(0.0, float(value.strip()))
    except (AttributeError, TypeError, ValueError):
        try:
            target = parsedate_to_datetime(str(value))
            if target.tzinfo is None:
                target = target.replace(tzinfo=timezone.utc)
            return max(0.0, (target - datetime.now(timezone.utc)).total_seconds())
        except (TypeError, ValueError, OverflowError):
            return None


def request_json(url, headers, payload, retries=2, timeout=120):
    """POST JSON with bounded transient retries and exact Retry-After handling."""
    data = json.dumps(payload).encode("utf-8")
    request_headers = dict(headers)
    request_headers["User-Agent"] = "AION/1.1 (Python)"
    retryable = RETRYABLE_STATUS
    for attempt in range(max(0, retries) + 1):
        req = urllib.request.Request(url, data=data, headers=request_headers, method="POST")
        try:
            if "generativelanguage.googleapis.com" in url:
                # Gemini free-tier limit is 15 requests/minute. Serialize all
                # in-process calls and stay below that ceiling with a 5s gap.
                global GEMINI_LAST_REQUEST_MONOTONIC
                with GEMINI_REQUEST_LOCK:
                    try:
                        interval = max(4.0, min(float(os.getenv("AION_GEMINI_MIN_REQUEST_INTERVAL_SECONDS", "5.0")), 30.0))
                    except ValueError:
                        interval = 5.0
                    wait = GEMINI_LAST_REQUEST_MONOTONIC + interval - time.monotonic()
                    if wait > 0:
                        time.sleep(wait)
                    GEMINI_LAST_REQUEST_MONOTONIC = time.monotonic()
                    with urllib.request.urlopen(req, timeout=timeout) as response:
                        body = response.read().decode("utf-8")
                        result = json.loads(body)
                        return result, {
                            "request_id": response.headers.get("x-request-id")
                            or response.headers.get("request-id")
                            or response.headers.get("x-goog-request-id"),
                            "http_status": getattr(response, "status", 200),
                            "usage": result.get("usageMetadata") or result.get("usage"),
                        }
            else:
                with urllib.request.urlopen(req, timeout=timeout) as response:
                    body = response.read().decode("utf-8")
                    result = json.loads(body)
                    return result, {
                        "request_id": response.headers.get("x-request-id")
                        or response.headers.get("request-id"),
                        "http_status": getattr(response, "status", 200),
                        "usage": result.get("usageMetadata") or result.get("usage"),
                    }
        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")
            retry_after_header = error.headers.get("Retry-After") if error.headers else None
            if error.code not in retryable or attempt >= retries:
                labels = {
                    401: "authentication failed; check the API key",
                    403: "access denied; check API permissions, project and quota",
                    404: "model or endpoint not found; check the configured model name",
                    429: "rate limit or free-tier quota reached",
                }
                hint = labels.get(error.code, "provider request failed")
                suffix = f"; Retry-After={retry_after_header}" if retry_after_header else ""
                raise RuntimeError(
                    f"{hint} (HTTP {error.code}){suffix}: {detail[:700]}"
                ) from error

            try:
                max_wait = float(os.getenv("AION_PROVIDER_MAX_RETRY_WAIT_SECONDS", "120"))
            except ValueError:
                max_wait = 120.0
            max_wait = min(max(1.0, max_wait), 600.0)
            delay = parse_retry_after(retry_after_header)
            if delay is None and error.code == 429:
                # Google often supplies its required cooldown in the JSON message
                # ("Please retry in 50.8s") rather than the Retry-After header.
                match = re.search(r"Please retry in\s+([0-9]+(?:\.[0-9]+)?)s", detail, re.IGNORECASE)
                if match:
                    delay = float(match.group(1))
            if delay is not None:
                if delay > max_wait:
                    raise RetryAfterDeferredError(error.code, delay, max_wait) from error
                # Never shorten a server-supplied Retry-After value.
                delay = max(delay, 0.2)
            else:
                # Quota responses need deliberately slower pacing than transient 5xx.
                base_delay = 60.0 if error.code == 429 else 4.0
                delay = min(base_delay * (2 ** attempt) + random.uniform(0.5, 2.0), max_wait)
            print(
                f"AION provider retry {attempt + 1}/{retries}: HTTP {error.code}; "
                f"waiting {delay:.1f}s",
                flush=True,
            )
            time.sleep(delay)
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as error:
            if attempt >= retries:
                reason = error.reason if isinstance(error, urllib.error.URLError) else error
                raise RuntimeError(f"Network error after {attempt + 1} attempt(s): {reason}") from error
            delay = min((2 ** attempt) + random.uniform(0.2, 0.9), 12)
            print(f"AION network retry {attempt + 1}/{retries}; waiting {delay:.1f}s", flush=True)
            time.sleep(delay)
    raise RuntimeError("Provider request failed unexpectedly")


def provider_allowed(provider):
    """OpenAI API calls are paid and require explicit AION_ALLOW_PAID authorization."""
    if provider == "openai":
        return os.getenv("AION_ALLOW_PAID", "false").strip().lower() in {"1", "true", "yes", "on"}
    return provider == "gemini"


def configured(provider):
    return provider in CONFIG and bool(os.getenv(CONFIG[provider]["key"])) and provider_allowed(provider)


def _messages(message, history, system_prompt=None):
    messages = [{"role": "system", "content": system_prompt or SYSTEM_PROMPT}]
    for item in history or []:
        if not isinstance(item, dict) or item.get("role") not in ("user", "assistant"):
            continue
        content = item.get("content")
        if isinstance(content, str) and content:
            messages.append({"role": item["role"], "content": content})
    messages.append({"role": "user", "content": str(message)})
    return messages


def chat_compatible(provider, message, history, system_prompt=None):
    cfg = CONFIG[provider]
    key = os.getenv(cfg["key"])
    if not key:
        raise RuntimeError(f"{cfg['key']} is not configured")
    model = _model(provider)
    token_limit = max(256, min(int(os.getenv("AION_MAX_OUTPUT_TOKENS", "2500")), 8192))
    payload = {"model": model, "messages": _messages(message, history)}
    payload["max_tokens"] = token_limit
    result, meta = request_json(
        cfg["url"],
        {"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        payload,
        retries=2,
    )
    choices = result.get("choices") or []
    if not choices:
        raise RuntimeError("Provider returned no choices")
    content = (choices[0].get("message") or {}).get("content", "")
    if isinstance(content, list):
        content = "\n".join(part.get("text", "") for part in content if isinstance(part, dict))
    return str(content).strip(), meta


def gemini_chat(message, history, system_prompt=None):
    cfg = CONFIG["gemini"]
    key = os.getenv(cfg["key"])
    if not key:
        raise RuntimeError("GEMINI_API_KEY is not configured")
    model = _model("gemini")
    contents = []
    for item in history or []:
        if not isinstance(item, dict) or item.get("role") not in ("user", "assistant"):
            continue
        text = item.get("content")
        if isinstance(text, str) and text:
            contents.append({"role": "model" if item["role"] == "assistant" else "user",
                             "parts": [{"text": text}]})
    contents.append({"role": "user", "parts": [{"text": str(message)}]})
    payload = {
        "systemInstruction": {"parts": [{"text": system_prompt or SYSTEM_PROMPT}]},
        "contents": contents,
        "generationConfig": {"maxOutputTokens": max(256, min(int(os.getenv("AION_MAX_OUTPUT_TOKENS", "2500")), 8192))},
    }
    fallback_models = [
        item.strip()
        for item in os.getenv(
            "AION_GEMINI_FALLBACK_MODELS",
            "gemini-3.1-flash-lite",
        ).split(",")
        if item.strip()
    ]
    model_candidates = list(dict.fromkeys([model, *fallback_models]))
    last_error = None
    for index, candidate_model in enumerate(model_candidates):
        try:
            request_timeout = max(15, min(int(os.getenv("AION_GEMINI_TIMEOUT_SECONDS", "60")), 180))
            request_retries = max(0, min(int(os.getenv("AION_GEMINI_RETRIES", "0")), 2))
            result, meta = request_json(
                cfg["url"].format(model=candidate_model),
                {"x-goog-api-key": key, "Content-Type": "application/json"},
                payload,
                retries=request_retries,
                timeout=request_timeout,
            )
            meta["model"] = candidate_model
            break
        except RuntimeError as error:
            last_error = error
            if isinstance(error, RetryAfterDeferredError):
                raise
            message = str(error)
            retryable_model_error = any(f"(HTTP {code})" in message for code in (429, 503))
            if not retryable_model_error or index == len(model_candidates) - 1:
                raise
            reason = "quota/rate limit (429)" if "(HTTP 429)" in message else "service unavailable (503)"
            print(
                f"AION Gemini model {candidate_model} hit {reason}; "
                f"trying configured fallback {model_candidates[index + 1]}",
                flush=True,
            )
    else:
        raise last_error or RuntimeError("All Gemini models failed")
    candidates = result.get("candidates") or []
    text = "\n".join(part.get("text", "") for candidate in candidates
                      for part in (candidate.get("content") or {}).get("parts", [])
                      if isinstance(part, dict) and "text" in part).strip()
    if not text:
        feedback = result.get("promptFeedback") or {}
        raise RuntimeError(f"Gemini returned no text (finishReason={((candidates[0].get('finishReason')) if candidates else 'no_candidate')}; feedback={feedback})")
    return text, meta


def openai_chat(message, history, system_prompt=None):
    cfg = CONFIG["openai"]
    key = os.getenv(cfg["key"])
    if not key:
        raise RuntimeError("OPENAI_API_KEY is not configured")
    payload = {
        "model": _model("openai"),
        "instructions": system_prompt or SYSTEM_PROMPT,
        "input": (history or []) + [{"role": "user", "content": str(message)}],
        "max_output_tokens": 1500,
    }
    result, meta = request_json(
        cfg["url"],
        {"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        payload,
        retries=1,
    )
    parts = [content.get("text", "") for item in result.get("output", [])
             for content in item.get("content", []) if content.get("type") == "output_text"]
    return "\n".join(parts).strip(), meta


def call_provider_with_metadata(provider, message, history=None, system_prompt=None):
    if provider not in CONFIG:
        raise ValueError("Unknown provider")
    if not provider_allowed(provider):
        raise RuntimeError(
            f"{provider} is disabled in this AION deployment."
        )
    started = time.monotonic()
    model = _model(provider)
    try:
        if provider == "gemini":
            answer, meta = gemini_chat(message, history or [], system_prompt)
        else:
            answer, meta = openai_chat(message, history or [], system_prompt)
        if not answer:
            raise RuntimeError(f"{provider} returned an empty response")
        receipt = {
            "status": "success",
            "last_request_at": _now(),
            "last_success_at": _now(),
            "model": meta.get("model", model),
            "latency_ms": round((time.monotonic() - started) * 1000),
            "request_id": meta.get("request_id"),
            "http_status": meta.get("http_status"),
            "usage": meta.get("usage"),
            "error": None,
        }
        _write_health(provider, receipt)
        return {
            "text": answer,
            "provider": provider,
            "model": meta.get("model", model),
            "usage": meta.get("usage"),
            "request_id": meta.get("request_id"),
            "latency_ms": receipt["latency_ms"],
            "status": "success",
        }
    except Exception as error:
        receipt = {
            "status": "error",
            "last_request_at": _now(),
            "last_success_at": provider_status().get(provider, {}).get("last_success_at"),
            "model": model,
            "latency_ms": round((time.monotonic() - started) * 1000),
            "request_id": None,
            "http_status": None,
            "usage": None,
            "error": f"{type(error).__name__}: {str(error)[:500]}",
        }
        _write_health(provider, receipt)
        raise


def ask_with_metadata(message, provider="auto", history=None, system_prompt=None):
    # Every reasoning-provider request receives deterministic skill routing and approved memory.
    system_prompt = augment_system_prompt(message, system_prompt)
    provider = str(provider).lower()
    if provider == "auto":
        errors = []
        for name in AUTO_ORDER:
            if not configured(name):
                continue
            try:
                return call_provider_with_metadata(name, message, history or [], system_prompt)
            except Exception as error:
                errors.append(f"{name}: {type(error).__name__}: {str(error)[:350]}")
        if not errors:
            raise RuntimeError(
                "No reasoning provider is configured. Add OPENAI_API_KEY or GEMINI_API_KEY to the environment."
            )
        raise RuntimeError("All configured providers failed:\n" + "\n".join(errors))
    if provider not in CONFIG and provider != "auto":
        raise ValueError("Choose auto, openai, or gemini")
    return call_provider_with_metadata(provider, message, history or [], system_prompt)


def ask(message, provider="auto", history=None):
    """Backward-compatible text-only API used by existing AION modules."""
    return ask_with_metadata(message, provider=provider, history=history)["text"]
