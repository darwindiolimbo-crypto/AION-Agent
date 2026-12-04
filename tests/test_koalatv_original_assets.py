import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import generate_koalatv_original_assets as generator


class KoalaTVOriginalAssetTests(unittest.TestCase):
    def test_preflight_fails_closed_without_creating_media_or_mutating_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            production = root / "production" / "music_lyric_videos"
            production.mkdir(parents=True)
            manifest = production / "weekly_manifest.json"
            manifest_bytes = b'{"week_key":"2026-W49","entries":[]}' 
            manifest.write_bytes(manifest_bytes)
            report_path = production / "LATEST_ORIGINAL_ASSET_GENERATION_RUN.json"

            with patch.object(generator, "BASE", production), \
                 patch.object(generator, "REPORT", report_path):
                result = generator.main()

            self.assertEqual(result, 2)
            report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(report["status"], "BLOCKED_NO_GENUINE_VOCAL_PROVIDER")
            self.assertEqual(report["generated_count"], 0)
            self.assertIs(report["provider_configured"], False)
            self.assertEqual(report["files_created"], [])
            self.assertIs(report["manifest_modified"], False)
            self.assertIs(report["paid_api_used"], False)
            self.assertEqual(manifest.read_bytes(), manifest_bytes)
            created_media = [
                path for path in production.rglob("*")
                if path.is_file() and path != manifest and path != report_path
            ]
            self.assertEqual(created_media, [])

    def test_prohibited_procedural_and_template_helpers_are_not_exposed(self):
        prohibited = (
            "synthesize_original_instrumental",
            "original_lyrics",
            "write_lyrics",
            "make_artwork",
        )
        for name in prohibited:
            with self.subTest(name=name):
                self.assertFalse(hasattr(generator, name))


if __name__ == "__main__":
    unittest.main()
