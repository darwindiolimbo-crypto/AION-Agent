import base64
import hashlib
import io
import json
import os
import struct
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

from scripts import generate_koalatv_original_audio as audio


def pcm_wav(duration_seconds=150, sample_rate=22050):
    frame_count = duration_seconds * sample_rate
    # 16-bit mono with safe peak, nonzero RMS and no silent runs.
    payload = struct.pack("<h", 3000) * frame_count
    output = io.BytesIO()
    with wave.open(output, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(payload)
    return output.getvalue()


class LocalAceStepAudioTests(unittest.TestCase):
    def test_local_provider_requires_self_hosted_mit_model(self):
        env = {
            "AION_ACE_STEP_MODE": "local",
            "AION_ACE_STEP_URL": "http://127.0.0.1:8002",
            "AION_ACE_STEP_MODEL_ID": "acemusic/acestep-v15-turbo",
            "AION_ACE_STEP_MODEL_LICENSE": "MIT",
            "AION_ACE_STEP_MODEL_LICENSE_URL": (
                "https://github.com/ACE-Music/ACE-Step-1.5/blob/main/LICENSE"
            ),
        }
        with patch.dict(os.environ, env, clear=True):
            config = audio.local_provider_config()
        self.assertEqual(config["mode"], "local")
        self.assertEqual(config["model_license"], "MIT")

    def test_rejects_hosted_ace_music_endpoint_even_when_local_mode_claimed(self):
        env = {
            "AION_ACE_STEP_MODE": "local",
            "AION_ACE_STEP_URL": "https://api.acemusic.ai",
            "AION_ACE_STEP_MODEL_ID": "acemusic/acestep-v15-turbo",
            "AION_ACE_STEP_MODEL_LICENSE": "MIT",
            "AION_ACE_STEP_MODEL_LICENSE_URL": (
                "https://github.com/ACE-Music/ACE-Step-1.5/blob/main/LICENSE"
            ),
        }
        with patch.dict(os.environ, env, clear=True):
            with self.assertRaisesRegex(ValueError, "Hosted ACE Music endpoints"):
                audio.local_provider_config()

    def test_remote_self_hosted_endpoint_requires_https(self):
        env = {
            "AION_ACE_STEP_MODE": "local",
            "AION_ACE_STEP_URL": "http://music.example.net:8002",
            "AION_ACE_STEP_MODEL_ID": "acemusic/acestep-v15-turbo",
            "AION_ACE_STEP_MODEL_LICENSE": "MIT",
            "AION_ACE_STEP_MODEL_LICENSE_URL": (
                "https://github.com/ACE-Music/ACE-Step-1.5/blob/main/LICENSE"
            ),
        }
        with patch.dict(os.environ, env, clear=True):
            with self.assertRaisesRegex(ValueError, "must use HTTPS"):
                audio.local_provider_config()

    def test_rejects_paid_or_non_mit_model(self):
        env = {
            "AION_ACE_STEP_MODE": "local",
            "AION_ACE_STEP_URL": "http://127.0.0.1:8002",
            "AION_ACE_STEP_MODEL_ID": "acemusic/acestep-v15-turbo",
            "AION_ACE_STEP_MODEL_LICENSE": "CUSTOM",
            "AION_ACE_STEP_MODEL_LICENSE_URL": "https://example.com/license",
        }
        with patch.dict(os.environ, env, clear=True):
            with self.assertRaisesRegex(ValueError, "Only the verified MIT-licensed"):
                audio.local_provider_config()

    def test_payload_requests_original_vocal_wav_with_full_lyrics(self):
        payload = audio.build_payload(
            "acemusic/acestep-v15-turbo",
            "Original bright synth-pop with warm lead vocal and a clear chorus.",
            "Original verse one\\nOriginal chorus\\nOriginal verse two",
            "en",
            180,
            -1,
        )
        self.assertEqual(payload["task_type"], "text2music")
        self.assertEqual(payload["modalities"], ["audio"])
        self.assertIs(payload["audio_config"]["instrumental"], False)
        self.assertEqual(payload["audio_config"]["duration"], 180)
        self.assertEqual(payload["audio_config"]["format"], "wav")
        self.assertIn("lyrics", payload)
        self.assertNotIn("seed", payload)

    def test_extracts_only_inline_wav_audio(self):
        raw = pcm_wav()
        data_url = "data:audio/wav;base64," + base64.b64encode(raw).decode("ascii")
        response = {"choices": [{"message": {"audio": [{"audio_url": {"url": data_url}}]}}]}
        self.assertEqual(audio.extract_wav(response), raw)

    def test_rejects_non_wav_audio_response(self):
        response = {"choices": [{"message": {"audio": [{
            "audio_url": {"url": "data:audio/mpeg;base64,QUJD"}
        }]}}]}
        with self.assertRaisesRegex(RuntimeError, "unsupported audio encoding"):
            audio.extract_wav(response)

    def test_wav_technical_metrics_require_full_song_and_clean_headroom(self):
        report = audio.inspect_wav(pcm_wav())
        self.assertEqual(report["duration_seconds"], 150.0)
        self.assertEqual(report["technical_checks"], "PASSED")
        self.assertLessEqual(report["sample_peak_dbfs"], -1.0)
        self.assertEqual(report["human_listening_review"], "PENDING")

    def test_rejects_short_placeholder_duration(self):
        with self.assertRaisesRegex(RuntimeError, "outside the required 150–240"):
            audio.inspect_wav(pcm_wav(duration_seconds=60))

    def test_gemini_lyrics_and_music_prompt_must_be_hash_bound(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            lyrics_path = root / "lyrics.txt"
            lyrics = ("Original lyric line with distinct wording.\\n" * 20).strip()
            lyrics_path.write_text(lyrics, encoding="utf-8")
            prompt = (
                "A unique cinematic synth-pop song with warm lead vocals, "
                "original melody and uplifting chorus."
            )
            evidence_path = root / "evidence.json"
            evidence_path.write_text(json.dumps({
                "prompt_provider": "Gemini",
                "model": "gemini-test",
                "generated_at": "2026-12-04T12:00:00Z",
                "territory": "global",
                "rank": 1,
                "artist": "Trend Reference Artist",
                "title": "Trend Reference Song",
                "chart_week": "2026-12-05",
                "lyrics_sha256": hashlib.sha256(lyrics.encode()).hexdigest(),
                "music_prompt": prompt,
                "originality_attestation": {"original_lyrics": True},
            }), encoding="utf-8")
            entry = {
                "territory": "global", "rank": 1,
                "artist": "Trend Reference Artist", "title": "Trend Reference Song",
                "chart_week": "2026-12-05",
                "lyrics_file": "lyrics.txt",
                "music_prompt": prompt,
                "music_prompt_provider": "gemini",
                "music_prompt_evidence_file": "evidence.json",
            }
            with patch.object(audio, "ROOT", root):
                result = audio.validate_track_prompt(entry)
            self.assertEqual(result[0], lyrics)
            self.assertEqual(result[1], prompt)

    def test_missing_local_provider_fails_without_manifest_mutation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest_path = root / "weekly_manifest.json"
            original = b'{"week_key":"2026-W49","entries":[]}'
            manifest_path.write_bytes(original)
            report_path = root / "LATEST_ORIGINAL_AUDIO_GENERATION_RUN.json"
            with patch.object(audio, "BASE", root), \
                 patch.object(audio, "MANIFEST", manifest_path), \
                 patch.object(audio, "REPORT", report_path), \
                 patch.dict(os.environ, {}, clear=True):
                self.assertEqual(audio.main(), 2)
            report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(report["status"], "BLOCKED_LOCAL_ACE_STEP_NOT_CONFIGURED")
            self.assertEqual(report["generated_count"], 0)
            self.assertFalse(report["manifest_modified"])
            self.assertEqual(manifest_path.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
