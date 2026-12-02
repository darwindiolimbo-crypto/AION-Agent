"""Read-only discovery of AION's declared integration capabilities.

A registry declaration is not proof that a planned connector is operational.
Only configured/active/operational departments expose callable capabilities.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "modules" / "registry.json"
OPERATIONAL = {"configured", "active", "operational"}


def discover_capabilities(registry_path=None):
    path = Path(registry_path) if registry_path else REGISTRY
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return {"status": "unavailable", "error": type(exc).__name__, "departments": []}
    if not isinstance(data, dict):
        return {"status": "invalid_registry", "departments": []}
    departments = data.get("departments", {})
    if not isinstance(departments, dict):
        return {"status": "invalid_registry", "departments": []}
    results = []
    for name, entry in sorted(departments.items()):
        if not isinstance(entry, dict):
            continue
        enabled = entry.get("enabled") is True
        lifecycle = str(entry.get("status", "unknown")).lower()
        declared = entry.get("capabilities", [])
        roles = entry.get("roles", [])
        if not isinstance(declared, list):
            declared = []
        if not isinstance(roles, list):
            roles = []
        callable_now = enabled and lifecycle in OPERATIONAL
        results.append({
            "department": str(name),
            "enabled": enabled,
            "lifecycle_status": lifecycle,
            "callable": callable_now,
            "declared_capabilities": [str(item) for item in declared],
            "available_capabilities": [str(item) for item in declared] if callable_now else [],
            "declared_roles": [str(item) for item in roles],
            "availability_note": (
                "Registry marks this department operational; each operation still requires its own permission/preflight."
                if callable_now else
                "Declared/planned/scheduled role or capability only; not confirmed callable."
            ),
        })
    providers = []
    try:
        from modules.brain.router import configured
        for provider in ("gemini", "groq", "openrouter", "openai"):
            is_configured = bool(configured(provider))
            providers.append({
                "id": provider,
                "kind": "ai_provider",
                "configured": is_configured,
                "free_only_allowed": provider != "openai",
                "ready_for_call": is_configured and provider != "openai",
                "live_verified": False,
                "note": "Configuration is not proof of a successful live call or available quota.",
            })
    except Exception:
        providers = [{
            "id": provider, "kind": "ai_provider", "configured": False,
            "free_only_allowed": provider != "openai", "ready_for_call": False,
            "live_verified": False, "note": "Provider router configuration could not be read.",
        } for provider in ("gemini", "groq", "openrouter", "openai")]

    integrations = [
        {"id": "agent_communication", "kind": "internal", "configured": True,
         "ready_for_call": True, "live_verified": False,
         "note": "SQLite-backed messaging; recipient processing/acknowledgement remains separate."},
        {"id": "skill_engine", "kind": "internal", "configured": True,
         "ready_for_call": True, "live_verified": False,
         "note": "Registry-backed task skill selection; individual skills are guidance, not tools."},
        {"id": "youtube_data_api", "kind": "external_api",
         "configured": bool(__import__("os").getenv("YOUTUBE_TOKEN_JSON") or
                            (ROOT / "credentials" / "youtube_token.json").is_file()),
         "ready_for_call": False, "live_verified": False,
         "note": "Requires role permission checks and a successful authenticated API preflight before use."},
    ]
    return {
        "status": "ok", "version": data.get("version"),
        "departments": results, "providers": providers, "integrations": integrations,
        "policy": {"provider_cost": "free-tier-only", "openai_allowed": False},
    }


def require_capability(department, capability, registry_path=None):
    """Fail closed when the registry does not mark a capability callable."""
    snapshot = discover_capabilities(registry_path)
    if snapshot.get("status") != "ok":
        raise RuntimeError("AION capability registry is unavailable.")
    entry = next((item for item in snapshot["departments"] if item["department"] == department), None)
    if not entry or not entry["callable"] or capability not in entry["available_capabilities"]:
        raise PermissionError(f"Capability is not operational: {department}.{capability}")
    return entry
