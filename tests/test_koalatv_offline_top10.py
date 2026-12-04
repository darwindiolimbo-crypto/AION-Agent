import unittest

from scripts.koalatv_offline_top10 import (
    selection_issues,
    selection_plan,
    select_top10,
)


class OfflineTop10SelectionTests(unittest.TestCase):
    def setUp(self):
        self.entries = []
        for rank in range(1, 11):
            artist, title = (
                ("Ashe", "Stop The Wedding!")
                if rank == 5
                else (f"Global Artist {rank}", f"Global Song {rank}")
            )
            self.entries.append({
                "territory": "global",
                "rank": rank,
                "artist": artist,
                "title": title,
            })
        for rank in range(1, 11):
            if rank == 4:
                # Same song also appears on the Global chart at rank 5.
                artist, title = "Ashe", "Stop The Wedding!"
            else:
                artist, title = f"Philippines Artist {rank}", f"Philippines Song {rank}"
            self.entries.append({
                "territory": "philippines",
                "rank": rank,
                "artist": artist,
                "title": title,
            })
        self.entries.append({
            "territory": "philippines",
            "rank": 11,
            "artist": "ADÉLA",
            "title": "Ain't In LA",
        })

    def test_both_selects_ten_distinct_songs_per_territory(self):
        selected, replacements, issues = selection_plan(self.entries, "both")
        self.assertEqual(len(selected), 20)
        self.assertEqual(sum(item["territory"] == "global" for item in selected), 10)
        self.assertEqual(sum(item["territory"] == "philippines" for item in selected), 10)
        identities = {
            (item["artist"].casefold(), item["title"].casefold())
            for item in selected
        }
        self.assertEqual(len(identities), 20)
        self.assertEqual(issues, [])
        self.assertEqual(len(replacements), 1)
        self.assertEqual(replacements[0]["skipped_rank"], 4)
        self.assertEqual(replacements[0]["replacement_rank"], 11)
        self.assertEqual(replacements[0]["duplicate_of"]["rank"], 5)

    def test_select_top10_wrapper_returns_rank_11_as_unique_replacement(self):
        selected = select_top10(self.entries, "both")
        ph = [item for item in selected if item["territory"] == "philippines"]
        self.assertNotIn(4, [item["rank"] for item in ph])
        self.assertIn(11, [item["rank"] for item in ph])
        self.assertEqual(len(ph), 10)

    def test_reports_duplicate_rank_within_a_chart(self):
        entries = list(self.entries)
        entries.append({
            "territory": "global",
            "rank": 1,
            "artist": "Duplicate Artist",
            "title": "Duplicate Rank Entry",
        })
        issues = selection_issues(entries, "both")
        self.assertTrue(any(
            "duplicate chart rank" in " ".join(item["reasons"])
            for item in issues
        ))

    def test_reports_when_fewer_than_ten_unique_songs_exist(self):
        entries = [
            {
                "territory": "global",
                "rank": 1,
                "artist": "One Artist",
                "title": "One Song",
            }
        ]
        issues = selection_issues(entries, "global")
        self.assertTrue(any(
            "only 1 distinct songs available" in " ".join(item["reasons"])
            for item in issues
        ))

    def test_does_not_mutate_manifest_entries(self):
        before = [dict(item) for item in self.entries]
        select_top10(self.entries, "both")
        self.assertEqual(self.entries, before)


if __name__ == "__main__":
    unittest.main()
