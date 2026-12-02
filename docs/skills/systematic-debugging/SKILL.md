---
name: systematic-debugging
description: Use when AION tasks, agents, providers, integrations, renderers or deployments fail.
---
# AION Systematic Debugging

1. Preserve the failure evidence and current runtime state.
2. Reproduce only with an authorized, non-destructive diagnostic; do not run smoke tests.
3. Capture exact task ID, agent, provider/model, timestamp, request ID, error class, HTTP status, logs and artifact state. Redact secrets.
4. Trace the full path from dispatch through provider/tool invocation, persistence, artifact creation and final status.
5. Separate observed facts from hypotheses. Identify the earliest failing boundary.
6. Test one hypothesis at a time using static inspection or focused diagnostics that the owner permits.
7. Make the smallest root-cause fix; preserve local/runtime data and uncommitted work.
8. Record cause, evidence, fix, residual risk and next owner. Never label an external dependency as fixed without a fresh successful call.
