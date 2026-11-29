import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from cloud_worker import extract_story_bank
import koalatv_cloud_pipeline as pipeline


def story_bank(week_key="2026-W49"):
    episodes = []
    for i in range(14):
        episodes.append({
            "title": f"Koala Story {i+1}",
            "prop": "banana",
            "lesson": f"Lesson {i+1}",
            "scenes": [
                {"setting": f"Place {n}", "action": "Mischievous Koala makes a harmless funny plan.", "narration": "What a silly surprise!", "sound_cue": "soft boing"}
                for n in range(4)
            ],
        })
    return {"week_key": week_key, "episodes": episodes}


class WeeklyStoryBankTests(unittest.TestCase):
    def test_accepts_fourteen_complete_unique_stories(self):
        bank = extract_story_bank(json.dumps(story_bank()), "2026-W49")
        self.assertEqual(len(bank["episodes"]), 14)

    def test_rejects_duplicate_titles(self):
        data = story_bank()
        data["episodes"][1]["title"] = data["episodes"][0]["title"]
        with self.assertRaisesRegex(ValueError, "duplicate titles"):
            extract_story_bank(json.dumps(data), "2026-W49")

    def test_rejects_missing_scene_sound_cue(self):
        data = story_bank()
        del data["episodes"][0]["scenes"][0]["sound_cue"]
        with self.assertRaisesRegex(ValueError, "sound_cue"):
            extract_story_bank(json.dumps(data), "2026-W49")

    def test_renderer_consumes_current_week_story_bank(self):
        monday = date(2026, 11, 30)
        data = story_bank()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "story_bank.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            with patch.object(pipeline, "STORY_BANK", path):
                episode = pipeline.build_episode(monday, 1)
        self.assertEqual(episode.title, "Koala Story 1")
        self.assertEqual(episode.lesson, "Lesson 1")
        self.assertEqual(episode.scenes[0]["sound_cue"], "soft boing")


if __name__ == "__main__":
    unittest.main()
