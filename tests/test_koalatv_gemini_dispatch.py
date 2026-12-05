import unittest

from scripts.request_gemini_koalatv_release import (
    extract_agent_dispatches,
    validate_dispatch,
)


class GeminiDispatchParsingTests(unittest.TestCase):
    def test_parses_structured_agent_dispatches(self):
        response = (
            'Diagnosis complete.\n'
            '{"status":"blocked","agent_dispatches":['
            '{"agent_id":"aion_developer_repair","action":"Verify the Lyria API preflight."},'
            '{"agent_id":"music_chart_researcher","action":"Refresh chart metadata."}'
            ']}\n'
            'GEMINI_BRAIN_RESPONSE: awaiting provider verification'
        )
        self.assertEqual(
            extract_agent_dispatches(response),
            [
                {"agent": "aion_developer_repair", "action": "Verify the Lyria API preflight."},
                {"agent": "music_chart_researcher", "action": "Refresh chart metadata."},
            ],
        )

    def test_preserves_legacy_line_dispatch_format(self):
        response = (
            "GEMINI_DISPATCH_TO: aion_developer_repair\n"
            "ACTION: Verify the provider preflight and record the exact result.\n"
        )
        self.assertEqual(
            extract_agent_dispatches(response),
            [{
                "agent": "aion_developer_repair",
                "action": "Verify the provider preflight and record the exact result.",
            }],
        )

    def test_deduplicates_json_and_legacy_representation(self):
        response = (
            '{"agent_dispatches":[{"agent_id":"music_chart_researcher",'
            '"action":"Refresh chart metadata."}]}\n'
            "GEMINI_DISPATCH_TO: music_chart_researcher\n"
            "ACTION: Refresh chart metadata."
        )
        self.assertEqual(len(extract_agent_dispatches(response)), 1)

    def test_rejects_allowlisted_agent_not_assigned_to_task(self):
        self.assertEqual(
            validate_dispatch(
                "music_video_editor",
                "Inspect the weekly renderer report and return exact evidence.",
                assigned_agents={"music_producer", "lyric_video_producer"},
            ),
            "REJECTED_NOT_ASSIGNED_TO_TASK",
        )

    def test_accepts_task_completion_auditor_when_assigned(self):
        self.assertIsNone(
            validate_dispatch(
                "task_completion_auditor",
                "Verify artifact hashes and record the release readiness audit.",
                assigned_agents={"task_completion_auditor"},
            )
        )

    def test_accepts_each_assigned_independent_task_4_reviewer(self):
        reviewers = {
            "seo_specialist": "Review exact title, description, tags and thumbnail metadata.",
            "story_editor": "Review the complete rendered lyric video against the actual vocal audio and LRC/SRT.",
            "audience_growth_agent": "Review the exact release package audience fit and thumbnail; do not run campaigns.",
            "child_safety_reviewer": "Review the complete music video artwork and metadata for safety.",
        }
        for reviewer, action in reviewers.items():
            with self.subTest(reviewer=reviewer):
                self.assertIsNone(
                    validate_dispatch(
                        reviewer,
                        action,
                        assigned_agents=set(reviewers),
                    )
                )

    def test_rejects_ungated_audio_generation(self):
        self.assertEqual(
            validate_dispatch("music_producer", "Generate all audio now."),
            "REJECTED_AUDIO_GENERATION_DISABLED_USE_AUTHORIZED_MP3_INTAKE",
        )

    def test_rejects_fake_vocal_alignment(self):
        self.assertEqual(
            validate_dispatch("lyric_video_producer", "Create timestamps for the track."),
            "REJECTED_MISSING_VOCAL_ALIGNMENT_REQUIREMENT",
        )

    def test_accepts_alignment_only_from_real_vocals(self):
        self.assertIsNone(
            validate_dispatch(
                "lyric_video_producer",
                "Use forced alignment against the actual vocal recording.",
            )
        )


if __name__ == "__main__":
    unittest.main()
