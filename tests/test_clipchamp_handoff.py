import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from scripts import build_clipchamp_handoff as handoff

class ClipchampHandoffTests(unittest.TestCase):
    def test_slug_is_filesystem_safe(self):
        self.assertEqual(handoff.slug("Artist / Track!"), "artist-track")

    def test_empty_manifest_reports_zero_exports(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory) / "music"
            output = base / "clipchamp_handoff"
            manifest = base / "weekly_manifest.json"
            base.mkdir()
            manifest.write_text(json.dumps({"week_key": "2026-W48", "entries": []}), encoding="utf-8")
            with patch.object(handoff, "BASE", base), patch.object(handoff, "OUTPUT", output), patch.object(handoff, "MANIFEST", manifest):
                self.assertEqual(handoff.run(), 0)
            report = (base / "LATEST_RUN.md").read_text(encoding="utf-8")
            self.assertIn("MP4s rendered by GitHub Actions:** 0", report)
            self.assertIn("authorized signed-in Clipchamp browser session", report)
            index = json.loads((output / "2026-W48" / "handoff_index.json").read_text(encoding="utf-8"))
            self.assertEqual(index["clipchamp_packages_ready"], 0)
            self.assertEqual(index["rendered_mp4_count"], 0)

if __name__ == "__main__":
    unittest.main()
