import unittest
from unittest.mock import patch

from modules.departments import youtube_ops


class GrowthAnalyticsTests(unittest.TestCase):
    def test_bundle_requests_distinct_views_traffic_and_subscriber_split(self):
        responses = [
            {"columnHeaders": [], "rows": []},
            {"columnHeaders": [], "rows": [[1, 10], [2, 12]]},
            {"columnHeaders": [], "rows": []},
            {"columnHeaders": [], "rows": []},
            {"columnHeaders": [], "rows": []},
            {"columnHeaders": [], "rows": []},
        ]
        with patch.object(youtube_ops, "analytics_report", side_effect=responses) as query:
            bundle = youtube_ops.growth_analytics_bundle(
                "youtube_analyst", "2026-11-01", "2026-11-07"
            )

        self.assertEqual(query.call_count, 6)
        self.assertEqual(query.call_args_list[1].kwargs["dimensions"], "day")
        self.assertEqual(query.call_args_list[1].kwargs["metrics"], "views")
        self.assertEqual(bundle["daily_unique_viewers"]["status"], "unavailable_via_youtube_analytics_api")
        self.assertEqual(query.call_args_list[2].kwargs["dimensions"], "subscribedStatus")
        self.assertEqual(query.call_args_list[3].kwargs["dimensions"], "insightTrafficSourceType")
        self.assertEqual(query.call_args_list[4].kwargs["dimensions"], "insightTrafficSourceDetail")
        self.assertEqual(query.call_args_list[4].kwargs["filters"], "insightTrafficSourceType==EXT_URL")
        self.assertEqual(query.call_args_list[5].kwargs["dimensions"], "creatorContentType")
        self.assertIn("Do not sum daily unique viewers", bundle["metric_notes"]["unique_viewers"])
        self.assertIn("channel_reach_basic_a1", bundle["metric_notes"]["impressions_ctr"])

    def test_search_public_channels_returns_made_for_kids_and_public_channel_data(self):
        search_response = {
            "items": [{
                "id": {"channelId": "UC1234567890123456789012"},
                "snippet": {"title": "Family Animation"}
            }]
        }
        channel_response = {
            "items": [{
                "id": "UC1234567890123456789012",
                "snippet": {
                    "title": "Family Animation",
                    "description": "Original family cartoons",
                    "customUrl": "@familyanimation",
                },
                "statistics": {"subscriberCount": "1200", "videoCount": "42"},
                "status": {"madeForKids": True},
            }]
        }
        with patch.object(youtube_ops, "_department_permissions", return_value={"read": ["channel_read"]}), \
             patch.object(youtube_ops, "_request", side_effect=[search_response, channel_response]) as request:
            result = youtube_ops.search_public_channels(
                "family animation", department="youtube_analyst", limit=10
            )
        self.assertEqual(request.call_count, 2)
        self.assertEqual(result["candidates"][0]["channel_made_for_kids"], True)
        self.assertEqual(result["candidates"][0]["subscriber_count"], "1200")
        self.assertEqual(result["candidates"][0]["url"], "https://www.youtube.com/@familyanimation")

    def test_search_public_channels_requires_channel_read_permission(self):
        with patch.object(youtube_ops, "_department_permissions", return_value={"read": []}):
            with self.assertRaises(youtube_ops.YouTubePermissionError):
                youtube_ops.search_public_channels("family animation")

    def test_consistency_check_flags_impossible_watch_time_math(self):
        report = {
            "columnHeaders": [
                {"name": "views"},
                {"name": "estimatedMinutesWatched"},
                {"name": "averageViewDuration"},
            ],
            "rows": [[15, 15, 442]],
        }
        result = youtube_ops.analytics_consistency_check(report)
        self.assertEqual(result["status"], "inconsistent")
        self.assertGreater(result["relative_variance"], 0.25)

    def test_retention_report_requires_video_and_dates(self):
        with self.assertRaises(ValueError):
            youtube_ops.video_retention_report("")

        with self.assertRaises(ValueError):
            youtube_ops.video_retention_report("F-5MiIcw9Ho", start_date=None, end_date=None)

    def test_reach_report_does_not_create_job_when_not_configured(self):
        class Response:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self):
                return b'{"jobs": []}'

        with patch.object(youtube_ops, "_department_permissions", return_value={"read": ["analytics_read"]}), \
             patch.object(youtube_ops, "_token", return_value="token"), \
             patch.object(youtube_ops.urllib.request, "urlopen", return_value=Response()) as open_url:
            result = youtube_ops.channel_reach_report(
                "youtube_analyst", "2026-11-01", "2026-11-07"
            )

        self.assertEqual(result["status"], "job_not_configured")
        self.assertEqual(result["report_type_id"], "channel_reach_basic_a1")
        self.assertEqual(open_url.call_count, 1)


if __name__ == "__main__":
    unittest.main()
