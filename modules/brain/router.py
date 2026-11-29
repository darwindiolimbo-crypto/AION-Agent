import json
import os
import urllib.request
import urllib.error

from pathlib import Path

def load_local_env():
    env_file = Path(__file__).resolve().parents[2] / ".env"
    try:
        for line in env_file.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            name, value = line.split("=", 1)
            name = name.strip()
            if name and name not in os.environ:
                os.environ[name] = value.strip()
    except OSError:
        pass

load_local_env()
import time
import random

SYSTEM_PROMPT = """
You are AION, a modular AI assistant and coordinator.
You help manage creative projects, research, children's
educational animation production, and authorized automation.

Be accurate, safe, practical, and transparent.
Never claim to have uploaded, published, or executed
anything unless it has actually been completed.
For children's content, prioritize age suitability,
privacy, factual accuracy, and copyright safety.
"""

PROVIDERS = ("auto", "groq", "openrouter", "gemini", "openai")

CONFIG = {
    "groq": {
        "url": "https://api.groq.com/openai/v1/chat/completions",
        "key": "GROQ_API_KEY",
        "model": "openai/gpt-oss-120b",
        "model_env": "AION_GROQ_MODEL",
    },
    "openrouter": {
        "url": "https://openrouter.ai/api/v1/chat/completions",
        "key": "OPENROUTER_API_KEY",
        "model": "openrouter/free",
        "model_env": "AION_OPENROUTER_MODEL",
    },
    "gemini": {
        "url": "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        "key": "GEMINI_API_KEY",
        "model": "gemini-3.1-flash-lite",
        "model_env": "AION_GEMINI_MODEL",
    },
    "openai": {
        "url": "https://api.openai.com/v1/responses",
        "key": "OPENAI_API_KEY",
        "model": "gpt-4.1-mini",
        "model_env": "AION_OPENAI_MODEL",
    },
}

AUTO_ORDER = ("gemini", "openrouter", "groq", "openai")


def request_json(url, headers, payload, retries=0, timeout=120):
    data = json.dumps(payload).encode("utf-8")
    headers = dict(headers)
    headers["User-Agent"] = "AION/1.0 (Python; Android)"
    req = urllib.request.Request(
        url, data=data, headers=headers, method="POST"
    )

    retryable_statuses = (429, 500, 502, 503, 504)

    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as response:
                return json.loads(response.read().decode("utf-8"))

        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")

            if error.code not in retryable_statuses or attempt >= retries:
                raise RuntimeError(
                    f"HTTP {error.code}: {detail[:1000]}"
                ) from error

            reason = f"HTTP {error.code}"

        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as error:
            if attempt >= retries:
                if isinstance(error, urllib.error.URLError):
                    reason = error.reason
                else:
                    reason = error

                raise RuntimeError(
                    f"Network error after {attempt + 1} attempt(s): {reason}"
                ) from error

            reason = str(error)

        delay = min(2 ** attempt + random.uniform(0.1, 0.8), 8)
        print(
            f"Gemini/network retry {attempt + 1}/{retries}: "
            f"{reason}. Waiting {delay:.1f}s...",
            flush=True,
        )
        time.sleep(delay)

    raise RuntimeError("Request failed unexpectedly")


def provider_allowed(provider):
    # Paid providers/models are blocked unless explicitly authorized.
    allow_paid = os.getenv("AION_ALLOW_PAID", "false").strip().lower()
    if allow_paid in ("1", "true", "yes", "on"):
        return True

    # Strict free-only default: permit only OpenRouter's free router.
    if provider == "gemini":
        model = os.getenv(
            CONFIG["gemini"]["model_env"],
            CONFIG["gemini"]["model"]
        ).strip()
        return model == "gemini-3.1-flash-lite"

    if provider == "openrouter":
        model = os.getenv(
            CONFIG["openrouter"]["model_env"],
            CONFIG["openrouter"]["model"]
        ).strip()
        return model == "openrouter/free"

    return False


def configured(provider):
    return bool(os.getenv(CONFIG[provider]["key"])) and provider_allowed(provider)


