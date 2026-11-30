# KoalaTV Gemini Hourly Supervisor

- Checked: 2026-12-01T07:44:27.662265+08:00
- AI supervisor: Deterministic local fallback (Gemini unavailable)
- Overall status: attention
- Summary: Gemini unavailable; deterministic local checks completed. No hosted AI analysis ran.

## Findings
- [high] AI provider availability: Gemini failed: HTTPError: HTTP Error 503: Service Unavailable — Action: Configure a valid Gemini API key in GitHub Actions secrets.

## Automatic recovery attempts
- No safe transient retry was justified.

## Blockers
- Gemini failed: HTTPError: HTTP Error 503: Service Unavailable

## Next actions
- Continue collecting workflow, task, rights and release-gate evidence hourly.
- Restore Gemini access before claiming AI supervision.

## Provider fallback detail

Gemini failed: HTTPError: HTTP Error 503: Service Unavailable
