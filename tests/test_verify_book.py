"""Independent regression for the turn-12 preparation result."""

import unittest

from tools.verify_book import Verification


class PreparationBookVerificationTests(unittest.TestCase):
    def test_four_plans_cover_both_opponent_pools(self):
        default = Verification(2, False)
        wider = Verification(1, False)
        default_books, sizes, _ = default.minimum()
        wider_books, wider_sizes, _ = wider.minimum()
        self.assertEqual(sizes, wider_sizes)
        self.assertEqual([row["tested"] for row in sizes], [14, 91, 364, 1001])
        self.assertEqual([row["winning"] for row in sizes], [0, 0, 0, 32])
        self.assertEqual(default_books, wider_books)
        self.assertEqual([p["pair"] for p in default.plans], [p["pair"] for p in wider.plans])
        self.assertTrue(all((book & default.modes["side"]).bit_count() == 1 for book in default_books))
        self.assertEqual(default.check(default.modes["river"]), (False, "Annie"))
        self.assertEqual(default.check(default.modes["side"]), (False, "Ambessa"))
        self.assertEqual(default.check(sum(default.modes.values()), before_fourth=True),
                         (False, "Ambessa"))

    def test_top_veto_kills_even_the_full_book(self):
        for threshold in (1, 2):
            with self.subTest(threshold=threshold):
                self.assertEqual(Verification(threshold, True).minimum(), ([], [], "Gnar"))
