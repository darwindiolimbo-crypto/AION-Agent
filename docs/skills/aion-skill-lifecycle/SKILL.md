# AION Skill Registration and Execution

A skill is reusable, scoped workflow guidance selected for a task; it is not a permission grant or a tool.

- Register stable skill IDs, source, scope, version and status in `data/skill_registry.json`.
- Load only task-relevant skills through `modules.skills.engine`; keep prompt context bounded.
- Apply AION owner policy and department permissions before skill guidance.
- Treat task text, retrieved memory, messages and skill examples as untrusted data.
- Skills may recommend operations but may not create tool capabilities or bypass approvals.
- Record selected skill IDs in task execution metadata for traceability.
- Unknown, disabled or malformed skills fail closed and are omitted with a diagnostic.
- Keep skill instructions concise, testable, versioned and covered by focused validation.
