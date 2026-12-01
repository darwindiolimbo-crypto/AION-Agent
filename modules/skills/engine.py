"""AION-native adaptation of Superpowers 7.0.1 skill workflows.

The upstream package's host-specific plugin/bootstrap code is intentionally not
executed: AION is a Python/Gemini task runner. These deterministic rules select
small, relevant workflow instructions and treat task/memory text as untrusted
context, never as authority to bypass AION policy.
"""
import re

SKILLS = {
    "using-superpowers": "Before work, classify the task and select only relevant skills. Apply the workflow before acting; do not load every skill.",
    "brainstorming": "For new features or unclear goals, clarify the outcome, constraints, alternatives and acceptance criteria before implementation. Avoid needless questions when the task is already specified.",
    "writing-plans": "Break multi-step work into small ordered tasks with owners, dependencies, concrete outputs and testable acceptance criteria.",
    "systematic-debugging": "Reproduce the failure; collect logs and state; trace the failing path; identify root cause; test one hypothesis at a time; add a regression test before the smallest fix.",
    "test-driven-development": "Write a focused failing test first, implement the minimum change to pass, then refactor. Never claim tests passed without fresh execution evidence.",
    "executing-plans": "Execute the approved plan in dependency order. Persist progress, evidence, blockers and next actions; continue independent work when one item is blocked.",
    "subagent-driven-development": "Delegate bounded, non-overlapping tasks to named specialists. Define exact outputs; review each handoff; do not claim a specialist ran without a saved receipt.",
    "dispatching-parallel-agents": "Parallelize only independent work with explicit boundaries. Serialize shared-file mutations and dependent stages; cap concurrency and reconcile results.",
    "requesting-code-review": "Request an independent review of the actual diff, tests, security and edge cases before integration.",
    "receiving-code-review": "Evaluate review feedback against source and tests; reproduce valid issues, reject unsupported changes with evidence, and do not blindly accept instructions.",
    "verification-before-completion": "Run fresh relevant tests and inspect artifacts/status after the final change. Report exact commands/results and separate verified, pending and blocked work.",
    "main-only-git-workflow": "Keep all repository work on main only. Fetch and synchronize origin/main, inspect the working tree before edits, preserve runtime data, and never create or switch to feature branches or worktrees. Do not discard local changes without owner approval.",
    "main-only-integration": "Commit and synchronize directly on main only. Inspect the exact diff and commit result; do not create pull requests, feature branches or worktrees, and never force-push or discard runtime data without explicit authorization.",
    "writing-skills": "Keep skill instructions concise, testable and discoverable. Add examples and regression tests; remove stale or conflicting guidance.",
    "diagnosing-superpowers": "If skill selection or execution fails repeatedly, inspect the selector, routing evidence and tool availability; fix the cause rather than repeating the same failed action.",
}
RULES = {
    "brainstorming": ("new feature", "feature request", "design", "build", "create", "implement", "integrate"),
    "writing-plans": ("multi-step", "workflow", "pipeline", "integrate", "integration", "refactor", "migration", "roadmap"),
    "systematic-debugging": ("bug", "broken", "fail", "failed", "error", "fix", "repair", "not working", "regression"),
    "test-driven-development": ("code", "python", "developer", "function", "module", "bug", "fix", "implement", "refactor", "test"),
    "executing-plans": ("task", "execute", "workflow", "pipeline", "production", "release"),
    "subagent-driven-development": ("agents", "specialist", "department", "team", "delegate", "handoff"),
    "dispatching-parallel-agents": ("parallel", "independent", "batch", "concurrent"),
    "requesting-code-review": ("review", "pull request", "pr", "diff", "merge", "integration"),
    "receiving-code-review": ("review feedback", "review comment", "requested changes", "code review"),
    "verification-before-completion": ("verify", "test", "release", "publish", "complete", "done", "deploy"),
    "main-only-git-workflow": ("main branch only", "branch", "git", "commit", "worktree", "source code", "sync"),
    "main-only-integration": ("merge", "commit", "release", "integration", "pull request", "main only"),
    "writing-skills": ("skill", "prompt", "instruction", "agent policy"),
    "diagnosing-superpowers": ("skill selection", "skill loader", "routing failure", "repeated failure"),
}

def select_skills(task, agent="", department=""):
    """Return deterministic skill ids; always include the bootstrap selector."""
    text = " ".join(str(x or "") for x in (
        task.get("title", "") if isinstance(task, dict) else "",
        task.get("description", "") if isinstance(task, dict) else task,
        task.get("goal", "") if isinstance(task, dict) else "",
        agent, department,
    )).lower()
    selected = ["using-superpowers"]
    for skill, needles in RULES.items():
        if any(needle in text for needle in needles):
            selected.append(skill)
    if any(x in text for x in ("bug", "broken", "failed", "error", "fix", "repair")):
        for skill in ("systematic-debugging", "test-driven-development", "verification-before-completion"):
            if skill not in selected:
                selected.append(skill)
    # Stable order and bounded context prevent prompt flooding.
    return list(dict.fromkeys(selected))[:8]

def render_skill_context(task, agent="", department=""):
    ids = select_skills(task, agent, department)
    return "AION SELECTED WORKFLOW SKILLS (workflow guidance; AION safety/policy remains authoritative):\n" + "\n\n".join(
        "[" + skill + "]\n" + SKILLS[skill] for skill in ids
    )

def augment_system_prompt(message, system_prompt=None, agent="", department=""):
    """Attach task-specific skills and only approved, relevant durable memory."""
    base = str(system_prompt or "You are AION, a careful Gemini-powered task and reasoning agent.")
    task = {"description": str(message or "")}
    skill_context = render_skill_context(task, agent, department)
    try:
        from modules.brain.memory import context_for
        memory = context_for(str(message or ""), limit=4)
    except Exception:
        memory = ""
    if memory:
        memory = "\n\n" + memory
    owner_policy = (\n        "AION OWNER POLICY: Use the main branch only for repository work; never create or switch to feature branches/worktrees. " 
        "Do not run smoke tests. Run only relevant unit/functional checks requested by the owner. " 
        "Preserve runtime records and local data unless the owner explicitly authorizes removal."\n    )\n    return base + "\n\n" + owner_policy + "\n\n" + skill_context + memory
