import json

from modules.communication import store


def test_messages_are_persistent_idempotent_and_redacted(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DB_PATH", tmp_path / "messages.sqlite3")
    first = store.send_message(
        sender="agent_a",
        recipient="agent_b",
        task_id="42",
        body="Please review api_key=AIza012345678901234567890123456789",
        idempotency_key="task-42-agent-a-review",
    )
    duplicate = store.send_message(
        sender="agent_a",
        recipient="agent_b",
        task_id="42",
        body="duplicate request",
        idempotency_key="task-42-agent-a-review",
    )

    assert first["message_id"] == duplicate["message_id"]
    stored = store.get_message(first["message_id"])
    assert "[REDACTED]" in stored["body"]
    assert "AIza012345678901234567890123456789" not in stored["body"]
    assert stored["status"] == "queued"


def test_agent_inbox_delivery_and_acknowledgement(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DB_PATH", tmp_path / "messages.sqlite3")
    message = store.send_message(
        sender="agent_a", recipient="agent_b", task_id="7",
        body="Need your evidence for the next handoff.",
    )

    context = store.message_context(task_id="7", recipient="agent_b")
    assert "Need your evidence" in context
    assert store.get_message(message["message_id"])["status"] == "delivered"
    assert store.acknowledge_task_inbox(task_id="7", agent_id="agent_b") == 1
    assert store.get_message(message["message_id"])["status"] == "acknowledged"


def test_gemini_inbox_claim_and_explicit_retry(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DB_PATH", tmp_path / "messages.sqlite3")
    message = store.send_message(
        sender="agent_a", recipient="gemini", task_id="9",
        body="Please calculate the dependency chain.",
    )

    assert store.claim_message(message["message_id"], "gemini") is True
    assert store.claim_message(message["message_id"], "gemini") is False
    assert store.mark_failed(message["message_id"]) is True
    assert store.retry_failed_message(message["message_id"]) is True
    assert store.get_message(message["message_id"])["status"] == "queued"
