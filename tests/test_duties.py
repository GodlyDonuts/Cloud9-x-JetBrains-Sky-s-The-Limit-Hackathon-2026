import itertools
import unittest
from fractions import Fraction
from unittest.mock import patch

from metis.duties import contest, counts, exchange, inspect, variant
from metis.pressure import explore, problem
from metis.zerosum import equilibrium, solve


class MatrixTests(unittest.TestCase):
    def test_exact_bounds_include_degenerate_and_nonsquare_games(self):
        self.assertIsNone(solve([[1, 1], [2, 2]], [0, 0]))
        for bad in [[], [[]], [[2], [1, 1]], [[1] * 7], [[1.5]]]:
            with self.assertRaises(ValueError):
                equilibrium(bad)
        for table in (
            [[2, 3], [3, 2]],
            [[1, 3, 4], [4, 1, 2]],
            [[0, 1, 2], [2, 0, 1], [1, 2, 0]],
            [[2, 2], [2, 2]],
            [[1], [5]],
            [[1, 5]],
            [[-3, -5], [-2, -7], [2, 0]],
            [[2, 1], [1, 3], [2, 1]],
            [[0, 0, 0], [1, 3, 2], [3, 1, 2]],
        ):
            m = equilibrium(table)
            a, b = ([Fraction(x) for x in m[key]] for key in ("ours", "theirs"))
            value = Fraction(m["value"])
            self.assertEqual(sum(a), 1)
            self.assertEqual(sum(b), 1)
            self.assertGreaterEqual(min(a + b), 0)
            for column in zip(*table):
                self.assertGreaterEqual(sum(p * v for p, v in zip(a, column)), value)
            for row in table:
                self.assertLessEqual(sum(p * v for p, v in zip(b, row)), value)

    def test_each_shared_champion_gets_one_job(self):
        for d in range(4):
            for f in range(6 - d):
                for g in range(6 - d - f):
                    want = {(f + sum(p), g + d - sum(p)) for p in itertools.product([0, 1], repeat=d)}
                    self.assertEqual(set(counts(f + d, g + d, d)), want)

    def test_order_bounds_on_all_small_conflicts(self):
        opts = [
            (a, b, k) for a, b in itertools.product(range(4), repeat=2) for k in range(min(a, b) + 1)
        ]
        for (a, b, u), (c, d, v) in itertools.product(opts, repeat=2):
            args = (a, b, c, d, u, v)
            common, limited, first, last = [
                sum(contest(*args, r)) for r in ("shared", "defense", "first", "respond")
            ]
            self.assertEqual(common, (a > c) + (b > d))
            self.assertGreaterEqual(limited, common)
            self.assertGreaterEqual(limited, last)
            self.assertGreaterEqual(last, first)


class DutyStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.params = dict(demo="attack", wide=True, index=0)
        cls.before = explore(cls.params)
        cls.data = inspect(cls.params)

    def test_policy_counterexample_and_cache_isolation(self):
        d = self.data
        self.assertEqual(d["ours"], {"primary": ["Annie"], "secondary": [], "both": ["Vi"]})
        self.assertEqual(d["theirs"], {"primary": ["Xin Zhao"], "secondary": [], "both": ["K'Sante"]})
        self.assertEqual(d["scores"], [[2, 3], [3, 2]])
        self.assertEqual(d["mix"]["value"], "5/2")
        self.assertEqual(d["outcomes"], dict(shared=2, defense=3, first=2, respond=3))
        self.assertEqual(d["rules"]["respond"]["losses"], 0)
        self.assertEqual(d["rules"]["first"]["losses"], 844)
        self.assertEqual(d["rules"]["first"]["fixes"], ["Xin Zhao"])
        for r in d["rules"].values():
            self.assertEqual((r["minimum"], r["eligible"]), (4, 26539))
            self.assertTrue(r["force"])
            self.assertFalse(r["controls"]["fixed"] or r["controls"]["river"] or r["controls"]["side"])
        self.assertEqual(explore(self.params), self.before)

    def test_illegal_answers_and_client_substitutions_rejected(self):
        for edit in [
            dict(last="Gnar"),
            dict(index="0"),
            dict(index=-1),
            dict(index=2),
            dict(index=True),
            dict(demo=None),
        ]:
            with self.assertRaises(ValueError):
                inspect({**self.params, **edit})

    def test_pure_scores_agree_with_every_reachable_assignment(self):
        x = problem({}, "jobs", 3)
        other = variant(x, "respond")
        self.assertIsNone(x.judge)
        for i in x.admitted:
            p = x.plans[i]
            for f in x.calls:
                for last in x.responses[f]:
                    if {last, f}.intersection(p["pair"]):
                        continue
                    before = x.checks(p, f, last)
                    after = other.checks(p, f, last)
                    if p["mode"] == "side":
                        self.assertEqual(before, after)
                        continue
                    self.assertEqual(before[:3], after[:3])
                    with patch("metis.duties.equilibrium", return_value={}):
                        result = exchange(x, p, f, last)
                    self.assertEqual(sum(before), result["outcomes"]["shared"])
                    self.assertEqual(sum(after), min(map(max, zip(*result["scores"]))))
