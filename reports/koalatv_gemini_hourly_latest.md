# KoalaTV Gemini Hourly Supervisor

- Checked: 2026-11-30T13:11:46.798446+08:00
- AI supervisor: Deterministic local fallback (hosted AI unavailable)
- Overall status: attention
- Summary: Hosted AI providers unavailable; deterministic local checks completed. Gemini analysis did not run.

## Findings
- [high] AI provider availability: GEMINI_API_KEY is not configured; OpenRouter free fallback failed: RuntimeError: All discovered OpenRouter free models failed: baidu/ernie-5.5-flash-preview:free: JSONDecodeError: Unterminated string starting at: line 65 column 5 (char 5905) | liquid/lfm-3-1.7b:free: RuntimeError: empty content; finish_reason=length; message_keys=['content', 'reasoning', 'reasoning_details', 'refusal', 'role']; error=None | particle-ai/particle-1:free: JSONDecodeError: Unterminated string star — Action: Configure a valid GEMINI_API_KEY (or GOOGLE_API_KEY) secret and verify the free fallback route. Do not report Gemini as active until a Gemini request succeeds.

## Automatic recovery attempts
- No safe transient retry was justified.

## Blockers
- GEMINI_API_KEY is not configured
- OpenRouter free fallback failed: RuntimeError: All discovered OpenRouter free models failed: baidu/ernie-5.5-flash-preview:free: JSONDecodeError: Unterminated string starting at: line 65 column 5 (char 5905) | liquid/lfm-3-1.7b:free: RuntimeError: empty content; finish_reason=length; message_keys=['content', 'reasoning', 'reasoning_details', 'refusal', 'role']; error=None | particle-ai/particle-1:free: JSONDecodeError: Unterminated string star

## Next actions
- Continue collecting workflow, task, rights and release-gate evidence hourly.
- Restore Gemini credentials or a functioning free AI fallback.

## Provider fallback detail

GEMINI_API_KEY is not configured; OpenRouter free fallback failed: RuntimeError: All discovered OpenRouter free models failed: baidu/ernie-5.5-flash-preview:free: JSONDecodeError: Unterminated string starting at: line 65 column 5 (char 5905) | liquid/lfm-3-1.7b:free: RuntimeError: empty content; finish_reason=length; message_keys=['content', 'reasoning', 'reasoning_details', 'refusal', 'role']; error=None | particle-ai/particle-1:free: JSONDecodeError: Unterminated string star
