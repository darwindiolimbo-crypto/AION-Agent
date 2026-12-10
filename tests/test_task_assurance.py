import hashlib
import tempfile
import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path

from modules.tasking.assurance import (
    verify_evidence_item, verify_completion_evidence, deterministic_metrics,
    task_is_dispatchable, task_in_active_scope, block_on_external,
    record_failure, persist_task_snapshot, write_structured_handoff,
)


class TaskAssuranceTests(unittest.TestCase):
    def test_file_evidence_requires_nonempty_real_hash_and_size(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "asset.mp4"
            path.write_bytes(b"real-media-bytes")
            item = {"kind": "file", "path": "asset.mp4", "size_bytes": path.stat().st_size,
                    "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
            self.assertTrue(verify_evidence_item(item, tmp)[0])
            path.write_bytes(b"")
            self.assertFalse(verify_evidence_item(item, tmp)[0])

    def test_file_evidence_rejects_path_escape(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertFalse(verify_evidence_item({"kind":"file","path":"../secret"}, tmp)[0])

    def test_ci_requires_real_run_and_executed_tests(self):
        good = {"kind":"ci_run","run_id":"12345","url":"https://github.com/o/r/actions/runs/12345",
                "conclusion":"success","tests_passed":12,"tests_failed":0}
        self.assertTrue(verify_evidence_item(good, ".")[0])
        good["tests_passed"] = 0
        self.assertFalse(verify_evidence_item(good, ".")[0])

    def test_youtube_requires_api_readback(self):
        item = {"kind":"youtube_readback","video_id":"abc123","channel_id":"UC123",
                "visibility":"public","verified_at":"2026-12-02T00:00:00Z",
                "readback_verified":True,"readback_source":"youtube_data_api"}
        self.assertTrue(verify_evidence_item(item, ".")[0])
        item["readback_verified"] = False
        self.assertFalse(verify_evidence_item(item, ".")[0])

    def test_completion_requires_every_declared_evidence_kind(self):
        task = {"required_evidence":["file","youtube_readback"],"completion_evidence":[]}
        ok, errors = verify_completion_evidence(task, ".")
        self.assertFalse(ok)
        self.assertTrue(errors)

    def test_deterministic_metrics(self):
        now = datetime(2026,12,1,tzinfo=timezone.utc)
        result = deterministic_metrics(target=100, actual=40, deadline="2026-12-03T00:00:00Z", now=now.isoformat())
        self.assertEqual(result["gap"], 60)
        self.assertEqual(result["remaining_days"], 2.0)
        self.assertEqual(result["required_per_day"], 30.0)

    def test_external_block_waits_until_recheck(self):
        task = {"id":7}
        block_on_external(task, owner="owner", action="provide approval", reason="missing approval",
                          recheck_at="2026-12-03T00:00:00Z")
        self.assertFalse(task_is_dispatchable(task, datetime(2026,12,2,tzinfo=timezone.utc)))
        self.assertFalse(task_is_dispatchable(task, datetime(2026,12,3,tzinfo=timezone.utc)))
        task["external_blocker"]["recheck_requested"] = True
        self.assertTrue(task_is_dispatchable(task, datetime(2026,12,3,tzinfo=timezone.utc)))

    def test_strict_owner_focus_allows_only_explicit_task_ids(self):
        scope = {
            "pause_all_other_departments": True,
            "active_departments": ["roblox_story_game"],
            "allowed_task_ids": [42],
        }
        self.assertTrue(task_in_active_scope(
            {"id": 42, "department": "roblox_story_game"}, scope
        ))
        self.assertFalse(task_in_active_scope(
            {"id": 41, "department": "roblox_story_game"}, scope
        ))
        self.assertFalse(task_in_active_scope(
            {"id": 5, "department": "youtube"}, scope
        ))
        self.assertFalse(task_in_active_scope(
            {"id": 42, "department": "roblox_story_game"}, {}
        ))

    def test_awaiting_approval_is_not_dispatchable(self):
        self.assertFalse(task_is_dispatchable({"status":"awaiting_approval"}, datetime.now(timezone.utc)))

    def test_failure_backoff_is_bounded_and_escalates(self):
        task = {}
        now = datetime(2026,12,2,tzinfo=timezone.utc)
        self.assertEqual(record_failure(task, "network", now), "failed")
        self.assertEqual(task["recovery"]["next_retry_at"], "2026-12-02T00:15:00+00:00")
        for _ in range(4):
            status = record_failure(task, "network", now)
        self.assertEqual(status, "blocked")

    def test_per_task_snapshot_and_structured_handoff(self):
        with tempfile.TemporaryDirectory() as tmp:
            snapshot = persist_task_snapshot(tmp, {"id":9,"status":"pending"})
            handoff = write_structured_handoff(tmp, task_id=9, agent_id="producer",
                inputs=[], outputs=[{"path":"render.mp4"}], evidence=[], next_owner="reviewer")
            self.assertTrue(snapshot.is_file())
            self.assertEqual(__import__("json").loads(handoff.read_text())["next_owner"], "reviewer")


if __name__ == "__main__":
    unittest.main()
