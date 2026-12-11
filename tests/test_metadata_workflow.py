import tempfile
import unittest
from pathlib import Path

from modules.departments.metadata_workflow import (
    REQUIRED_APPROVERS, file_digest, metadata_digest, validate_agent_approval,
)


class MetadataWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.video = Path(self.temp.name) / "episode.mp4"
        self.video.write_bytes(b"test video bytes")
        self.title = "Koala and the Banana"
        self.description = "A funny, gentle Koala adventure."
        self.category = "1"
        self.tags = ["koala cartoon", "funny koala"]
        self.record = {
            "status": "approved",
            "approvals": {role: "approved" for role in REQUIRED_APPROVERS},
            "metadata_sha256": metadata_digest(
                self.title, self.description, self.category, self.tags
            ),
            "file_sha256": file_digest(self.video),
            "thumbnail_brief": "Koala reacting to a rolling banana; bright clear composition.",
        }

    def tearDown(self):
        self.temp.cleanup()

    def test_exact_video_and_metadata_with_all_agent_approvals_pass(self):
        self.assertTrue(validate_agent_approval(
            self.record, self.video, self.title, self.description,
            self.category, self.tags
        ))

    def test_missing_specialist_approval_fails(self):
        self.record["approvals"].pop("seo_specialist")
        with self.assertRaisesRegex(ValueError, "Missing agent approvals"):
            validate_agent_approval(
                self.record, self.video, self.title, self.description,
                self.category, self.tags
            )

    def test_changed_metadata_fails(self):
        with self.assertRaisesRegex(ValueError, "metadata"):
            validate_agent_approval(
                self.record, self.video, self.title + "!", self.description,
                self.category, self.tags
            )

    def test_changed_video_file_fails(self):
        self.video.write_bytes(b"different video bytes")
        with self.assertRaisesRegex(ValueError, "video file"):
            validate_agent_approval(
                self.record, self.video, self.title, self.description,
                self.category, self.tags
            )

    def test_thumbnail_brief_required(self):
        self.record["thumbnail_brief"] = ""
        with self.assertRaisesRegex(ValueError, "thumbnail"):
            validate_agent_approval(
                self.record, self.video, self.title, self.description,
                self.category, self.tags
            )

    def test_task_scoped_three_role_approval_is_supported(self):
        self.record["required_approvers"] = [
            "seo_specialist", "story_editor", "child_safety_reviewer"
        ]
        self.record["approvals"] = {
            role: "approved" for role in self.record["required_approvers"]
        }
        self.assertTrue(validate_agent_approval(
            self.record, self.video, self.title, self.description,
            self.category, self.tags
        ))

    def test_task_scoped_unknown_approver_is_rejected(self):
        self.record["required_approvers"] = ["seo_specialist", "unassigned_role"]
        self.record["approvals"] = {
            role: "approved" for role in self.record["required_approvers"]
        }
        with self.assertRaisesRegex(ValueError, "unsupported reviewer role"):
            validate_agent_approval(
                self.record, self.video, self.title, self.description,
                self.category, self.tags
            )

    def test_duplicate_required_approver_is_rejected(self):
        self.record["required_approvers"] = ["seo_specialist", "seo_specialist"]
        with self.assertRaisesRegex(ValueError, "unique"):
            validate_agent_approval(
                self.record, self.video, self.title, self.description,
                self.category, self.tags
            )


if __name__ == "__main__":
    unittest.main()
