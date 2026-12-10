import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import download_koalatv_chart_audio as intake


class KoalaTVAudioIntakeTests(unittest.TestCase):
    def test_exact_manifest_urls_need_no_preupload_rights_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            base = root / "production" / "music_lyric_videos"
            base.mkdir(parents=True)
            manifest_path = base / "weekly_manifest.json"
            entries = []
            for territory in ("global", "philippines"):
                for rank in range(1, 11):
                    entries.append({
                        "territory": territory, "rank": rank,
                        "artist": f"{territory} Artist {rank}", "title": f"{territory} Track {rank}",
                        "audio_download_url": f"https://audio.example.test/{territory}/{rank}.mp3",
                    })
            manifest_path.write_text(json.dumps({"entries": entries}), encoding="utf-8")

            def fake_download(url, destination):
                payload = b"ID3" + (b"audio-data" * 20000)
                destination.write_bytes(payload)
                return {"bytes": len(payload), "duration_seconds": 180.0, "sha256": "a" * 64}

            with patch.object(intake, "ROOT", root), patch.object(intake, "BASE", base), \
                 patch.object(intake, "MANIFEST", manifest_path), patch.object(intake, "download", side_effect=fake_download) as mocked:
                self.assertEqual(intake.main(), 0)
                self.assertEqual(mocked.call_count, 20)
            saved = json.loads(manifest_path.read_text(encoding="utf-8"))
            self.assertTrue(all(not row.get("audio_rights_evidence_file") for row in saved["entries"]))
            report = json.loads((base / "LATEST_CHART_AUDIO_DOWNLOAD.json").read_text(encoding="utf-8"))
            self.assertEqual(report["status"], "AUDIO_INTAKE_COMPLETE")
            self.assertEqual(report["downloaded_count"], 20)

    def test_existing_chart_audio_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            base = root / "production" / "music_lyric_videos"
            output = base / "assets" / "chart_audio"
            output.mkdir(parents=True)
            existing = output / "global_01.mp3"
            existing.write_bytes(b"preserve this exact existing file")
            original = existing.read_bytes()
            manifest_path = base / "weekly_manifest.json"
            rows = []
            for territory in ("global", "philippines"):
                for rank in range(1, 11):
                    rows.append({
                        "territory": territory, "rank": rank,
                        "artist": f"{territory} Artist {rank}", "title": f"{territory} Track {rank}",
                        "audio_download_url": f"https://audio.example.test/{territory}/{rank}.mp3",
                    })
            manifest_path.write_text(json.dumps({"entries": rows}), encoding="utf-8")

            def fake_inspect(path):
                if path == existing:
                    raise ValueError("not a valid MP3 fixture")
                return {"bytes": 200000, "duration_seconds": 180.0, "sha256": "b" * 64}

            def fake_download(url, destination):
                destination.write_bytes(b"new file")
                return {"bytes": 200000, "duration_seconds": 180.0, "sha256": "b" * 64}

            with patch.object(intake, "ROOT", root), patch.object(intake, "BASE", base), \
                 patch.object(intake, "MANIFEST", manifest_path), patch.object(intake, "inspect_mp3", side_effect=fake_inspect), \
                 patch.object(intake, "download", side_effect=fake_download):
                self.assertEqual(intake.main(), 2)
            self.assertEqual(existing.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
