import unittest

from modules.departments.youtube_ops import (
    YouTubePermissionError,
    _require_write,
    _department_permissions,
)


class YouTubeOpsPermissionTests(unittest.TestCase):
    def test_account_manager_has_channel_read(self):
        self.assertIn("channel_read", _department_permissions("youtube_account_manager")["read"])

    def test_publisher_has_upload_write(self):
        self.assertIn("video_upload", _department_permissions("youtube_publisher")["write"])

    def test_publisher_write_requires_approval(self):
        with self.assertRaises(YouTubePermissionError):
            _require_write("youtube_publisher", "video_comment_caption_management", False, "metadata update")

    def test_publish_requires_approval(self):
        with self.assertRaises(YouTubePermissionError):
            _require_write("youtube_publisher", "video_upload", False, "publish/status update")

    def test_unknown_department_rejected(self):
        with self.assertRaises(YouTubePermissionError):
            _department_permissions("not_a_youtube_role")


if __name__ == "__main__":
    unittest.main()
