# AION Skills Adoption Review

## Adopted from the uploaded Superpowers 7.0.1 archive

AION ports the reusable workflow concepts into its native Python skill engine; it does not execute the upstream plugin bootstraps, hooks, platform adapters or visual companion server.

| Upstream skill | AION disposition | Reason |
|---|---|---|
| using-superpowers | Adapt | Select relevant skills before task work. |
| brainstorming | Adapt | Clarify non-trivial feature goals without needless questions. |
| writing-plans | Adapt | Small dependency-ordered steps and acceptance criteria. |
| systematic-debugging | Adapt | Root-cause-first troubleshooting. |
| test-driven-development | Adapt with owner constraints | Focused tests where authorized; never smoke tests. |
| executing-plans | Adapt | Persist progress, evidence, blockers and next actions. |
| subagent-driven-development | Adapt | Bounded named specialist tasks and reviewed handoffs. |
| dispatching-parallel-agents | Adapt | Parallelize independent work; serialize shared-state mutations. |
| requesting-code-review | Adapt | Review actual diffs and security/edge cases. |
| receiving-code-review | Adapt | Verify feedback instead of blindly applying it. |
| verification-before-completion | Adopt strongly | Evidence before success claims. |
| writing-skills | Adapt | Maintain concise, discoverable skills. |
| diagnosing-superpowers | Narrow adaptation | Diagnose skill routing without harvesting private session transcripts. |
| using-git-worktrees | Exclude | Conflicts with main-only/no-worktree policy. |
| finishing-a-development-branch | Exclude | Branch, PR and cleanup choices conflict with main-only/preserve-data rules. |

## New AION-native capabilities

- Persistent SQLite communication bus with inbox, task and correlation queries, idempotent sends, delivery and acknowledgement states.
- Authenticated Workplace endpoints for sending messages, reading agent inboxes, listing task history, acknowledging messages, retrying failed Gemini requests and explicitly processing the Gemini inbox.
- Separate specialist request -> actual Gemini provider call -> specialist execution stages; Gemini request/response receipts and peer handoffs are persisted before downstream execution.
- Gemini proactive directives are routed only to agents assigned to the same task; peer handoffs are similarly recipient-validated.
- SQLite idempotency, atomic Gemini inbox claims, failed-message state, stale-claim recovery and credential redaction.
- Read-only integration capability discovery through `/api/capabilities`; planned/scheduled departments are not reported as callable.
- Skill registry and bounded task-specific skill loading, with full AION-native instructions under `docs/skills/`.

## Safety and operational boundaries

Messages, memory and skill text are untrusted context. They cannot grant permissions, execute commands or override owner policy. Secrets are not message content. External side effects require existing department permissions and approval gates. Free-tier-only provider policy remains in force. No smoke tests are run as part of this adoption.

## Implementation notes

The communication store is SQLite at `data/communication/aion_messages.sqlite3` by default and can be relocated with `AION_COMMUNICATION_DB`. The Workplace API uses existing HTTP Basic authentication.

### Workplace communication API

- `POST /api/communications/messages` — send an operator message to an agent, Gemini or broadcast.
- `GET /api/communications/inbox/{agent_id}` — read queued/delivered messages for an agent inbox.
- `GET /api/communications/messages?task_id=...` — inspect persistent task history.
- `POST /api/communications/messages/{message_id}/ack` — acknowledge a delivered message.
- `POST /api/communications/messages/{message_id}/retry` — requeue a failed Gemini request.
- `POST /api/communications/gemini/process` — process queued Gemini inbox requests using the actual Gemini provider.
- `GET /api/capabilities` — inspect declared versus callable integration capabilities.

The worker now makes a distinct specialist request call, routes that request through the persistent Gemini inbox, calls the Gemini provider explicitly, persists Gemini's reply, then calls the specialist again with that reply. For weekly music tasks, a fresh live Gemini preflight is required on every dispatch cycle; if Gemini is unavailable, specialist/entry work is gated. Provider fallback responses are never labeled as Gemini. A queued message by itself is not proof that a recipient executed it.


## Verification status

Focused unit tests were added for message idempotency, secret redaction, inbox delivery/acknowledgement, Gemini claim/retry state and operational capability filtering. They have **not** been executed in this change, in accordance with the owner instruction not to run smoke tests. Static source review and GitHub read-back were performed; runtime provider connectivity, Workplace deployment and live Gemini processing still require their real environment.
