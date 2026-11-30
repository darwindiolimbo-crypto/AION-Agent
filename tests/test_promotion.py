import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import promotion


class PromotionTests(unittest.TestCase):
    def test_pack_covers_three_audience_groups_safely(self):
        pack = promotion.build_promotion_pack("F-5MiIcw9Ho", "Koala and the Banana")
        self.assertIn("Parent / guardian share copy", pack)
        self.assertIn("Educator / librarian / family-resource listing", pack)
        self.assertIn("Creator / publisher collaboration request", pack)
        self.assertIn("15,000 genuine views in 30 days", pack)
        self.assertIn("No external action occurs from this function", pack)
        self.assertIn("Made-for-Kids guardrails", pack)

    def test_partner_link_is_unique_and_campaign_tagged(self):
        link = promotion.build_partner_campaign_link("F-5MiIcw9Ho", "oddbeatz")
        self.assertIn("utm_source=koalatv", link)
        self.assertIn("utm_campaign=15000_views_30d", link)
        self.assertIn("utm_content=oddbeatz", link)
        with self.assertRaises(ValueError):
            promotion.build_partner_campaign_link("F-5MiIcw9Ho", "bad slug")

    def test_rejects_invalid_video_id(self):
        with self.assertRaises(ValueError):
            promotion.build_promotion_pack("bad id", "Koala")

    def test_saves_pack(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(promotion, "OUTPUT_DIR", Path(directory)):
                path, content = promotion.save_promotion_pack(
                    "F-5MiIcw9Ho", "Koala and the Banana"
                )
            self.assertTrue(path.exists())
            self.assertEqual(path.read_text(encoding="utf-8"), content)

    def test_creator_outreach_requires_verified_business_contact_source(self):
        with self.assertRaises(ValueError):
            promotion.build_creator_outreach_email(
                "A creator", "Family Cartoons", "Both serve adult family audiences",
                "Koala's Honey Heist", "https://youtu.be/F-5MiIcw9Ho",
                "hello@example.com", ""
            )

    def test_creator_outreach_is_a_personalized_draft_and_never_sent(self):
        result = promotion.build_creator_outreach_email(
            "Alex", "Family Cartoons", "Your recent parent guide features original animation",
            "Koala's Honey Heist", "https://youtu.be/F-5MiIcw9Ho",
            "business@example.com", "https://example.com/contact"
        )
        self.assertEqual(result["status"], "DRAFT_ONLY_NOT_SENT")
        self.assertEqual(result["to"], "business@example.com")
        self.assertIn("Koala's Honey Heist", result["body"])
        self.assertIn("There is no obligation", result["body"])
        self.assertEqual(result["contact_source_url"], "https://example.com/contact")


if __name__ == "__main__":
    unittest.main()
