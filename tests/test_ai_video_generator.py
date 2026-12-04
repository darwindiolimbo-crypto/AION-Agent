import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from scripts.ai_video_generator import _replace, validate_animated_gif
from scripts import generate_koalatv_backgrounds as legacy_backgrounds


def gif_bytes(size=(1600, 900), frames=2):
    images = [
        Image.new("RGB", size, (index * 60, 30, 100))
        for index in range(frames)
    ]
    output = io.BytesIO()
    images[0].save(
        output,
        format="GIF",
        save_all=True,
        append_images=images[1:],
        duration=120,
        loop=0,
    )
    return output.getvalue()


class ComfyUIWorkflowTemplateTests(unittest.TestCase):
    def test_replaces_positive_and_negative_prompt_placeholders(self):
        workflow = {
            "1": {"inputs": {"text": "{{PROMPT}}"}},
            "2": {"inputs": {"text": "{{NEGATIVE_PROMPT}}"}},
        }
        result = _replace(workflow, "a lighthouse at dusk", "text, flicker")
        self.assertEqual(result["1"]["inputs"]["text"], "a lighthouse at dusk")
        self.assertEqual(result["2"]["inputs"]["text"], "text, flicker")

    def test_replaces_nested_values_without_mutating_original(self):
        workflow = {"node": {"inputs": {"text": "{{PROMPT}}"}}}
        result = _replace(workflow, "ocean", "")
        self.assertEqual(workflow["node"]["inputs"]["text"], "{{PROMPT}}")
        self.assertEqual(result["node"]["inputs"]["text"], "ocean")

    def test_accepts_real_animated_16_by_9_gif_and_hashes_it(self):
        raw = gif_bytes()
        result = validate_animated_gif(raw)
        self.assertEqual(result["format"], "GIF")
        self.assertGreaterEqual(result["frame_count"], 2)
        self.assertEqual(result["width"], 1600)
        self.assertEqual(result["height"], 900)
        self.assertEqual(len(result["sha256"]), 64)

    def test_rejects_still_gif(self):
        with self.assertRaisesRegex(RuntimeError, "not animated"):
            validate_animated_gif(gif_bytes(frames=1))

    def test_rejects_non_gif_file_renamed_to_gif(self):
        with self.assertRaisesRegex(RuntimeError, "not a GIF"):
            validate_animated_gif(b"\x00\x00\x00\x18ftypmp42")

    def test_rejects_wrong_aspect_ratio_gif(self):
        with self.assertRaisesRegex(RuntimeError, "16:9"):
            validate_animated_gif(gif_bytes(size=(1024, 1024)))

    def test_legacy_pillow_background_generator_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            report_path = root / "LATEST_BACKGROUND_GENERATION_RUN.json"
            with patch.object(legacy_backgrounds, "BASE", root), \
                 patch.object(legacy_backgrounds, "REPORT", report_path):
                self.assertEqual(legacy_backgrounds.main(), 2)
            report = __import__("json").loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(report["status"], "BLOCKED_COMFYUI_GIF_PROVIDER_NOT_CONFIGURED")
            self.assertEqual(report["generated_count"], 0)
            self.assertEqual(report["files_created"], [])
            self.assertIs(report["manifest_modified"], False)


if __name__ == "__main__":
    unittest.main()
