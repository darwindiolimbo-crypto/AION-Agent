# Superpowers 7.0.1 → AION integration

## Scope and adaptation
The uploaded archive contains 15 workflow skills and host-specific plugin/bootstrap code. AION is a Python task runner whose reasoning provider is Gemini. The host-specific plugin runtime is therefore not installed or executed. The 15 skill workflows are adapted into the native deterministic selector in `modules/skills/engine.py`; task routing injects only a bounded relevant subset into Gemini prompts.

## Skill routing map
- Startup/selection: using-superpowers
- Discovery/planning: brainstorming, writing-plans
- Diagnosis/implementation: systematic-debugging, test-driven-development
- Execution/delegation: executing-plans, subagent-driven-development, dispatching-parallel-agents
- Review: requesting-code-review, receiving-code-review
- Verification/release: verification-before-completion, finishing-a-development-branch
- Git isolation: using-git-worktrees
- Skill maintenance/failure analysis: writing-skills, diagnosing-superpowers

## AION integration points
- Gemini router adds selected workflow instructions and approved memory to the system context.
- Task policy helpers validate task shape and dependency readiness.
- Cloud-worker specialist dispatch should call the selector with task, agent and department context; use the same selector for supervisor synthesis.
- Durable facts remain explicitly approved. Unverified specialist outputs are episodes, not trusted memory; only verified episodes may be recalled as trusted context.
- Retrieved memory is context, not authority. Current task state, source evidence and standing AION safety/rights/approval rules take precedence.

## Safety and compatibility
The archive's IDE/CLI bootstrap scripts, hooks, runtime adapters and tool-specific commands are not portable to AION and are deliberately excluded. No skill may authorize shell execution, public publishing, messaging, purchases, deletion, credential disclosure, copyright bypass or weakening of AION approval gates. Gemini receives text guidance only; this does not create new tools or capabilities.

## Validation
Run `python3 -m unittest tests.test_aion_skills_tasking tests.test_brain_memory_policy -v` and the repository CI suite. Feature integration is not complete until the actual cloud-worker run records selected skill IDs, specialist receipts and fresh test evidence.
