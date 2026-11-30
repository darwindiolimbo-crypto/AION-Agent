import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import cloud_worker
from scripts import send_approved_outreach, record_partner_outcome


class OutreachPipelineTests(unittest.TestCase):
    def test_creator_output_creates_only_pending_approval_drafts(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            catalog = root / "verified_public_videos.json"
            queue_path = root / "outreach_queue.json"
            video_url = "https://www.youtube.com/watch?v=F-5MiIcw9Ho"
            catalog.write_text(json.dumps({
                "videos": [{"url": video_url, "privacy_status": "public", "title": "Koala's Honey Heist"}]
            }), encoding="utf-8")
            candidate_cache = root / "youtube_collab_candidates.json"
            candidate_cache.write_text(json.dumps({
                "candidates": [
                    {
                        "channel_id": f"UC000000000000000000000{index}",
                        "title": f"Family Animation Channel {index}",
                        "url": f"https://www.youtube.com/channel/UC000000000000000000000{index}",
                        "channel_made_for_kids": True,
                        "subscriber_count": 1200 + index,
                        "candidate_status": "uncontacted_not_invited",
                        "source": "YouTube Data API search.list + channels.list",
                    }
                    for index in range(3)
                ]
            }), encoding="utf-8")

            prospects = []
            drafts = []
            for index in range(5):
                prospect_id = f"partner_{index}"
                email = f"business{index}@example.com"
                prospects.append({
                    "id": prospect_id,
                    "name": f"Family Studio {index}",
                    "type": "family_animation_creator",
                    "fit_reason": "Both publish original family animation for adult family audiences",
                    "official_source_url": "https://example.com/contact",
                    "contact_method": "public_business_email",
                    "public_business_email": email,
                    "contact_source_url": "https://example.com/contact",
                    "evidence_excerpt": "Business inquiries are welcome",
                })
                if index < 3:
                    drafts.append({
                        "prospect_id": prospect_id,
                        "to": email,
                        "subject": f"KoalaTV collaboration idea {index}",
                        "body": "Would you consider a voluntary feature for your adult family audience? No obligation.",
                        "contact_source_url": "https://example.com/contact",
                        "video_title": "Koala's Honey Heist",
                        "video_url": video_url,
                    })

            collab_invites = [
                {
                    "channel_id": f"UC000000000000000000000{index}",
                    "video_url": video_url,
                    "fit_reason": "The candidate publishes original family cartoons for the same adult-curated family audience.",
                    "invite_note": "Would you consider collaborating on this original Koala story? No obligation.",
                }
                for index in range(3)
            ]
            payload = (
                "AION_OUTREACH_JSON_BEGIN\n"
                + json.dumps({
                    "prospects": prospects,
                    "email_drafts": drafts,
                    "collaboration_invites": collab_invites,
                })
                + "\nAION_OUTREACH_JSON_END"
            )
            with patch.object(cloud_worker, "VERIFIED_PROMO_VIDEOS", catalog), \
                 patch.object(cloud_worker, "COLLAB_CANDIDATES", candidate_cache), \
                 patch.object(cloud_worker, "OUTREACH_QUEUE", queue_path), \
                 patch.object(cloud_worker, "verify_partner_contact_source", return_value=(True, "official source verified")):
                status = cloud_worker.save_creator_outreach_queue(payload)

            queue = json.loads(queue_path.read_text(encoding="utf-8"))
            self.assertEqual(status["status"], "ready")
            self.assertEqual(status["prospects_with_verified_contact_route"], 5)
            self.assertEqual(status["drafts_queued"], 3)
            self.assertEqual(len(queue["drafts"]), 3)
            self.assertTrue(all(item["status"] == "pending_approval" for item in queue["drafts"]))
            self.assertTrue(all(item["approval_hash"] for item in queue["drafts"]))
            self.assertFalse(any(item.get("sent_at") for item in queue["drafts"]))
            self.assertEqual(status["collaboration_invites_queued"], 3)
            self.assertEqual(len(queue["collaboration_invites"]), 3)
            self.assertTrue(all(item["status"] == "pending_studio_approval" for item in queue["collaboration_invites"]))
            self.assertTrue(all(item["invited_at"] is None for item in queue["collaboration_invites"]))
            self.assertEqual(status["new_unique_prospects_added"], 5)

            with patch.object(cloud_worker, "VERIFIED_PROMO_VIDEOS", catalog), \
                 patch.object(cloud_worker, "COLLAB_CANDIDATES", candidate_cache), \
                 patch.object(cloud_worker, "OUTREACH_QUEUE", queue_path), \
                 patch.object(cloud_worker, "verify_partner_contact_source", return_value=(True, "official source verified")):
                repeat_status = cloud_worker.save_creator_outreach_queue(payload)
            repeated_queue = json.loads(queue_path.read_text(encoding="utf-8"))
            self.assertEqual(repeat_status["new_unique_prospects_added"], 0)
            self.assertEqual(repeat_status["drafts_queued"], 0)
            self.assertEqual(repeat_status["collaboration_invites_queued"], 0)
            self.assertEqual(len(repeated_queue["prospects"]), 5)
            self.assertEqual(len(repeated_queue["drafts"]), 3)
            self.assertEqual(len(repeated_queue["collaboration_invites"]), 3)

    def test_draft_for_nonpublic_or_unknown_video_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            catalog = root / "verified_public_videos.json"
            queue_path = root / "outreach_queue.json"
            catalog.write_text(json.dumps({"videos": []}), encoding="utf-8")
            payload = {
                "prospects": [{
                    "id": "p1",
                    "name": "Family Studio",
                    "type": "creator",
                    "fit_reason": "Audience fit",
                    "official_source_url": "https://example.com/contact",
                    "contact_method": "public_business_email",
                    "public_business_email": "business@example.com",
                    "contact_source_url": "https://example.com/contact",
                    "evidence_excerpt": "Business contact",
                }],
                "email_drafts": [{
                    "prospect_id": "p1",
                    "to": "business@example.com",
                    "subject": "KoalaTV",
                    "body": "Would you consider a voluntary feature?",
                    "contact_source_url": "https://example.com/contact",
                    "video_title": "Koala",
                    "video_url": "https://www.youtube.com/watch?v=F-5MiIcw9Ho",
                }],
            }
            with patch.object(cloud_worker, "VERIFIED_PROMO_VIDEOS", catalog), \
                 patch.object(cloud_worker, "OUTREACH_QUEUE", queue_path), \
                 patch.object(cloud_worker, "verify_partner_contact_source", return_value=(True, "verified")):
                status = cloud_worker.save_creator_outreach_queue(
                    "AION_OUTREACH_JSON_BEGIN\n" + json.dumps(payload) + "\nAION_OUTREACH_JSON_END"
                )
            queue = json.loads(queue_path.read_text(encoding="utf-8"))
            self.assertEqual(status["drafts_queued"], 0)
            self.assertEqual(queue["drafts"], [])

    def test_sender_requires_unchanged_exact_approval(self):
        item = {
            "to": "business@example.com",
            "subject": "KoalaTV collaboration",
            "body": "Would you consider a voluntary share?",
            "contact_source_url": "https://example.com/contact",
            "video_url": "https://www.youtube.com/watch?v=F-5MiIcw9Ho",
            "official_source_url": "https://example.com",
            "status": "approved",
            "approved_by": "channel-owner",
            "approved_at": "2026-11-30T00:00:00+00:00",
        }
        item["approval_hash"] = send_approved_outreach.approval_digest(item)
        public_urls = {"https://www.youtube.com/watch?v=F-5MiIcw9Ho"}
        self.assertIsNone(send_approved_outreach.validate_approved_item(item, public_urls))
        item["body"] += " Changed after approval."
        self.assertIn("approval hash mismatch", send_approved_outreach.validate_approved_item(item, public_urls))

    def test_sender_stops_without_explicit_send_confirmation(self):
        with patch.dict("os.environ", {"AION_SEND_APPROVED_OUTREACH": "false"}):
            with self.assertRaises(SystemExit):
                send_approved_outreach.main()

    def test_owner_reports_collaboration_accepted_and_live_placement(self):
        with tempfile.TemporaryDirectory() as directory:
            queue_path = Path(directory) / "outreach_queue.json"
            queue_path.write_text(json.dumps({
                "prospects": [],
                "drafts": [],
                "collaboration_invites": [{
                    "invite_id": "invite123",
                    "channel_id": "UC1234567890123456789012",
                    "channel_name": "Family Animation",
                    "status": "invited",
                    "invited_at": "2026-11-30T00:00:00+00:00",
                }],
                "events": [],
            }), encoding="utf-8")
            with patch.object(record_partner_outcome, "QUEUE", queue_path), \
                 patch.dict("os.environ", {
                     "AION_OUTCOME_RECORD_TYPE": "collaboration",
                     "AION_OUTCOME_RECORD_ID": "invite123",
                     "AION_PARTNER_EVENT": "collaboration_accepted",
                     "AION_EVENT_BY": "channel-owner",
                     "AION_EVIDENCE_NOTE": "Partner accepted in Studio; owner checked the invitation.",
                     "AION_EVIDENCE_URL": "",
                 }):
                record_partner_outcome.main()
            with patch.object(record_partner_outcome, "QUEUE", queue_path), \
                 patch.dict("os.environ", {
                     "AION_OUTCOME_RECORD_TYPE": "collaboration",
                     "AION_OUTCOME_RECORD_ID": "invite123",
                     "AION_PARTNER_EVENT": "placement_live",
                     "AION_EVENT_BY": "channel-owner",
                     "AION_EVIDENCE_NOTE": "Partner feature is live.",
                     "AION_EVIDENCE_URL": "https://example.com/koalatv-feature",
                 }):
                record_partner_outcome.main()
            queue = json.loads(queue_path.read_text(encoding="utf-8"))
            invite = queue["collaboration_invites"][0]
            self.assertEqual(invite["status"], "accepted")
            self.assertEqual(invite["placement_status"], "live")
            self.assertEqual(invite["placement_url"], "https://example.com/koalatv-feature")
            self.assertEqual(queue["outcome_scorecard"]["collaborations_accepted"], 1)
            self.assertEqual(queue["outcome_scorecard"]["live_placements"], 1)
            self.assertEqual(len(queue["events"]), 2)

    def test_owner_cannot_record_collaboration_accepted_before_invited(self):
        with tempfile.TemporaryDirectory() as directory:
            queue_path = Path(directory) / "outreach_queue.json"
            queue_path.write_text(json.dumps({
                "prospects": [],
                "drafts": [],
                "collaboration_invites": [{"invite_id": "invite123", "status": "pending_studio_approval"}],
                "events": [],
            }), encoding="utf-8")
            with patch.object(record_partner_outcome, "QUEUE", queue_path), \
                 patch.dict("os.environ", {
                     "AION_OUTCOME_RECORD_TYPE": "collaboration",
                     "AION_OUTCOME_RECORD_ID": "invite123",
                     "AION_PARTNER_EVENT": "collaboration_accepted",
                     "AION_EVENT_BY": "channel-owner",
                     "AION_EVIDENCE_NOTE": "Claimed acceptance.",
                 }):
                with self.assertRaises(SystemExit):
                    record_partner_outcome.main()



if __name__ == "__main__":
    unittest.main()
