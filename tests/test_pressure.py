"""A successful turn 14 may not depend on Liquid's later ban."""

import unittest
from tools.verify_pressure import Boundary, poppy_cases, G, M, P, K, T


class ExposureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = Boundary("pin")
        cls.flex = Boundary("pin-top")

    def test_rare_gain_does_not_make_pantheon_necessary(self):
        t = self.base
        self.assertEqual(len(t.used), 30)
        self.assertEqual(len(t.extra), 110)
        results = t.compare()
        self.assertEqual(results.total(), 2685480)
        self.assertEqual(results[(1, 136)], 792)
        self.assertEqual(sum(n for (a, b), n in results.items() if b > a), 110952)
        self.assertEqual(t.options(("Annie", G, T)), [K])
        self.assertEqual(t.options(("Annie", G, "Kennen"), False), [K])

    def test_target_at_16_has_two_exceptions_even_with_hindsight(self):
        t = self.base
        early = t.forced("Pantheon", False, True)
        late = t.forced("Pantheon", True, True)
        self.assertEqual(set(early), {P, M, G, K})
        self.assertEqual(len(late), 137)
        self.assertEqual(set(t.free) - set(late), {"Pantheon", "Annie", T})
        for b in t.free:
            if b not in ("Annie", T, "Pantheon"):
                self.assertFalse(t.witness(("Annie", b, T), "Pantheon"))
        for first in t.free:
            if first == "Pantheon":
                continue
            second = K if first == G else G
            for third in t.free:
                if third in (first, second, "Pantheon"):
                    continue
                self.assertEqual(
                    t.witness((first, second, third), "Pantheon"),
                    {first, third} != {"Annie", T},
                )

    def test_adaptive_rule_and_matched_static_baselines(self):
        for t in (self.base, self.flex):
            self.assertEqual([len(rows) for rows in poppy_cases(t)], [2, 4, 0])
            self.assertEqual(t.options(("Annie", P, "Kennen")), [G])
            self.assertEqual(t.options(("Annie", P, T)), [M])
            self.assertEqual(
                set(t.free) - set(t.forced(P, False)), {"Annie", "Kennen", "Sylas"}
            )

    def test_one_objection_at_a_time_can_still_block_a_shared_response(self):
        self.assertEqual(set(self.flex.forced()["Annie"]), {P})
        self.assertEqual(set(Boundary("pin-ksante").forced()["Annie"]), {G, K})
        self.assertNotIn("Annie", Boundary("pin-both").forced())
