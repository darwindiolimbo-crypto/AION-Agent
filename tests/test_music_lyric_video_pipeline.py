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

    def test_manifest_accepts_partial_catchup_slate(self):
        result = pipeline.validate_manifest({"week_key": "2026-W48", "entries": []}, today=date(2026, 11, 29))
        manifest_errors = [error for item in result if item["index"] == 0 for error in item["errors"]]
        self.assertEqual(manifest_errors, [])

    def test_manifest_accepts_ranked_replacement_beyond_top_ten(self):
        entry = {
            "territory": "philippines", "rank": 11, "artist": "LANY", "title": "XXL",
            "chart": "Example Chart", "chart_week": "2026-11-28", "source_url": "https://example.com/chart",
        }
        errors = pipeline.validate_entry(entry, today=date(2026, 12, 2))
        self.assertFalse(any("rank must be an integer" in error for error in errors))

    def test_manifest_rejects_more_than_ten_tracks_per_chart(self):
        entries = [
            {"territory": "philippines", "rank": (index % 10) + 1,
             "artist": f"Artist {index}", "title": f"Track {index}",
             "chart": "Example Chart", "chart_week": "2026-11-23", "source_url": "https://example.com/chart"}
            for index in range(11)
        ]
        result = pipeline.validate_manifest({"entries": entries}, today=date(2026, 11, 29))
        errors = [error for item in result if item["index"] == 0 for error in item["errors"]]
        self.assertTrue(any("maximum 10 philippines tracks allowed" in x for x in errors))

    def test_same_recording_is_valid_on_both_independent_charts(self):
        base = {
            "artist": "Artist", "title": "Track", "chart": "Example Chart", "chart_week": "2026-11-23",
            "source_url": "https://example.com/chart", "rank": 1,
            "audio_file": "missing.mp3", "lyrics_file": "missing.lrc",
            "background_file": "missing.png", "rights": {},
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
            "background_file": "missing.png", "rights": {},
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
            "background_file": "missing.gif",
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
                "background_file": "missing.gif",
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
            "background_file": "missing.png",
        }
        errors = pipeline.validate_entry(entry, today=date(2026, 11, 29))
        self.assertTrue(any("master recording" in x for x in errors))
        self.assertTrue(any("composition/lyrics" in x for x in errors))
        self.assertTrue(any("audio:" in x for x in errors))
        self.assertTrue(any("timed lyrics:" in x for x in errors))

    def test_asset_path_cannot_escape_asset_directory(self):
        with self.assertRaisesRegex(ValueError, "inside"):
            pipeline.safe_asset("../../secrets.json", {".json"})

    def test_lrc_parser_reads_timestamped_lines(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test.lrc"
            path.write_text("[00:01.20]First line\n[00:03.50]Second line\n", encoding="utf-8")
            self.assertEqual(pipeline.parse_lrc(path), [(1.2, "First line"), (3.5, "Second line")])

    def test_permission_requires_derivative_edit_rights(self):
        import tempfile
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            assets = root / "production" / "music_lyric_videos" / "assets"
            assets.mkdir(parents=True)
            for name, content in (("master.txt", "license"), ("composition.txt", "license"),
                                  ("audio.wav", "audio"), ("lyrics.lrc", "[00:01.00]line"),
                                  ("background.gif", "gifplaceholder")):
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
                "rights": {"master": permission, "composition": dict(permission,
                    evidence_file="production/music_lyric_videos/assets/composition.txt")},
                "audio_file": "production/music_lyric_videos/assets/audio.wav",
                "lyrics_file": "production/music_lyric_videos/assets/lyrics.lrc",
                "background_file": "production/music_lyric_videos/assets/background.gif",
            }
            with patch.object(pipeline, "ROOT", root), patch.object(pipeline, "ASSETS", assets):
                errors = pipeline.validate_entry(entry, today=date(2026, 11, 29))
            self.assertTrue(any("derivative-edit permission not confirmed" in x for x in errors))

    def test_background_requires_gemini_animated_gif_and_hash_provenance(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            assets = root / "production" / "music_lyric_videos" / "assets"
            assets.mkdir(parents=True)
            gif_path = assets / "song_background.gif"
            frames = [Image.new("RGB", (640, 360), color=(index * 100, 0, 0))
                      for index in range(2)]
            frames[0].save(gif_path, save_all=True, append_images=frames[1:],
                           duration=[600, 600], loop=0)
            digest = hashlib.sha256(gif_path.read_bytes()).hexdigest()
            entry = {
                "territory": "global", "rank": 1, "artist": "Artist", "title": "Track",
                "chart": "Example Chart", "chart_week": "2026-11-28",
                "source_url": "https://example.com/chart",
                "audio_file": "production/music_lyric_videos/assets/audio.mp3",
                "lyrics_file": "production/music_lyric_videos/assets/lyrics.lrc",
                "background_file": "production/music_lyric_videos/assets/song_background.gif",
                "background_generation": {
                    "provider": "not_gemini_image", "model": "gemini-test-image-model",
                    "generated_at": "2026-12-02T00:00:00Z",
                    "prompt": "Create a song-specific animated background",
                    "visual_relevance": "A cinematic ocean at blue hour with distant lighthouse beams, based on the track-specific prompt.",
                    "response_evidence": "production/music_lyric_videos/assets/background_generation_evidence/song.json",
                    "frame_count": 2, "sha256": digest,
                    "status": "GENERATED_AND_VERIFIED",
                },
            }
            evidence_path = root / entry["background_generation"]["response_evidence"]
            evidence_path.parent.mkdir(parents=True)
            evidence_path.write_text(json.dumps({
                "provider": "gemini_image", "model": "gemini-test-image-model",
                "prompt_provider": "gemini", "prompt_model": "gemini-2.5-flash",
                "prompt": entry["background_generation"]["prompt"],
                "sha256": digest, "gif_path": entry["background_file"],
                "track": {"territory": "global", "rank": 1, "artist": "Artist",
                          "title": "Track", "chart_week": "2026-11-28"},
            }), encoding="utf-8")
            with patch.object(pipeline, "ROOT", root), patch.object(pipeline, "ASSETS", assets):
                errors = pipeline.validate_entry(entry, include_rights=False)
            self.assertTrue(any("actual image source must be Gemini image output" in error for error in errors), errors)

            # Gemini image output supplies the visual asset; FFmpeg in Termux assembles the GIF.
            entry["background_generation"].update({
                "provider": "gemini_image",
                "model": "gemini-test-image-model",
                "prompt_provider": "gemini",
                "prompt_model": "gemini-2.5-flash",
            })
            with patch.object(pipeline, "ROOT", root), patch.object(pipeline, "ASSETS", assets):
                errors = pipeline.validate_entry(entry, include_rights=False)
            self.assertFalse(any(error.startswith("background:") for error in errors), errors)

    def test_manifest_rejects_reused_gif_background_across_songs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            assets = root / "production" / "music_lyric_videos" / "assets"
            assets.mkdir(parents=True)
            gif_path = assets / "reused.gif"
            frames = [Image.new("RGB", (640, 360), color=(0, index * 120, 0))
                      for index in range(2)]
            frames[0].save(gif_path, save_all=True, append_images=frames[1:],
                           duration=[600, 600], loop=0)
            shared = "production/music_lyric_videos/assets/reused.gif"
            common = {
                "chart": "Example Chart", "chart_week": "2026-11-28",
                "source_url": "https://example.com/chart",
                "audio_file": "missing.wav", "lyrics_file": "missing.lrc",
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
                if "duplicate GIF path or identical GIF bytes" in error
            ]
            self.assertEqual(len(duplicate_errors), 2)

    def test_background_rejects_static_image_even_if_named_as_gif(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            assets = root / "production" / "music_lyric_videos" / "assets"
            assets.mkdir(parents=True)
            static_path = assets / "static.gif"
            Image.new("RGB", (640, 360), color=(0, 0, 0)).save(static_path, format="GIF")
            entry = {
                "territory": "global", "rank": 1, "artist": "Artist", "title": "Track",
                "chart": "Example Chart", "chart_week": "2026-11-28",
                "source_url": "https://example.com/chart",
                "audio_file": "missing.mp3", "lyrics_file": "missing.lrc",
                "background_file": "production/music_lyric_videos/assets/static.gif",
                "background_generation": {
                    "provider": "gemini_image", "model": "gemini-test-image-model",
                    "generated_at": "2026-12-02T00:00:00Z", "prompt": "prompt",
                    "visual_relevance": "relevant", "frame_count": 1,
                    "sha256": hashlib.sha256(static_path.read_bytes()).hexdigest(),
                    "status": "GENERATED_AND_VERIFIED",
                },
            }
            with patch.object(pipeline, "ROOT", root), patch.object(pipeline, "ASSETS", assets):
                errors = pipeline.validate_entry(entry, include_rights=False)
            self.assertTrue(any("animated GIF with more than one frame" in error
                                for error in errors), errors)


if __name__ == "__main__":
    unittest.main()
