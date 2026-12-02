# AION Gemini Brain ↔ Specialist Agent Protocol

## Purpose
Gemini is AION's reasoning and coordination brain. Specialist agents are accountable execution roles. The relationship is a two-way support loop: agents ask Gemini for what they need; Gemini supplies available context, reasoning, decisions, instructions, dependency analysis and recovery guidance; agents evaluate that support and execute their assigned work.

## Mandatory interaction sequence
1. **Agent identifies needs.** Before acting, the specialist lists missing inputs, decisions, constraints, source leads, calculations, dependencies, validation requirements and recovery guidance it needs from Gemini.
2. **Gemini answers.** Gemini responds using the authoritative task brief, retrieved durable memory, prior handoffs and available evidence. It labels information VERIFIED, REASONED, or UNAVAILABLE.
3. **Gemini proactively supports.** It identifies dependencies, proposes concrete next actions, safe alternatives, acceptance criteria and recovery steps. It does not wait passively for the agent to discover every issue.
4. **Agent evaluates.** The specialist accepts, corrects or rejects Gemini's guidance and records why.
5. **Agent executes.** The specialist performs only actions within its real capabilities and permissions. It records actual artifacts, paths, hashes, sources and receipts.
6. **Unresolved needs route onward.** Every unavailable resource becomes an explicit blocker with a named next owner and exact requested action.
7. **Persist the exchange.** The request, Gemini response, specialist decision, actions and evidence are retained in the agent report/handoff.


## Actual transport and provider execution

The worker implements the exchange as separate stages, not as one model response pretending to be both parties:

1. The specialist request is generated in its own role-scoped provider call and persisted to the SQLite inbox addressed to `gemini`.
2. The Gemini inbox consumer atomically claims that message and invokes `provider="gemini"` explicitly. It does not silently substitute another provider.
3. Gemini's response is persisted to the requesting agent's inbox before specialist execution begins. The request is acknowledged by Gemini; the response is acknowledged by the specialist after it consumes the result.
4. The specialist receives the actual response in a separate execution call and returns its decision, actions and evidence.
5. If Gemini is unavailable, the dispatcher persists an explicit unavailable response. Weekly music dispatch is gated until a fresh live Gemini preflight succeeds; no specialist or chart-entry work starts on a failed preflight.
6. For non-weekly work, the specialist may continue only with the unavailability clearly supplied as context. A fallback provider response is labeled with its actual provider and is never represented as a Gemini response.

The Workplace API exposes authenticated send, inbox, history, acknowledgement, retry and Gemini-processing operations. SQLite records are idempotent and include correlation IDs, task IDs, delivery states and reply references. Message content is redacted for common credential patterns and treated as untrusted input.

## Required structured exchange
- `SPECIALIST_REQUEST_TO_GEMINI`: need, why needed, required format/evidence.
- `GEMINI_BRAIN_RESPONSE`: supplied guidance, verified context, unavailable resources, recommended next actions.
- `SPECIALIST_DECISION_AND_EXECUTION`: accepted guidance, corrections/disputes, actions actually performed, artifact/evidence references, unresolved needs and next owner.

## Responsibility boundaries
- Gemini owns reasoning support, coordination, synthesis, prioritization, dependency mapping and recovery guidance.
- Each specialist owns its assigned domain work, execution, evidence collection and truthful status.
- Supervisors own dispatch, state transitions, deadlines and escalation.
- Independent auditors own verification of evidence and acceptance criteria.
- A Gemini text response is not an external action, file, licence, media asset, render, approval or upload receipt.
- Gemini must never invent capabilities, tool execution, files, checksums, permissions, YouTube IDs or publication status.
- Agents must ask Gemini for help when blocked rather than silently guessing or returning a generic failure.
- Gemini must answer with the best actionable support available, while explicitly stating what it cannot supply or execute.
- Free-tier configured models only; no paid API calls or services.

## Completion and truthfulness
A successful reasoning exchange means only that reasoning support was delivered. It does not mean the specialist's external deliverable exists. Artifact completion requires the actual artifact and independent validation. For KoalaTV publishing, task-level release success requires the genuine YouTube upload receipt and API read-back proving the video ID belongs to the intended channel. Without that read-back, no upload or task success may be claimed.

## Example
A video editor asks Gemini for missing font configuration, caption timing rules, render command, and QA criteria. Gemini supplies available configuration and a concrete render/QA plan, flags any missing font binary as unavailable, and names the runner owner if installation is required. The editor renders only if the required inputs exist, records the MP4 path and SHA-256, runs authorized QA, and hands the evidence to the auditor. The auditor verifies it. Gemini's instructions alone never count as a rendered video.
