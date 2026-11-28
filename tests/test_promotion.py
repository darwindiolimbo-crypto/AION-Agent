import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import promotion


class PromotionTests(unittest.TestCase):
    def test_pack_covers_three_audience_groups_safely(self):
        pack = promotion.build_promotion_pack("F-5MiIcw9Ho", "Koala and the Banana")
        self.assertIn("Previous viewers and returning audience", pack)
        self.assertIn("Channel visitors", pack)
        self.assertIn("Viewers of similar channels", pack)
        self.assertIn("does not expose a list of individual viewers", pack)
        self.assertIn("No content was posted or sent", pack)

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


if __name__ == "__main__":
    unittest.main()
