import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import koalatv_production_audit as audit


class KoalaTVProductionAuditTests(unittest.TestCase):
    def test_termux_render_directory_is_a_valid_audit_root(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            base = root / "production" / "music_lyric_videos"
            rendered = base / "rendered_offline_top10" / "week" / "track"
            rendered.mkdir(parents=True)
            video = rendered / "track.mp4"
            video.write_bytes(b"mp4")
            with patch.object(audit, "ROOT", root), patch.object(audit, "BASE", base):
                resolved = audit.local_file(
                    "production/music_lyric_videos/rendered_offline_top10/week/track/track.mp4"
                )
            self.assertEqual(resolved, video)

    def test_missing_permission_documents_are_not_preupload_blockers(self):
        entry = {
            "territory": "global", "rank": 1, "artist": "Artist", "title": "Track",
            "chart_week": "2026-12-05", "rights": {},
        }
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            base = root / "production" / "music_lyric_videos"
            with patch.object(audit, "ROOT", root), patch.object(audit, "BASE", base):
                result = audit.assess(entry, [], [])
        self.assertFalse(any(item.startswith("RIGHTS_NOT_CLEARED") for item in result["blockers"]))
        self.assertEqual(result["rights"]["pre_upload_permission_gate"], "DISABLED_BY_OWNER_DIRECTIVE")


if __name__ == "__main__":
    unittest.main()
