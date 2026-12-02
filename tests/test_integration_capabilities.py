import json

from modules.integrations.capabilities import discover_capabilities


def test_only_operational_departments_expose_callable_capabilities(tmp_path):
    registry = tmp_path / "registry.json"
    registry.write_text(json.dumps({
        "version": "test",
        "departments": {
            "ready": {"enabled": True, "status": "operational", "capabilities": ["read"]},
            "planned": {"enabled": True, "status": "planned", "capabilities": ["publish"]},
            "disabled": {"enabled": False, "status": "operational", "capabilities": ["delete"]},
        },
    }), encoding="utf-8")

    result = discover_capabilities(registry)
    entries = {item["department"]: item for item in result["departments"]}

    assert entries["ready"]["available_capabilities"] == ["read"]
    assert entries["planned"]["available_capabilities"] == []
    assert entries["disabled"]["available_capabilities"] == []
