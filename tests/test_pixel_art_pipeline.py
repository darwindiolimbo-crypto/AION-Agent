import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import pixel_art_pipeline


class PixelArtPipelineTests(unittest.TestCase):
    def test_requires_assigned_pixel_workers_and_real_task_id(self):
        self.assertEqual(
            pixel_art_pipeline.build_pixel_episode_assets({"id": "1", "assigned_agents": []})["status"],
            "blocked",
        )
        assigned = list(pixel_art_pipeline.PIXEL_WORKERS)
        self.assertEqual(
            pixel_art_pipeline.build_pixel_episode_assets({"assigned_agents": assigned})["status"],
            "blocked",
        )

    def test_generates_distinct_named_characters_and_contract_manifests_without_circular_status_gate(self):
        with tempfile.TemporaryDirectory() as directory:
            task = {
                "id": "task-unit-1",
                "episode_id": "episode-unit-1",
                "assigned_agents": list(pixel_art_pipeline.PIXEL_WORKERS),
                # No specialist status is required to create the assets they consume.
                "agent_statuses": {},
            }
            with patch.object(pixel_art_pipeline, "ROOT", Path(directory)), patch.object(
                pixel_art_pipeline, "_stamp", return_value="20261211T000000Z"
            ):
                result = pixel_art_pipeline.build_pixel_episode_assets(task)

            self.assertEqual(result["status"], "generated")
            self.assertEqual(result["frame_count"], 48)
            output = Path(directory) / result["output_dir"]
            expected = {
                "visual_bible.json",
                "sprite_manifest.json",
                "animation_manifest.json",
                "scene_manifest.json",
                "manifest.json",
                "bobby_spritesheet.png",
                "koko_spritesheet.png",
                "environment_background.png",
            }
            self.assertTrue(expected.issubset({path.name for path in output.iterdir()}))
            bobby = (output / "bobby_spritesheet.png").read_bytes()
            koko = (output / "koko_spritesheet.png").read_bytes()
            self.assertTrue(bobby.startswith(b"\\x89PNG\\r\\n\\x1a\\n"))
            self.assertTrue(koko.startswith(b"\\x89PNG\\r\\n\\x1a\\n"))
            self.assertNotEqual(bobby, koko)

            bible = json.loads((output / "visual_bible.json").read_text(encoding="utf-8"))
            sprites = json.loads((output / "sprite_manifest.json").read_text(encoding="utf-8"))
            scene = json.loads((output / "scene_manifest.json").read_text(encoding="utf-8"))
            self.assertIn("square spiky hair", bible["characters"]["bobby"]["silhouette"])
            self.assertIn("rounded side-bun", bible["characters"]["koko"]["silhouette"])
            self.assertEqual(sprites["characters"]["bobby"]["frame_size"], [16, 28])
            self.assertEqual(sprites["characters"]["koko"]["frame_size"], [16, 28])
            self.assertEqual(len(scene["frames"]), 48)
            self.assertTrue(all(Path(directory, item["path"]).is_file() for item in scene["frames"]))


if __name__ == "__main__":
    unittest.main()
