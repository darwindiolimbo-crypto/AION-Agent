import unittest

from scripts.koalatv_offline_top10 import select_top10, selection_issues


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

    def test_selects_only_top_ten_and_sorts_without_duplicate_ranks(self):
        result = select_top10(self.entries, "global")
        self.assertEqual([item["rank"] for item in result], [1, 2])
        self.assertEqual([item["title"] for item in result],
                         ["global one", "global two"])
        self.assertNotIn("outside", [item["title"] for item in result])

    def test_both_selects_each_chart_in_defined_order(self):
        result = select_top10(self.entries, "both")
        self.assertEqual(
            [(item["territory"], item["rank"]) for item in result],
            [("global", 1), ("global", 2),
             ("philippines", 1), ("philippines", 10)],
        )

    def test_reports_missing_and_duplicate_ranks(self):
        issues = selection_issues(self.entries, "both")
        self.assertEqual(len(issues), 2)
        self.assertIn("duplicate ranks: 1", " ".join(issues[0]["reasons"]))
        self.assertIn("missing ranks: 2, 3, 4, 5, 6, 7, 8, 9, 10",
                      " ".join(issues[1]["reasons"]))

    def test_does_not_mutate_manifest_entries(self):
        before = list(self.entries)
        select_top10(self.entries, "both")
        self.assertEqual(self.entries, before)


if __name__ == "__main__":
    unittest.main()
