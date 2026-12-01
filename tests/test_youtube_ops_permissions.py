import json
import os
import tempfile
import unittest
from email.message import Message
from pathlib import Path
from unittest.mock import patch

from modules.departments.youtube_ops import (
    YouTubePermissionError,
    _require_write,
    _department_permissions,
    upload_video_file,
    list_video_comments,
    moderate_comment,
    draft_video_suggestion_comment,
    _token,
    verify_upload_channel,
)


class FakeResponse:
    def __init__(self, body=b"", headers=None, status=200):
        self._body = body
        self.headers = headers or {}
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self._body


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

    def test_upload_requires_approval_before_file_access(self):
        with self.assertRaises(YouTubePermissionError):
            upload_video_file("/no/such/file.mp4", "Test video")

    def test_account_manager_has_comment_read_and_moderation_write(self):
        permissions = _department_permissions("youtube_account_manager")
        self.assertIn("video_comment_caption_management", permissions["read"])
        self.assertIn("video_comment_caption_management", permissions["write"])

    def test_comment_moderation_requires_approval(self):
        with self.assertRaises(YouTubePermissionError):
            moderate_comment("comment123", "heldForReview", approved=False)

    def test_comment_reader_uses_account_manager_role(self):
        with patch("modules.departments.youtube_ops._request",
                   return_value={"items": [{"id": "thread123"}]}) as request:
            result = list_video_comments("video123")
        self.assertEqual(result[0]["id"], "thread123")
        self.assertEqual(request.call_args.args[0:2], ("GET", "commentThreads"))

    def test_suggestion_comment_is_draft_only_text(self):
        draft = draft_video_suggestion_comment("Koala and the Banana")
        self.assertIn("What should Koala do", draft)
        self.assertIn("Koala and the Banana", draft)

    def test_unknown_department_rejected(self):
        with self.assertRaises(YouTubePermissionError):
            _department_permissions("not_a_youtube_role")

    def test_environment_oauth_json_is_materialized_for_direct_upload(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            token_path = root / "credentials" / "youtube_token.json"
            token_json = json.dumps({
                "access_token": "test-access-token",
                "expiry": "2099-01-01T00:00:00Z",
            })
            oauth_json = json.dumps({
                "installed": {
                    "client_id": "test-client",
                    "client_secret": "test-secret",
                    "token_uri": "https://oauth2.googleapis.com/token",
                }
            })
            with patch("modules.departments.youtube_ops.ROOT", root), \
                 patch("modules.departments.youtube_ops.TOKEN_FILE", token_path), \
                 patch.dict(os.environ, {
                     "YOUTUBE_TOKEN_JSON": token_json,
                     "YOUTUBE_OAUTH_CLIENT_JSON": oauth_json,
                 }, clear=False):
                self.assertEqual(_token(), "test-access-token")
            self.assertTrue(token_path.is_file())
            self.assertTrue((root / "credentials" / "youtube_oauth.json").is_file())
            self.assertEqual(json.loads(token_path.read_text())["access_token"], "test-access-token")

    def test_upload_channel_must_match_configured_channel(self):
        with patch.dict(os.environ, {"YOUTUBE_CHANNEL_ID": "UC_EXPECTED"}), \
             patch("modules.departments.youtube_ops._request", return_value={
                 "items": [{"id": "UC_OTHER", "snippet": {"title": "Other Channel"}}]
             }):
            with self.assertRaisesRegex(RuntimeError, "does not match"):
                verify_upload_channel()

    def test_upload_channel_auto_discovers_single_oauth_owned_channel(self):
        with patch.dict(os.environ, {}, clear=True), \
             patch("modules.departments.youtube_ops._request", return_value={
                 "items": [{"id": "UC_DISCOVERED", "snippet": {"title": "My Channel"}}]
             }):
            result = verify_upload_channel()
        self.assertEqual(result["channel_id"], "UC_DISCOVERED")
        self.assertEqual(result["channel_title"], "My Channel")
        self.assertEqual(result["channel_id_source"], "oauth_discovery")

    def test_upload_channel_auto_discovery_fails_closed_for_zero_or_multiple_channels(self):
        for items in ([], [
            {"id": "UC_ONE", "snippet": {"title": "One"}},
            {"id": "UC_TWO", "snippet": {"title": "Two"}},
        ]):
            with self.subTest(channel_count=len(items)), \
                 patch.dict(os.environ, {}, clear=True), \
                 patch("modules.departments.youtube_ops._request", return_value={"items": items}):
                with self.assertRaisesRegex(RuntimeError, "exactly one OAuth-owned channel"):
                    verify_upload_channel()

    def test_resumable_upload_sends_chunks_and_public_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            video_path = Path(directory) / "sample.mp4"
            video_path.write_bytes(b"x" * (256 * 1024 + 10))

            resume_headers = Message()
            resume_headers["Range"] = "bytes=0-262143"
            resume_error = __import__("urllib.error").error.HTTPError(
                "https://upload.example/session", 308, "Resume", resume_headers, None
            )
            final = FakeResponse(
                b'{"id":"video123","status":{"privacyStatus":"public"}}',
                status=201,
            )
            initiated = FakeResponse(
                headers={"Location": "https://upload.example/session"},
                status=200,
            )

            with patch.dict(os.environ, {"YOUTUBE_CHANNEL_ID": "UC_TEST_CHANNEL"}), \
                 patch("modules.departments.youtube_ops._request", return_value={
                     "items": [{"id": "UC_TEST_CHANNEL", "snippet": {"title": "My Channel"}}]
                 }), \
                 patch("modules.departments.youtube_ops._token", return_value="test-token"), \
                 patch("modules.departments.youtube_ops.urllib.request.urlopen",
                       side_effect=[initiated, resume_error, final]) as mocked:
                result = upload_video_file(
                    video_path, "Approved test", approved=True,
                    privacy_status="public", chunk_size=256 * 1024
                )

            self.assertEqual(result["id"], "video123")
            self.assertEqual(result["verified_channel"]["channel_id"], "UC_TEST_CHANNEL")
            self.assertEqual(mocked.call_count, 3)
            first_chunk = mocked.call_args_list[1].args[0]
            second_chunk = mocked.call_args_list[2].args[0]
            self.assertEqual(first_chunk.get_header("Content-range"), "bytes 0-262143/262154")
            self.assertEqual(second_chunk.get_header("Content-range"), "bytes 262144-262153/262154")
            initiation_body = json.loads(mocked.call_args_list[0].args[0].data)
            self.assertEqual(initiation_body["status"]["privacyStatus"], "public")
            self.assertEqual(initiation_body["snippet"]["title"], "Approved test")


if __name__ == "__main__":
    unittest.main()
