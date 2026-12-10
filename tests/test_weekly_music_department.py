import unittest

from modules.departments import manager


class RobloxDepartmentRegistrationTests(unittest.TestCase):
    def test_retired_music_agents_are_not_registered(self):
        retired = {
            "music_chart_researcher", "music_rights_clearance", "lyric_video_producer",
            "music_producer", "music_video_editor", "lyrics_source_agent",
            "lyrics_audio_sync_agent", "lyrics_scrutiny_agent",
        }
        bots = manager.all_bots()
        for role in retired:
            self.assertNotIn(role, bots)
            self.assertNotIn(role, manager.BOT_INSTRUCTIONS)

    def test_roblox_episode_team_and_support_roles_are_registered(self):
        bots = manager.all_bots()
        required = {
            "brain_memory", "animation_director", "scriptwriter", "character_designer",
            "storyboard_artist", "prompt_maker", "scene_producer", "voice_music_producer",
            "producer", "video_editor", "children_animation", "educational_researcher",
            "story_editor", "child_safety_reviewer", "seo_specialist", "thumbnail_designer",
            "youtube_account_manager", "youtube_publisher", "youtube_copyright_guardian",
            "gemini_monitor", "aion_developer_repair", "task_supervisor",
            "task_completion_auditor",
        }
        self.assertTrue(required.issubset(bots))
        self.assertIn("roblox_story_game", manager.DEPARTMENTS)
        self.assertNotIn("weekly_music", manager.DEPARTMENTS)

    def test_youtube_roles_use_roblox_release_instructions(self):
        publisher = manager.BOT_INSTRUCTIONS["youtube_publisher"].lower()
        account_manager = manager.BOT_INSTRUCTIONS["youtube_account_manager"].lower()
        self.assertIn("roblox story-game episode", publisher)
        self.assertIn("genuine youtube api upload receipts", publisher)
        self.assertIn("youtube performs its own copyright checks", publisher)
        self.assertNotIn("pre-upload rights-clearance gate", publisher)
        self.assertIn("visibility", account_manager)
        self.assertIn("youtube api read-back", account_manager)


if __name__ == "__main__":
    unittest.main()
