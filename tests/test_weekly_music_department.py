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

    def test_existing_youtube_ownership_remains(self):
        bots = manager.all_bots()
        self.assertIn("youtube_publisher", bots)
        self.assertIn("youtube_account_manager", bots)
        self.assertEqual(bots["youtube_publisher"]["department"], "youtube")
        self.assertEqual(bots["youtube_account_manager"]["department"], "youtube")

    def test_music_roles_have_copyright_and_handoff_rules(self):
        self.assertIn("master", manager.BOT_INSTRUCTIONS["music_rights_clearance"].lower())
        self.assertIn("composition", manager.BOT_INSTRUCTIONS["music_rights_clearance"].lower())
        self.assertIn("youtube_publisher", manager.BOT_INSTRUCTIONS["lyric_video_producer"])
        self.assertIn("youtube_account_manager", manager.BOT_INSTRUCTIONS["lyric_video_producer"])
        self.assertIn("Clipchamp", open("projects/music_lyric_videos/WORKFLOW.md", encoding="utf-8").read())
        self.assertIn("20 distinct lyric videos", open("projects/music_lyric_videos/WORKFLOW.md", encoding="utf-8").read())
        self.assertIn("deduplicate", open("projects/music_lyric_videos/WORKFLOW.md", encoding="utf-8").read().lower())
        self.assertIn("synchronization", open("scripts/queue_weekly_music.py", encoding="utf-8").read().lower())
        self.assertIn("Clipchamp", manager.BOT_INSTRUCTIONS["lyric_video_producer"])
        self.assertIn("youtube_account_manager", manager.BOT_INSTRUCTIONS["lyric_video_producer"])
        self.assertIn("Clipchamp", manager.BOT_INSTRUCTIONS["youtube_publisher"])


if __name__ == "__main__":
    unittest.main()
