import unittest

from modules.departments import manager


class WeeklyMusicDepartmentTests(unittest.TestCase):
    def test_weekly_music_roles_are_registered(self):
        bots = manager.all_bots()
        for role in (
            "music_chart_researcher", "music_rights_clearance", "music_producer",
            "lyric_video_producer", "music_video_editor", "youtube_publisher",
            "youtube_account_manager",
        ):
            self.assertIn(role, bots)
        for role in (
            "music_chart_researcher", "music_rights_clearance", "music_producer",
            "lyric_video_producer", "music_video_editor",
        ):
            self.assertEqual(bots[role]["department"], "weekly_music")

    def test_gemini_assignment_uses_canonical_jpg_handoff_memory(self):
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
            visual.write_text("AION automatically imports each title-specific Gemini Apps JPG.", encoding="utf-8")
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
            self.assertIn("AION automatically imports each title-specific Gemini Apps JPG", prompt)
            self.assertIn("MANDATORY GEMINI JPG HANDOFF", prompt)
            self.assertIn("scripts/aion_gemini_jpg_handoff.py", prompt)
            self.assertNotIn("scripts/register_gemini_song_jpg.py", prompt)

    def test_music_roles_preserve_rights_and_phone_rendering_constraints(self):
        rights = manager.BOT_INSTRUCTIONS["music_rights_clearance"].lower()
        producer = manager.BOT_INSTRUCTIONS["lyric_video_producer"]
        editor = manager.BOT_INSTRUCTIONS["music_video_editor"]
        publisher = manager.BOT_INSTRUCTIONS["youtube_publisher"]
        self.assertIn("do not create a pre-upload permission blocker", rights)
        self.assertIn("youtube evaluates the actual submitted video", rights)
        self.assertIn("actual youtube processing", rights)
        self.assertIn("lyric-text rights", rights)
        self.assertIn("aion_gemini_jpg_handoff.py", producer)
        self.assertIn("audio-aligned", producer)
        self.assertIn("ffmpeg", editor.lower())
        self.assertIn("termux", editor.lower())
        self.assertIn("complete authorized chart mp3", editor.lower())
        self.assertIn("hash", publisher.lower())
        self.assertIn("owner authorization", publisher.lower())
        self.assertNotIn("ace-step", producer.lower())
        self.assertNotIn("comfyui", producer.lower())

    def test_youtube_ownership_remains_registered(self):
        bots = manager.all_bots()
        self.assertIn("youtube_publisher", bots)
        self.assertIn("youtube_account_manager", bots)
        self.assertEqual(bots["youtube_publisher"]["department"], "youtube")
        self.assertEqual(bots["youtube_account_manager"]["department"], "youtube")


if __name__ == "__main__":
    unittest.main()
