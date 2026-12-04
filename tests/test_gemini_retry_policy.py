import io
import json
import unittest
import urllib.error
from email.message import Message
from unittest.mock import patch

from modules.brain import router


class FakeResponse:
    status = 200
    headers = {}

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False

    def read(self):
        return b'{"ok":true}'


def provider_http_error(status, retry_after=None):
    headers = Message()
    if retry_after is not None:
        headers["Retry-After"] = retry_after
    return urllib.error.HTTPError(
        "https://provider.invalid/generate",
        status,
        "provider failure",
        headers,
        io.BytesIO(b'{"error":"temporary"}'),
    )


class GeminiRetryPolicyTests(unittest.TestCase):
    def test_parses_retry_after_seconds(self):
        self.assertEqual(router.parse_retry_after("12"), 12.0)

    def test_honors_server_retry_after_without_shortening(self):
        with patch.dict("os.environ", {"AION_PROVIDER_MAX_RETRY_WAIT_SECONDS": "10"}), \
             patch("modules.brain.router.urllib.request.urlopen",
                   side_effect=[provider_http_error(429, "3"), FakeResponse()]), \
             patch("modules.brain.router.time.sleep") as sleep:
            result, _ = router.request_json(
                "https://provider.invalid/generate",
                {"Content-Type": "application/json"},
                {"prompt": "evidence"},
                retries=1,
            )
        self.assertEqual(result, {"ok": True})
        sleep.assert_called_once_with(3.0)

    def test_defers_retry_when_retry_after_exceeds_wait_budget(self):
        with patch.dict("os.environ", {"AION_PROVIDER_MAX_RETRY_WAIT_SECONDS": "5"}), \
             patch("modules.brain.router.urllib.request.urlopen",
                   side_effect=provider_http_error(429, "60")) as urlopen, \
             patch("modules.brain.router.time.sleep") as sleep:
            with self.assertRaises(router.RetryAfterDeferredError) as caught:
                router.request_json(
                    "https://provider.invalid/generate",
                    {"Content-Type": "application/json"},
                    {"prompt": "evidence"},
                    retries=2,
                )
        self.assertEqual(caught.exception.status, 429)
        self.assertEqual(caught.exception.retry_after_seconds, 60.0)
        urlopen.assert_called_once()
        sleep.assert_not_called()


if __name__ == "__main__":
    unittest.main()