def chat_compatible(provider, message, history):
    cfg = CONFIG[provider]
    key = os.getenv(cfg["key"])
    if not key:
        raise RuntimeError(f"{cfg['key']} is not configured")

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages.extend(history or [])
    messages.append({"role": "user", "content": message})

    payload = {
        "model": os.getenv(cfg["model_env"], cfg["model"]),
        "messages": messages,
        "max_tokens": 1500,
    }

    headers = {
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
    }

    if provider == "openrouter":
        headers["X-Title"] = "AION AI Assistant"

    result = request_json(cfg["url"], headers, payload)
    choices = result.get("choices", [])
    if not choices:
        raise RuntimeError("Provider returned no choices")

    content = choices[0].get("message", {}).get("content", "")
    if isinstance(content, list):
        content = "\n".join(
            part.get("text", "")
            for part in content
            if isinstance(part, dict)
        )

    return str(content).strip()


def gemini_chat(message, history):
    cfg = CONFIG["gemini"]
    key = os.getenv(cfg["key"])
    if not key:
        raise RuntimeError("GEMINI_API_KEY is not configured")

    model = os.getenv(cfg["model_env"], cfg["model"])
    url = cfg["url"].format(model=model)

    contents = []
    for item in history or []:
        role = "model" if item["role"] == "assistant" else "user"
        contents.append({
            "role": role,
            "parts": [{"text": item["content"]}],
        })

    contents.append({
        "role": "user",
        "parts": [{"text": message}],
    })

    payload = {
        "systemInstruction": {
            "parts": [{"text": SYSTEM_PROMPT}],
        },
        "contents": contents,
        "generationConfig": {"maxOutputTokens": 1500},
    }

    result = request_json(
        url,
        {
            "x-goog-api-key": key,
            "Content-Type": "application/json",
        },
        payload,
        retries=2,
        timeout=150,
    )

    return "\n".join(
        part.get("text", "")
        for candidate in result.get("candidates", [])
        for part in candidate.get("content", {}).get("parts", [])
        if "text" in part
    ).strip()


def openai_chat(message, history):
    cfg = CONFIG["openai"]
    key = os.getenv(cfg["key"])
    if not key:
        raise RuntimeError("OPENAI_API_KEY is not configured")

    payload = {
        "model": os.getenv(cfg["model_env"], cfg["model"]),
        "instructions": SYSTEM_PROMPT,
        "input": (history or []) + [
            {"role": "user", "content": message}
        ],
        "max_output_tokens": 1500,
    }

    result = request_json(
        cfg["url"],
        {
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        },
        payload,
    )

    parts = []
    for item in result.get("output", []):
        for content in item.get("content", []):
            if content.get("type") == "output_text":
                parts.append(content.get("text", ""))

    return "\n".join(parts).strip()


def call_provider(provider, message, history):
    if provider not in CONFIG:
        raise ValueError("Unknown provider")

    if not provider_allowed(provider):
        raise RuntimeError(
            f"{provider} is blocked by AION free-only safety mode. "
            "Check account billing and explicitly authorize paid access "
            "before enabling it."
        )

    if provider in ("groq", "openrouter"):
        return chat_compatible(provider, message, history)
    if provider == "gemini":
        return gemini_chat(message, history)
    if provider == "openai":
        return openai_chat(message, history)
    raise ValueError("Unknown provider")


def ask(message, provider="auto", history=None):
    provider = provider.lower()

    if provider == "auto":
        errors = []
        for name in AUTO_ORDER:
            if not configured(name):
                continue
            try:
                answer = call_provider(name, message, history or [])
                if answer:
                    return answer
                errors.append(f"{name}: empty response")
            except Exception as error:
                errors.append(f"{name}: {error}")

        if not errors:
            raise RuntimeError(
                "No AI provider configured. Add at least one API key."
            )
        raise RuntimeError("All configured providers failed:\n" +
                           "\n".join(errors))

    if provider not in PROVIDERS or provider == "auto":
        raise ValueError("Choose auto, groq, openrouter, gemini or openai")

    answer = call_provider(provider, message, history or [])
    if not answer:
        raise RuntimeError(f"{provider} returned an empty response")
    return answer
