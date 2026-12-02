# AION Plugin and Capability Integration

Treat integrations as capabilities with explicit discovery, permission and evidence contracts.

## Lifecycle
1. Discover the connector/tool by its registered capability and schema.
2. Record provider, operation, required permissions, cost class, data sensitivity and availability.
3. Preflight required credentials by presence only; never print or persist secret values.
4. Require owner approval for external side effects such as publishing, messaging, purchases or account changes.
5. Invoke only documented operations with validated arguments.
6. Persist operation ID, timestamp, provider, result status and verifiable evidence; redact secrets.
7. On failure, classify authentication, permission, quota, rate-limit, network, validation or provider errors; assign a next owner and recovery action.
8. Recheck capability status before retry; use idempotency keys where supported.

No integration is considered installed, connected or operational merely because it appears in a registry.
