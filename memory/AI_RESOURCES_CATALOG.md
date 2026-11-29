# AION AI Resource Catalog

Last verified: 2026-11-29
Scope: free-tier-first resources; no permission to incur charges.

## Routing policy

- Keep `AION_ALLOW_PAID=false` as the default and fail closed when a provider/model is not explicitly verified as free.
- Prefer Gemini API `gemini-3.1-flash-lite` for general text and agent tasks when the account's free tier is available.
- Use OpenRouter `openrouter/free` as the dynamic fallback. It selects from currently available free models and can filter for supported capabilities. Do not hard-code a specific free model as a permanent fallback.
- Do not enable Groq, OpenAI, Anthropic, or any other provider merely because an API key exists. Check current model pricing and the account's billing state first.
- A provider's free tier may have quotas, throttling, regional restrictions, or account eligibility requirements. Treat HTTP 429/403 and quota errors as a provider failure; do not silently switch to a paid model.
- Do not store API keys in source files, reports, logs, or this catalog.

## Verified resources

### Google Gemini API

- Model: `gemini-3.1-flash-lite`
- Use: low-latency general text, agent planning, structured tasks.
- Google currently lists a free tier for text input/output on its pricing page. Availability and rate limits are account/project-specific.
- Official model details: https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/gemini/3-1-flash-lite
- Official API pricing: https://ai.google.dev/gemini-api/docs/pricing
- Before changing model IDs, check the official model list and pricing; do not assume a model appearing in a third-party catalog has a free Gemini API quota.

### OpenRouter

- Dynamic fallback: `openrouter/free`
- The free router selects from free-variant models available at request time and filters for supported capabilities such as tool calling, structured outputs, and image understanding.
- The free-model catalog changes over time. Discover models from the live catalog instead of pinning a single model name.
- Free variants have request limits; OpenRouter currently documents 20 requests/minute and 50 requests/day for free variants without a funded account. Provider-specific limits may also apply.
- Official free router: https://openrouter.ai/openrouter/free
- Official free-model catalog: https://openrouter.ai/collections/free-models/
- Official model metadata API: https://openrouter.ai/docs/api_reference/models
- Official chat-completions API: https://openrouter.ai/docs/api/api-reference/chat/create-a-chat-completion

### Groq

- Treat as unavailable in strict free-only mode unless the current Groq console explicitly shows a free allocation for the exact model and account.
- The current model catalog lists GPT-OSS 120B/20B with per-token prices; an API key alone is not proof of free usage.
- Official model catalog: https://console.groq.com/docs/models

### Local inference

- Ollama is useful on a separate computer/server with sufficient memory; it exposes an OpenAI-compatible API and can support local open-weight models.
- Do not assume it can run efficiently on the Huawei Nova 5T / Android 10 Termux device. Use it only when an external Ollama host is deliberately configured and reachable.
- Official updates: https://ollama.com/blog
- AION should keep local inference optional and must not download multi-gigabyte model weights automatically on a phone.

## AION implementation requirements

1. Keep provider routing separate from specialist roles. Every specialist should call the same safe router unless a capability requirement selects a compatible provider.
2. Add provider/model discovery as a read-only operation. Discovery must report model ID, input/output pricing, context limit, supported modalities, and retrieval timestamp when the provider exposes them.
3. A model is eligible for the free pool only when its current pricing metadata explicitly reports zero cost or the provider's official free-tier policy covers the exact model. Unknown pricing means blocked.
4. For OpenRouter, prefer the dynamic `openrouter/free` route; optionally inspect the live models endpoint for capability-aware choices. Never choose a paid model as fallback.
5. Use bounded retries for 429 and transient 5xx/network failures, respect Retry-After when available, and stop retrying permanent authentication, permission, or billing errors.
6. Record provider, model ID, attempt count, latency, and sanitized error category in reports. Never log secrets or full authorization headers.
7. Add smoke tests with mocked HTTP responses for free-only enforcement, unknown/paid model rejection, provider fallback, 429 retry behavior, empty responses, and malformed provider payloads.
8. Keep rendering tools (FFmpeg/espeak-ng) independent of LLM selection. A successful text response is not proof that a video rendered or passed review.
9. Do not let model discovery or routing trigger publishing, uploads, account changes, or paid billing.

## Refresh procedure

Re-check the official pricing/model pages before changing defaults. Save a dated catalog revision and tests. Do not automatically upgrade a production model just because a newer model appears; verify API compatibility, free eligibility, context limits, output limits, and regression tests first.
