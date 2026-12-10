# KoalaTV Gemini Hourly Supervisor — PROVIDER BLOCKED

- Checked: 2026-12-10T10:45:42.941109+00:00
- Error: RuntimeError: provider request failed (HTTP 503): {
  "error": {
    "code": 503,
    "message": "This model is currently experiencing high demand. Spikes in demand are usually temporary. Please try again later.",
    "status": "UNAVAILABLE"
  }
}

- No Gemini analysis or automated recovery was performed in this run.
- GEMINI_API_KEY is present; this is a Gemini provider/service failure, not a missing-secret error. Retry after the provider recovers.
