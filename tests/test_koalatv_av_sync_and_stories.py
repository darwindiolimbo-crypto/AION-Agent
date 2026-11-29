import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from modules.av_sync import AVSyncError, inspect_av
from koalatv_cloud_pipeline import build_episode


class AVSyncTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.media = Path(self.temp.name) / "episode.mp4"
        self.media.write_bytes(b"fake media")

    def tearDown(self):
        self.temp.cleanup()

    @patch("modules.av_sync._run")
    def test_aligned_audio_video_with_audible_audio_passes(self, run):
        probe = {
            "streams": [
                {"codec_type": "video", "codec_name": "h264", "start_time": "0.000", "duration": "7.000"},
                {"codec_type": "audio", "codec_name": "aac", "start_time": "0.000", "duration": "7.020"},
            ]
        }
        run.side_effect = [
            (json.dumps(probe), ""),
            ("", "mean_volume: -22.0 dB\nmax_volume: -2.0 dB\n"),
        ]
        result = inspect_av(self.media)
        self.assertEqual(result["status"], "passed")
        self.assertEqual(result["duration_delta_seconds"], 0.02)

    @patch("modules.av_sync._run")
    def test_missing_audio_stream_fails_closed(self, run):
        run.return_value = (json.dumps({"streams": [{"codec_type": "video", "duration": "7"}]}), "")
        with self.assertRaisesRegex(AVSyncError, "both video and audio"):
            inspect_av(self.media)

    @patch("modules.av_sync._run")
    def test_large_sync_drift_fails_closed(self, run):
        probe = {"streams": [
            {"codec_type": "video", "start_time": "0", "duration": "7"},
            {"codec_type": "audio", "start_time": "0.5", "duration": "7"},
        ]}
        run.return_value = (json.dumps(probe), "")
        with self.assertRaisesRegex(AVSyncError, "start offset"):
            inspect_av(self.media)


class KoalaStoryTests(unittest.TestCase):
    def test_fourteen_distinct_weekly_slots_have_life_lessons(self):
        from datetime import date, timedelta
        monday = date(2026, 11, 30)
        episodes = [
            build_episode(monday + timedelta(days=day), slot)
            for day in range(7)
            for slot in (1, 2)
        ]
        self.assertEqual(len({episode.title for episode in episodes}), 14)
        for episode in episodes:
            self.assertEqual(len(episode.scenes), 4)
            self.assertTrue(episode.lesson.strip())
            self.assertIn("Life lesson:", episode.script_text)
            self.assertTrue(any("Koala" in scene["action"] or "Koala" in scene["narration"] for scene in episode.scenes))


if __name__ == "__main__":
    unittest.main()
