import subprocess
import unittest
from unittest.mock import patch

from scripts.check_ffmpeg_capabilities import inspect_filter, parse_listed_names


class FfmpegCapabilityParsingTests(unittest.TestCase):
    def test_parses_filter_listing_rows_with_supported_flag_shapes(self):
        listing = """Filters:
  T.. = Timeline support
  ..C = Command support
 TSC drawtext V->V Draw text on top of video frames.
 ... loudnorm A->A EBU R128 loudness normalization.
"""
        self.assertEqual(
            parse_listed_names(listing, r"[A-Za-z.]{3,4}"),
            {"drawtext", "loudnorm"},
        )

    def test_filter_help_confirms_registered_filter(self):
        result = subprocess.CompletedProcess(
            args=["ffmpeg", "-hide_banner", "-h", "filter=drawtext"],
            returncode=0,
            stdout="Filter drawtext\nDraw text on top of video frames.\ndrawtext AVOptions:\n",
            stderr="",
        )
        with patch("scripts.check_ffmpeg_capabilities.subprocess.run", return_value=result):
            inspected = inspect_filter("ffmpeg", "drawtext")
        self.assertTrue(inspected["available"])
        self.assertEqual(inspected["returncode"], 0)

    def test_filter_help_rejects_unknown_filter_even_with_zero_exit(self):
        result = subprocess.CompletedProcess(
            args=["ffmpeg", "-hide_banner", "-h", "filter=missingfilter"],
            returncode=0,
            stdout="Unknown filter 'missingfilter'.\n",
            stderr="",
        )
        with patch("scripts.check_ffmpeg_capabilities.subprocess.run", return_value=result):
            inspected = inspect_filter("ffmpeg", "missingfilter")
        self.assertFalse(inspected["available"])


if __name__ == "__main__":
    unittest.main()
