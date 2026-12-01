"""Small, fail-closed task contract helpers shared by AION task entry points."""
TERMINAL = {"completed", "cancelled"}
REVIEW_STATES = {"review_required"}
ACTIVE = {"pending", "in_progress", "blocked", "failed"}

def validate_task(task):
    if not isinstance(task, dict):
        return ["task must be an object"]
    errors = []
    if task.get("id") is None:
        errors.append("task.id is required")
    if not str(task.get("title") or task.get("description") or "").strip():
        errors.append("task needs a title or description")
    status = str(task.get("status", "pending")).lower()
    if status not in ACTIVE | TERMINAL | REVIEW_STATES:
        errors.append("unsupported task status: " + status)
    deps = task.get("depends_on", [])
    if not isinstance(deps, list) or any(str(x) == str(task.get("id")) for x in deps):
        errors.append("depends_on must be a list and cannot contain the task itself")
    return errors

def dependencies_ready(task, tasks):
    """A dependency is ready only after its referenced task is completed."""
    by_id = {str(item.get("id")): item for item in tasks if isinstance(item, dict)}
    for dep in task.get("depends_on", []) or []:
        parent = by_id.get(str(dep))
        if parent is None or str(parent.get("status", "")).lower() != "completed":
            return False
    return True

def is_terminal(task):
    return str(task.get("status", "")).lower() in TERMINAL
