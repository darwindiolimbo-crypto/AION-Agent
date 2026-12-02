import json
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch
from PIL import Image

from scripts import generate_koalatv_original_assets as generator


class KoalaTVOriginalAssetTests(unittest.TestCase):
    def test_original_lyrics_create_matching_lrc_and_srt_cues(self):
        with tempfile.TemporaryDirectory() as directory:
            lrc = Path(directory) / "track.lrc"
            srt = Path(directory) / "track.srt"
            count = generator.write_lyrics(12345, "Paper Skies PH01", lrc, srt)
            self.assertEqual(count, 24)
            self.assertEqual(sum(1 for line in lrc.read_text().splitlines() if line.startswith("[")), 24)
            self.assertEqual(sum(1 for line in srt.read_text().splitlines() if " --> " in line), 24)
            self.assertIn("Paper Skies PH01", lrc.read_text())

    def test_each_chart_slot_gets_distinct_original_lyrics(self):
        first = generator.original_lyrics(12345, "Paper Skies PH01")
        second = generator.original_lyrics(54321, "Blue Horizon GL02")
        self.assertEqual(len(first), 24)
        self.assertEqual(len(second), 24)
        self.assertNotEqual(first, second)
        self.assertIn("Paper Skies PH01", first[10])
        self.assertIn("Blue Horizon GL02", second[10])

    def test_local_audio_synthesis_writes_decodable_wav(self):
        with tempfile.TemporaryDirectory() as directory:
            audio = Path(directory) / "original.wav"
            with patch.object(generator, "SAMPLE_RATE", 8000), patch.object(generator, "DURATION_SECONDS", 1):
                generator.synthesize_original_instrumental(audio, 24680)
            with wave.open(str(audio), "rb") as stream:
                self.assertEqual(stream.getnchannels(), 1)
                self.assertEqual(stream.getsampwidth(), 2)
                self.assertEqual(stream.getframerate(), 8000)
                self.assertEqual(stream.getnframes(), 8000)

    def test_original_cover_art_is_1280_by_720_png(self):
        with tempfile.TemporaryDirectory() as directory:
            artwork = Path(directory) / "cover.png"
            generator.make_artwork(artwork, "Blue Horizon GL03", 98765)
            with Image.open(artwork) as image:
                self.assertEqual(image.format, "PNG")
                self.assertEqual(image.size, (1280, 720))
                image.verify()

    def test_chart_reference_slug_is_deterministic_and_rank_specific(self):
        first = {"chart_week": "2026-11-28", "territory": "global", "rank": 1}
        second = {"chart_week": "2026-11-28", "territory": "global", "rank": 2}
        self.assertEqual(generator.slug_for(first), generator.slug_for(dict(first)))
        self.assertNotEqual(generator.slug_for(first), generator.slug_for(second))


if __name__ == "__main__":
    unittest.main()
