---
name: dispatching-parallel-agents
description: Use when multiple independent AION specialists or engineering tasks can safely run concurrently.
---
# AION Parallel Dispatch

Parallelize only independent work. Before dispatch:
1. Identify shared files, mutable queues, credentials and external side effects.
2. Give each agent non-overlapping scope and explicit read/write boundaries.
3. Cap concurrency according to provider quotas and runner capacity.
4. Serialize dependent handoffs and shared-state mutations.
5. Persist each result independently; failed or delayed agents must not be silently counted as complete.
6. Reconcile outputs and resolve conflicts before changing shared state.
7. For rate limits, back off or stop; never spin retries or switch to a paid provider.
