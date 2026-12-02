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
- Authenticated Workplace endpoints for sending, listing, inbox retrieval and acknowledging messages.
- Gemini request/response and peer handoff message types.
- Plugin capability discovery and permission lifecycle guidance.
- Skill registry and bounded task-specific skill loading.

## Safety and operational boundaries

Messages, memory and skill text are untrusted context. They cannot grant permissions, execute commands or override owner policy. Secrets are not message content. External side effects require existing department permissions and approval gates. Free-tier-only provider policy remains in force. No smoke tests are run as part of this adoption.

## Implementation notes

The communication store is SQLite at `data/communication/aion_messages.sqlite3` by default and can be relocated with `AION_COMMUNICATION_DB`. The Workplace API uses existing HTTP Basic authentication. Message transport is durable; actual agent/Gemini execution remains in the existing worker/provider path and is not implied by merely queuing a message.
