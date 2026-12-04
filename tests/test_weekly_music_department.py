import unittest

from modules.departments import manager


class WeeklyMusicDepartmentTests(unittest.TestCase):
    def test_three_music_agents_are_registered(self):
        bots = manager.all_bots()
        self.assertIn("music_chart_researcher", bots)
        self.assertIn("music_rights_clearance", bots)
        self.assertIn("lyric_video_producer", bots)
        self.assertEqual(bots["music_chart_researcher"]["department"], "weekly_music")
        self.assertEqual(bots["music_rights_clearance"]["department"], "weekly_music")
        self.assertEqual(bots["lyric_video_producer"]["department"], "weekly_music")

    def test_gemini_music_assignment_receives_canonical_gif_memory(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            memory = root / "memory"
            memory.mkdir()
            autonomy = memory / "AION_AUTONOMOUS_OPERATING_STANDARD.md"
            koala = memory / "KOALATV_AUTONOMOUS_OPERATING_POLICY.md"
            visual = memory / "KOALATV_MUSIC_VIDEO_BACKGROUND_STANDARD.md"
            autonomy.write_text("AION standard", encoding="utf-8")
            koala.write_text("KoalaTV standard", encoding="utf-8")
            visual.write_text("One unique animated GIF per song", encoding="utf-8")
            task = {
                "id": 4, "department": "weekly_music",
                "title": "KoalaTV chart lyric video production",
                "description": "Create the weekly chart videos.",
            }
            assignment = {
                "bot_id": "gemini_monitor", "bot_name": "Gemini Monitor",
                "department_name": "Weekly Music Lyric Videos",
            }
            with patch.object(manager, "ROOT", root), \
                 patch.object(manager, "AUTONOMY_POLICY_FILE", autonomy), \
                 patch.object(manager, "KOALATV_POLICY_FILE", koala), \
                 patch.object(manager, "load_json", side_effect=[[task], {"4": assignment}]):
                prompt = manager.build_work_prompt("4")
            self.assertIn("KOALATV_MUSIC_VIDEO_BACKGROUND_STANDARD.md", prompt)
            self.assertIn("One unique animated GIF per song", prompt)
            self.assertIn("MANDATORY FREE PER-VIDEO BACKGROUND TASK", prompt)
            self.assertIn("actual animated GIF", prompt)

    def test_existing_youtube_ownership_remains(self):
        bots = manager.all_bots()
        self.assertIn("youtube_publisher", bots)
        self.assertIn("youtube_account_manager", bots)
        self.assertEqual(bots["youtube_publisher"]["department"], "youtube")
        self.assertEqual(bots["youtube_account_manager"]["department"], "youtube")

    def test_music_roles_have_copyright_and_autonomous_cloud_rules(self):
        rights = manager.BOT_INSTRUCTIONS["music_rights_clearance"].lower()
        producer = manager.BOT_INSTRUCTIONS["lyric_video_producer"]
        publisher = manager.BOT_INSTRUCTIONS["youtube_publisher"]
        workflow = open("projects/music_lyric_videos/WORKFLOW.md", encoding="utf-8").read()
        queue = open("scripts/queue_weekly_music.py", encoding="utf-8").read()
        self.assertIn("original composition", rights)
        self.assertIn("provider/model/job provenance", rights)
        self.assertIn("chart recordings", rights)
        self.assertIn("third-party visual/audio", rights)
        self.assertIn("youtube_publisher", producer)
        self.assertIn("youtube_account_manager", producer)
        self.assertIn("GitHub-hosted Actions", producer)
        self.assertIn("timed LRC/SRT", producer)
        self.assertIn("animated GIF", producer)
        self.assertIn("Gemini", producer)
        self.assertIn("one unique", producer)
        self.assertNotIn("Microsoft Clipchamp", producer)
        self.assertNotIn("Clipchamp free online editor", producer)
        self.assertIn("20 distinct original vocal lyric videos", workflow)
        self.assertIn("deduplicate", workflow.lower())
        self.assertIn("prompt_provider=gemini", workflow)
        self.assertIn("synchronization to the vocal performance", queue.lower())
        self.assertIn("real provider that returns the actual vocal/audio file", queue)
        self.assertIn("BLOCKED_NO_GENUINE_VOCAL_PROVIDER", queue)
        self.assertIn("original composition", queue)
        self.assertIn("genuine full-length original vocal performance", queue)
        self.assertIn("ComfyUI-generated song-specific", queue)
        self.assertIn("instrumental placeholders", queue)
        self.assertIn("genuine YouTube API receipts", queue)
        self.assertNotIn("FREE_COMFYUI_BACKGROUND_GENERATION_NOT_CONFIGURED", queue)
        self.assertIn("cloud-rendered MP4", publisher)
        self.assertNotIn("Clipchamp", publisher)


if __name__ == "__main__":
    unittest.main()
