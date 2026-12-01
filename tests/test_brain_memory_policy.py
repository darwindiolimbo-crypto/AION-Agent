import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from modules.brain import memory

class BrainMemoryTrustTests(unittest.TestCase):
    def test_unverified_episode_is_not_recalled(self):
        with tempfile.TemporaryDirectory() as tmp:
            episodes = Path(tmp) / "episodes.jsonl"
            facts = Path(tmp) / "facts.jsonl"
            with patch.object(memory, "EPISODES_FILE", episodes), patch.object(memory, "FACTS_FILE", facts):
                memory.record_event(7, "specialist", "gemini", "gemini-test", "completed",
                                    "unverified output about quantum koalas")
                self.assertEqual(memory.recall("quantum koalas"), [])

    def test_verified_episode_can_be_recalled(self):
        with tempfile.TemporaryDirectory() as tmp:
            episodes = Path(tmp) / "episodes.jsonl"
            facts = Path(tmp) / "facts.jsonl"
            with patch.object(memory, "EPISODES_FILE", episodes), patch.object(memory, "FACTS_FILE", facts):
                memory.record_event(8, "reviewer", "gemini", "gemini-test", "verified",
                                    "verified task result about green turtles", verified=True)
                found = memory.recall("green turtles")
                self.assertEqual(len(found), 1)
                self.assertTrue(found[0]["verified"])

if __name__ == "__main__":
    unittest.main()
