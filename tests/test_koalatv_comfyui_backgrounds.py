import base64
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import generate_koalatv_comfyui_backgrounds as generator
from scripts.ai_video_generator import download_outputs


class KoalaTVComfyUIPromptTests(unittest.TestCase):
    def valid_entry(self, root):
        import hashlib
        evidence_path = root / "prompt-evidence.json"
        audio_path = root / "original-vocal.wav"
        lyrics_path = root / "original-lyrics.txt"
        audio_path.write_bytes(b"original-vocal-audio-bytes")
        lyrics_path.write_text(
            "Original lyrics line one.\\nOriginal lyrics line two.\\n",
            encoding="utf-8",
        )
        prompt = (
            "Create a 16:9 cinematic animated scene grounded in this original song's "
            "actual vocal recording and lyrics, with distinct moving imagery and no text."
        )
        evidence_path.write_text(json.dumps({
            "prompt_provider": "Gemini",
            "model": "gemini-test-model",
            "generated_at": "2026-12-04T12:00:00Z",
            "territory": "global",
            "rank": 1,
            "artist": "Original Artist",
            "title": "Original Track",
            "chart_week": "2026-12-05",
            "source_basis": "original_vocal_audio_and_lyrics",
            "audio_sha256": hashlib.sha256(audio_path.read_bytes()).hexdigest(),
            "lyrics_sha256": hashlib.sha256(lyrics_path.read_bytes()).hexdigest(),
            "prompt": prompt,
        }), encoding="utf-8")
        entry = {
            "territory": "global",
            "rank": 1,
            "artist": "Original Artist",
            "title": "Original Track",
            "chart_week": "2026-12-05",
            "audio_file": "original-vocal.wav",
            "lyrics_file": "original-lyrics.txt",
            "background_prompt_provider": "gemini",
            "background_prompt": prompt,
            "background_prompt_evidence_file": "prompt-evidence.json",
        }
        return entry, evidence_path

    def test_accepts_track_bound_gemini_prompt_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            entry, evidence = self.valid_entry(root)
            with patch.object(generator, "ROOT", root):
                prompt, path, record = generator.validate_gemini_prompt(entry)
            self.assertEqual(prompt, entry["background_prompt"])
            self.assertEqual(path, evidence)
            self.assertEqual(record["model"], "gemini-test-model")

    def test_rejects_prompt_evidence_bound_to_another_chart_rank(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            entry, evidence_path = self.valid_entry(root)
            evidence = json.loads(evidence_path.read_text())
            evidence["rank"] = 2
            evidence_path.write_text(json.dumps(evidence), encoding="utf-8")
            with patch.object(generator, "ROOT", root):
                with self.assertRaisesRegex(ValueError, "not bound to this track"):
                    generator.validate_gemini_prompt(entry)

    def test_rejects_non_gemini_or_missing_prompt_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            entry, _ = self.valid_entry(root)
            entry["background_prompt_provider"] = "pillow"
            with patch.object(generator, "ROOT", root):
                with self.assertRaisesRegex(ValueError, "must be gemini"):
                    generator.validate_gemini_prompt(entry)

    def test_rejects_timezone_free_prompt_timestamp(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            entry, evidence_path = self.valid_entry(root)
            evidence = json.loads(evidence_path.read_text())
            evidence["generated_at"] = "2026-12-04T12:00:00"
            evidence_path.write_text(json.dumps(evidence), encoding="utf-8")
            with patch.object(generator, "ROOT", root):
                with self.assertRaisesRegex(ValueError, "include a timezone"):
                    generator.validate_gemini_prompt(entry)

    def test_rejects_comfyui_workflow_with_more_than_one_gif_output(self):
        outputs = {
            "node-1": {
                "gifs": [
                    {"filename": "first.gif"},
                    {"filename": "second.gif"},
                ]
            }
        }
        with tempfile.TemporaryDirectory() as directory, \
             patch("scripts.ai_video_generator._request") as request:
            with self.assertRaisesRegex(RuntimeError, "exactly one GIF"):
                download_outputs(
                    "https://comfy.example",
                    outputs,
                    Path(directory),
                    require_gif=True,
                    track_key="global-1-song",
                )
            request.assert_not_called()

    def test_loads_api_workflow_from_base64_and_requires_prompt_slots(self):
        workflow = {
            "1": {"inputs": {"text": "{{PROMPT}}"}},
            "2": {"inputs": {"text": "{{NEGATIVE_PROMPT}}"}},
        }
        encoded = base64.b64encode(json.dumps(workflow).encode()).decode()
        with patch.dict("os.environ", {
            "AION_COMFYUI_WORKFLOW_JSON_B64": encoded,
            "AION_COMFYUI_WORKFLOW_FILE": "",
        }):
            loaded, digest = generator.load_workflow()
        self.assertEqual(loaded, workflow)
        self.assertEqual(len(digest), 64)

    def test_missing_comfyui_endpoint_fails_without_manifest_mutation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            report_path = root / "LATEST_BACKGROUND_GENERATION_RUN.json"
            manifest_path = root / "weekly_manifest.json"
            manifest_bytes = b'{"entries":[]}'
            manifest_path.write_bytes(manifest_bytes)
            with patch.object(generator, "ROOT", root), \
                 patch.object(generator, "BASE", root), \
                 patch.object(generator, "MANIFEST", manifest_path), \
                 patch.object(generator, "REPORT", report_path), \
                 patch.dict("os.environ", {"AION_COMFYUI_URL": ""}):
                self.assertEqual(generator.main(), 2)
            report = json.loads(report_path.read_text())
            self.assertEqual(report["status"], "BLOCKED_COMFYUI_NOT_CONFIGURED")
            self.assertEqual(report["generated_count"], 0)
            self.assertIs(report["manifest_modified"], False)
            self.assertEqual(manifest_path.read_bytes(), manifest_bytes)


if __name__ == "__main__":
    unittest.main()
