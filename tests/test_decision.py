import unittest

from metis.decision import compare


class DecisionTests(unittest.TestCase):
    def test_opposing_responses(self):
        self.assertEqual(compare({"A": (1, 5), "B": (5, 1)}), (1, 5))

    def test_hedge_erases_advantage(self):
        self.assertEqual(compare({"A": (1, 5), "B": (5, 1), "C": (1, 1)}), (1, 1))

    def test_denied_plan(self):
        self.assertEqual(compare({"A": (None, 3), "B": (4, None)}), (0, 3))

    def test_both_denied(self):
        self.assertEqual(compare({"A": (None, None), "B": (4, 5)}), (0, 0))

    def test_empty_input(self):
        with self.assertRaises(ValueError):
            compare({})
