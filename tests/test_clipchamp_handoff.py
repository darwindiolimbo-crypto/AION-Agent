import unittest

from scripts import build_clipchamp_handoff as handoff


class RetiredClipchampHandoffTests(unittest.TestCase):
    def test_clipchamp_handoff_is_disabled(self):
        with self.assertRaisesRegex(RuntimeError, "Clipchamp handoffs are retired"):
            handoff.run()


if __name__ == "__main__":
    unittest.main()
