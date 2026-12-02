import unittest

from scripts.koalatv_offline_top10 import select_top10


class OfflineTop10SelectionTests(unittest.TestCase):
    def setUp(self):
        self.entries = [
            {"territory": "global", "rank": 12, "title": "outside"},
            {"territory": "global", "rank": 2, "title": "global two"},
            {"territory": "global", "rank": 1, "title": "global one"},
            {"territory": "philippines", "rank": 1, "title": "ph one"},
            {"territory": "philippines", "rank": 10, "title": "ph ten"},
            {"territory": "global", "rank": 1, "title": "duplicate rank"},
            {"territory": "global", "rank": "3", "title": "invalid rank"},
        ]

    def test_selects_only_top_ten_and_sorts_by_rank(self):
        result = select_top10(self.entries, "global")
        self.assertEqual([item["rank"] for item in result], [1, 1, 2])
        self.assertNotIn("outside", [item["title"] for item in result])

    def test_both_selects_ten_per_territory_in_defined_order(self):
        result = select_top10(self.entries, "both")
        self.assertEqual(
            [(item["territory"], item["rank"]) for item in result],
            [("global", 1), ("global", 1), ("global", 2),
             ("philippines", 1), ("philippines", 10)],
        )

    def test_does_not_mutate_manifest_entries(self):
        before = list(self.entries)
        select_top10(self.entries, "both")
        self.assertEqual(self.entries, before)


if __name__ == "__main__":
    unittest.main()
