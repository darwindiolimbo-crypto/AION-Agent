import json
import tempfile
import hashlib
import unittest
import wave
from array import array
from datetime import date
from pathlib import Path
from PIL import Image
from unittest.mock import patch

from scripts import music_lyric_video_pipeline as pipeline


class MusicLyricPipelineTests(unittest.TestCase):
    def test_requested_render_with_no_eligible_entries_returns_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            base = root / "production" / "music_lyric_videos"
            base.mkdir(parents=True)
            manifest = base / "weekly_manifest.json"
            manifest.write_text('{"week_key":"2026-W49","entries":[]}', encoding="utf-8")
            with patch.object(pipeline, "ROOT", root), patch.object(pipeline, "BASE", base), patch.object(pipeline, "MANIFEST", manifest), patch.object(pipeline, "OUTPUT", base / "rendered"):
                self.assertEqual(pipeline.run(render=True), 2)
                self.assertTrue((base / "LATEST_RUN.md").is_file())

    def test_manifest_rejects_partial_catchup_slate(self):
        result = pipeline.validate_manifest({"week_key": "2026-W48", "entries": []}, today=date(2026, 11, 29))
        manifest_errors = [error for item in result if item["index"] == 0 for error in item["errors"]]
        self.assertTrue(any("must contain exactly ranks 1" in error for error in manifest_errors))

    def test_manifest_rejects_ranked_replacement_beyond_top_ten(self):
        entry = {
            "territory": "philippines", "rank": 11, "artist": "LANY", "title": "XXL",
            "chart": "Example Chart", "chart_week": "2026-11-28", "source_url": "https://example.com/chart",
        }
        errors = pipeline.validate_entry(entry, today=date(2026, 12, 2))
        self.assertTrue(any("rank must be an integer" in error for error in errors))

    def test_manifest_rejects_more_than_ten_tracks_per_chart(self):
        entries = [
            {"territory": "philippines", "rank": (index % 10) + 1,
             "artist": f"Artist {index}", "title": f"Track {index}",
             "chart": "Example Chart", "chart_week": "2026-11-23", "source_url": "https://example.com/chart"}
            for index in range(11)
        ]
        result = pipeline.validate_manifest({"entries": entries}, today=date(2026, 11, 29))
        errors = [error for item in result if item["index"] == 0 for error in item["errors"]]
        self.assertTrue(any("philippines chart must contain exactly ranks 1" in x for x in errors))

    def test_same_recording_is_valid_on_both_independent_charts(self):
        base = {
            "artist": "Artist", "title": "Track", "chart": "Example Chart", "chart_week": "2026-11-23",
            "source_url": "https://example.com/chart", "rank": 1,
            "audio_file": "missing.mp3", "lyrics_file": "missing.lrc",
            "background_file": "missing.jpg", "rights": {},
        }
        entries = [
            dict(base, territory="philippines"),
            dict(base, territory="global", rank=2),
        ]
        result = pipeline.validate_manifest({"entries": entries}, today=date(2026, 11, 29))
        self.assertFalse(any("duplicate recording" in error for item in result for error in item["errors"]))

    def test_manifest_deduplicates_accents_and_punctuation_within_same_chart(self):
        base = {
            "chart_week": "2026-11-28", "source_url": "https://example.com/chart",
            "audio_file": "missing.mp3", "lyrics_file": "missing.lrc",
            "background_file": "missing.jpg", "rights": {},
        }
        entries = [
            dict(base, territory="global", rank=1, artist="ADELA", title="Ain't In LA"),
            dict(base, territory="global", rank=12, artist="ADÉLA", title="Aint In LA!"),
        ]
        result = pipeline.validate_manifest({"entries": entries}, today=date(2026, 12, 2))
        self.assertTrue(any("duplicate recording within global chart" in error for item in result for error in item["errors"]))

    def test_original_release_requires_owner_attestation_not_chart_song_clearance(self):
        entry = {
            "territory": "global", "rank": 1, "artist": "Chart Artist", "title": "Chart Song",
            "chart": "Example Chart", "chart_week": "2026-11-28",
            "source_url": "https://example.com/chart",
            "creative_work": {
                "is_original": True, "artist": "KoalaTV Original",
                "title": "New Light GL01",
            },
            "original_work_rights": {"status": "PENDING_OWNER_CONFIRMATION"},
            "audio_file": "missing.wav", "lyrics_file": "missing.lrc",
            "background_file": "missing.jpg",
        }
        errors = pipeline.validate_entry(entry, today=date(2026, 12, 2), include_rights=True)
        self.assertTrue(any(error.startswith("original work ownership:") for error in errors))
        self.assertFalse(any(error.startswith("master recording:") for error in errors))
        self.assertFalse(any(error.startswith("composition/lyrics:") for error in errors))

    def test_owner_directed_aion_original_accepts_evidence_bound_koalatv_rights_holder(self):
        import json
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            evidence = root / "production" / "music_lyric_videos" / "assets" / "owner.json"
            evidence.parent.mkdir(parents=True)
            attestation = {
                "status": "OWNER_ATTESTED", "rights_holder": "KoalaTV",
                "attestation_source": "explicit_channel_owner_directive_2026-12-03",
                "license_reference": "KOALATV-AION-ORIGINAL-test",
                "evidence_file": "production/music_lyric_videos/assets/owner.json",
                "scope": "AION-generated original instrumental, lyrics, artwork and rendered video only; excludes third-party materials.",
                "youtube_upload_authorized": True,
            }
            evidence.write_text(json.dumps({
                "owner_attestation": attestation,
                "generation": {"status": "GENERATED_AND_VERIFIED"},
            }), encoding="utf-8")
            entry = {
                "territory": "global", "rank": 1, "artist": "Chart Artist", "title": "Chart Song",
                "chart": "Example Chart", "chart_week": "2026-11-28",
                "source_url": "https://example.com/chart",
                "creative_work": {"is_original": True, "artist": "KoalaTV Original", "title": "Original"},
                "original_work_rights": attestation,
                "audio_file": "missing.wav", "lyrics_file": "missing.lrc",
                "background_file": "missing.jpg",
            }
            with patch.object(pipeline, "ROOT", root), patch.object(
                pipeline, "ASSETS", evidence.parent
            ):
                errors = pipeline.validate_entry(entry, today=date(2026, 12, 3))
            self.assertFalse(any(error.startswith("original work ownership:") for error in errors), errors)
            entry["original_work_rights"] = dict(attestation, rights_holder="")
            with patch.object(pipeline, "ROOT", root), patch.object(
                pipeline, "ASSETS", evidence.parent
            ):
                errors = pipeline.validate_entry(entry, today=date(2026, 12, 3))
            self.assertTrue(any("rights_holder" in error for error in errors))

    def test_entry_blocks_missing_permissions_and_assets(self):
        entry = {
            "territory": "philippines", "rank": 1, "artist": "Artist", "title": "Track",
            "chart": "Example Chart", "chart_week": "2026-11-23", "source_url": "https://example.com/chart",
            "rights": {}, "audio_file": "missing.mp3", "lyrics_file": "missing.lrc",
            "background_file": "missing.jpg",
        }
        errors = pipeline.validate_entry(entry, today=date(2026, 11, 29))
        self.assertFalse(any("master recording" in x for x in errors))
        self.assertFalse(any("composition/lyrics" in x for x in errors))
        self.assertTrue(any("audio:" in x for x in errors))
        self.assertTrue(any("timed lyrics" in x for x in errors))

    def test_asset_path_cannot_escape_asset_directory(self):
        with self.assertRaisesRegex(ValueError, "inside"):
            pipeline.safe_asset("../../secrets.json", {".json"})

    def test_lrc_parser_reads_timestamped_lines(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test.lrc"
            path.write_text("[00:01.20]First line\n[00:03.50]Second line\n", encoding="utf-8")
            self.assertEqual(pipeline.parse_lrc(path), [(1.2, "First line"), (3.5, "Second line")])

    def test_chart_recording_rights_metadata_is_not_a_preupload_gate(self):
        import tempfile
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            assets = root / "production" / "music_lyric_videos" / "assets"
            assets.mkdir(parents=True)
            for name, content in (("master.txt", "license"), ("composition.txt", "license"),
                                  ("audio.wav", "audio"), ("lyrics.lrc", "[00:01.00]line"),
                                  ("background.jpg", "gifplaceholder")):
                (assets / name).write_text(content, encoding="utf-8")
            # The validator decodes every supplied audio asset. Use real PCM WAV
            # bytes here so this test isolates derivative-edit permission logic.
            audio_path = assets / "audio.wav"
            sample_rate = 8000
            samples = array("h", (
                int(6000 * __import__("math").sin(2 * __import__("math").pi * 440 * i / sample_rate))
                for i in range(sample_rate * 3)
            ))
            with wave.open(str(audio_path), "wb") as audio:
                audio.setnchannels(1)
                audio.setsampwidth(2)
                audio.setframerate(sample_rate)
                audio.writeframes(samples.tobytes())
            permission = {
                "evidence_file": "production/music_lyric_videos/assets/master.txt",
                "status": "CLEARED", "rights_holder": "Verified Rights Holder",
                "license_reference": "LIC-123", "territory": "Worldwide",
                "term_start": "2020-01-01", "term_end": "2099-12-31",
                "youtube_sync": True, "monetization": True, "derivative_edits": False,
            }
            entry = {
                "territory": "philippines", "rank": 1, "artist": "Artist", "title": "Track",
                "chart": "Example Chart", "chart_week": "2026-11-23", "source_url": "https://example.com/chart",
                "rights": {},
                "audio_file": "production/music_lyric_videos/assets/audio.wav",
                "lyrics_file": "production/music_lyric_videos/assets/lyrics.lrc",
                "background_file": "production/music_lyric_videos/assets/background.jpg",
            }
            with patch.object(pipeline, "ROOT", root), patch.object(pipeline, "ASSETS", assets):
                errors = pipeline.validate_entry(entry, today=date(2026, 11, 29))
            self.assertFalse(any(error.startswith("rights:") for error in errors), errors)

    def test_background_accepts_verified_gemini_apps_and_api_jpg_provenance(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            assets = root / "production" / "music_lyric_videos" / "assets"
            assets.mkdir(parents=True)
            jpg_path = assets / "song_background.jpg"
            Image.new("RGB", (1280, 720), color=(20, 30, 90)).save(jpg_path, format="JPEG")
            digest = hashlib.sha256(jpg_path.read_bytes()).hexdigest()
            evidence_rel = "production/music_lyric_videos/assets/song_background.evidence.json"
            entry = {
                "territory": "global", "rank": 1, "artist": "Artist", "title": "Track",
                "chart": "Example Chart", "chart_week": "2026-11-28",
                "source_url": "https://example.com/chart",
                "audio_file": "production/music_lyric_videos/assets/audio.mp3",
                "lyrics_file": "production/music_lyric_videos/assets/lyrics.lrc",
                "srt_file": "production/music_lyric_videos/assets/lyrics.srt",
                "background_file": "production/music_lyric_videos/assets/song_background.jpg",
                "background_generation": {
                    "provider": "not_gemini_image", "model": "Gemini Apps",
                    "generated_at": "2026-12-02T00:00:00Z",
                    "prompt": "Create a title-specific scene for Track",
                    "visual_relevance": "A cinematic ocean scene reflecting Track.",
                    "response_evidence": evidence_rel,
                    "sha256": digest,
                    "status": "GENERATED_AND_VERIFIED",
                },
            }
            evidence_path = root / evidence_rel
            evidence_path.write_text(json.dumps({
                "provider": "gemini_apps",
                "source_method": "owner_generated_in_free_gemini_apps_and_saved_to_android_downloads",
                "source_download": "/storage/emulated/0/Download/song_background.png",
                "generated_at": "2026-12-02T00:00:00Z",
                "prompt": "Create a title-specific scene for Track",
                "note": "Owner-generated Gemini Apps source; this is not a Google-signed provenance receipt.",
                "image_path": entry["background_file"],
                "sha256": digest,
                "track": {"territory": "global", "rank": 1, "artist": "Artist",
                          "title": "Track", "chart_week": "2026-11-28"},
            }), encoding="utf-8")
            with patch.object(pipeline, "ROOT", root), patch.object(pipeline, "ASSETS", assets):
                errors = pipeline.validate_entry(entry, include_rights=False)
            self.assertTrue(any("image must originate from Gemini image generation" in error for error in errors), errors)

            entry["background_generation"]["provider"] = "gemini_image"
            with patch.object(pipeline, "ROOT", root), patch.object(pipeline, "ASSETS", assets):
                errors = pipeline.validate_entry(entry, include_rights=False)
            self.assertFalse(any(error.startswith("background:") for error in errors), errors)

            evidence_doc = json.loads(evidence_path.read_text(encoding="utf-8"))
            evidence_doc.update({
                "provider": "gemini_api",
                "generated_at": "2026-12-02T00:00:00Z",
                "prompt": entry["background_generation"]["prompt"],
                "request_receipt": {
                    "provider": "google_genai", "http_status": 200,
                    "model": "imagen-3.0-generate-002",
                    "generated_at": "2026-12-02T00:00:00Z",
                },
            })
            entry["background_generation"]["model"] = "imagen-3.0-generate-002"
            evidence_path.write_text(json.dumps(evidence_doc), encoding="utf-8")
            with patch.object(pipeline, "ROOT", root), patch.object(pipeline, "ASSETS", assets):
                errors = pipeline.validate_entry(entry, include_rights=False)
            self.assertFalse(any(error.startswith("background:") for error in errors), errors)

            evidence_doc["request_receipt"]["http_status"] = 403
            evidence_path.write_text(json.dumps(evidence_doc), encoding="utf-8")
            with patch.object(pipeline, "ROOT", root), patch.object(pipeline, "ASSETS", assets):
                errors = pipeline.validate_entry(entry, include_rights=False)
            self.assertTrue(any("Gemini API success receipt is missing" in error for error in errors), errors)

    def test_manifest_rejects_reused_jpg_background_across_songs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            assets = root / "production" / "music_lyric_videos" / "assets"
            assets.mkdir(parents=True)
            jpg_path = assets / "reused.jpg"
            Image.new("RGB", (1280, 720), color=(0, 120, 0)).save(jpg_path, format="JPEG")
            shared = "production/music_lyric_videos/assets/reused.jpg"
            common = {
                "chart": "Example Chart", "chart_week": "2026-11-28",
                "source_url": "https://example.com/chart",
                "audio_file": "missing.mp3", "lyrics_file": "missing.lrc",
                "background_file": shared,
            }
            entries = [
                dict(common, territory="global", rank=1, artist="Artist A", title="Song A"),
                dict(common, territory="global", rank=2, artist="Artist B", title="Song B"),
            ]
            with patch.object(pipeline, "ROOT", root), patch.object(pipeline, "ASSETS", assets):
                result = pipeline.validate_manifest({"entries": entries},
                                                    today=date(2026, 12, 3),
                                                    include_rights=False)
            duplicate_errors = [
                error for item in result for error in item["errors"]
                if "duplicate JPG path or identical JPG bytes" in error
            ]
            self.assertEqual(len(duplicate_errors), 2)

    def test_background_rejects_undersized_jpg(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            assets = root / "production" / "music_lyric_videos" / "assets"
            assets.mkdir(parents=True)
            static_path = assets / "small.jpg"
            Image.new("RGB", (640, 360), color=(0, 0, 0)).save(static_path, format="JPEG")
            entry = {
                "territory": "global", "rank": 1, "artist": "Artist", "title": "Track",
                "chart": "Example Chart", "chart_week": "2026-11-28",
                "source_url": "https://example.com/chart",
                "audio_file": "missing.mp3", "lyrics_file": "missing.lrc",
                "background_file": "production/music_lyric_videos/assets/small.jpg",
                "background_generation": {
                    "provider": "gemini_image", "model": "Gemini Apps",
                    "generated_at": "2026-12-02T00:00:00Z", "prompt": "Track image prompt",
                    "visual_relevance": "relevant",
                    "response_evidence": "production/music_lyric_videos/assets/missing.evidence.json",
                    "sha256": hashlib.sha256(static_path.read_bytes()).hexdigest(),
                    "status": "GENERATED_AND_VERIFIED",
                },
            }
            with patch.object(pipeline, "ROOT", root), patch.object(pipeline, "ASSETS", assets):
                errors = pipeline.validate_entry(entry, include_rights=False)
            self.assertTrue(any("JPG must be at least 1280x720" in error
                                for error in errors), errors)


if __name__ == "__main__":
    unittest.main()
