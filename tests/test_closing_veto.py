import unittest
from unittest.mock import patch

from metis.closing_veto import (
    reasons,
    hedge,
    _lists,
    local_gate_review,
    review,
    review_hedges,
    sensitivity,
)
from metis.draft import REPLAYS


class ClosingVetoTests(unittest.TestCase):
    def test_hedge_uses_two_distinct_slots_and_falls_back_to_role(self):
        self.assertEqual(
            hedge({"role": ["Ornn", "Sion"], "comfort": ["Ornn", "Gnar"]}),
            ["Ornn", "Gnar"],
        )
        self.assertEqual(
            hedge({"role": ["Ornn", "Sion"], "comfort": ["Ornn"]}),
            ["Ornn", "Sion"],
        )

    def test_pool_reasons_find_individual_gaps_and_role_conflicts(self):
        pools = {
            "Top": ["Ornn", "Sion"],
            "Jungle": ["Sejuani"],
            "Mid": ["Azir"],
            "Bot": ["Sivir"],
            "Support": ["Nami"],
        }
        visible = ("Ornn", "Sejuani", "Azir", "Sivir")
        self.assertEqual(
            reasons(visible, ["Sion", "Nami", "Shen"], pools),
            [
                dict(
                    name="Sion",
                    reason="role-collision",
                    champions=["Ornn", "Sion"],
                    roles=["Top"],
                ),
                dict(
                    name="Nami",
                    reason="supported",
                    champions=["Nami"],
                    roles=["Support"],
                ),
                dict(
                    name="Shen",
                    reason="candidate-unsupported",
                    champions=["Shen"],
                    roles=[],
                ),
            ],
        )
        self.assertEqual(
            reasons(("Shen", *visible[1:]), ["Nami"], pools)[0]["champions"],
            ["Shen"],
        )
        collision = reasons(("Ornn", "Sion", "Sejuani", "Azir"), ["Nami"], pools)[0]
        self.assertEqual(collision["reason"], "visible-role-collision")
        self.assertEqual(collision["champions"], ["Ornn", "Sion"])

    def test_liquid_explanation_works_with_hidden_picks_removed(self):
        review.cache_clear()
        with patch.dict(REPLAYS[153], actions=REPLAYS[153]["actions"][:17]):
            expected = review(153)
        review.cache_clear()
        self.assertEqual(review(153), expected)
        self.assertEqual(
            [row["reason"] for row in expected["reasons"]],
            ["candidate-unsupported", "supported"],
        )
        self.assertEqual(expected["lists"]["complete"], ["Ambessa", "Shen"])
        self.assertEqual(expected["ranks"]["Shen"], 3)
        self.assertEqual(review(163)["reasons"][0]["champions"], ["Syndra"])
        self.assertEqual(review(163)["lists"]["individual"], ["Gnar", "Ambessa"])
        self.assertEqual(review(163)["lists"]["complete"], [])
        self.assertEqual(review(163)["gaps"], [dict(name="Syndra", team=0, player=0)])
        self.assertEqual(review(58)["gaps"], [dict(name="Poppy", team=1, player=1)])
        for value in [None, -1, True, len(REPLAYS), "3"]:
            with self.assertRaises(ValueError):
                review(value)

    def test_no_veto_ledger_during_blind_or_unfinished_calls(self):
        from metis.closing_view import api

        cases = [
            c["key"]
            for c in api(dict(mode="menu"))["cases"]
            if c["key"].startswith("c")
        ]
        self.assertEqual(len(cases), 78)
        for key in cases:
            self.assertNotIn("roleCheck", api(dict(mode="call", key=key)))
            steps = [api(dict(stage=i, key=key)) for i in range(3)]
            for step in steps[:-1]:
                self.assertNotIn("vetoStudy", step)
                self.assertNotIn("answer", step)
                self.assertEqual(step["roleCheck"], steps[-1]["roleCheck"])
            end = steps[-1]
            self.assertEqual(
                end["vetoStudy"]["n"], 43 if end["teams"][0] == "Cloud9" else 35
            )
            for v, reason in zip(end["local"], end["roleCheck"]["reasons"]):
                self.assertEqual(v["name"], reason["name"])
                self.assertEqual(bool(v["roles"]), reason["reason"] == "supported")
        for key in ["t0", "r722"]:
            res = api(dict(stage=2, key=key))
            self.assertNotIn("roleCheck", res)
            self.assertNotIn("vetoStudy", res)

    def test_ignore_the_roles_only_in_the_relaxed_rule(self):
        pools = dict(Top=["A", "B"], Mid=["C"], Bot=["D"], Jungle=["E"], Support=["F"])
        valid = _lists(["A", "C", "D", "E"], ["B", "G", "F"], pools)
        self.assertEqual(
            valid, dict(model=["B", "G"], complete=["F"], individual=["B", "F"])
        )

    def test_exploratory_ledger_retains_all_attempts(self):
        hedges = review_hedges()
        for key, attempts, model, hand in (
            ("trial2025", 435, 167, 134),
            ("replication2026", 745, 253, 166),
            ("cloud9Opponents", 43, 10, 10),
            ("cloud9All", 78, 20, 18),
        ):
            with self.subTest(key=key):
                row = hedges[key]
                self.assertEqual(
                    (row["n"], row["model"], row["hedge"]), (attempts, model, hand)
                )
        sensitivity_test = sensitivity()
        self.assertEqual(
            [sensitivity_test[k] for k in ("n", "visibleFour", "onePick")], [43, 6, 4]
        )
        gate = local_gate_review()["cloud9Opponents"]
        self.assertEqual(
            [gate[k] for k in ("n", "model", "complete", "individual")], [43, 10, 4, 11]
        )
        self.assertEqual(
            [
                gate[k]
                for k in (
                    "completeLost",
                    "completeAdded",
                    "individualLost",
                    "individualAdded",
                )
            ],
            [7, 1, 3, 4],
        )
        self.assertEqual(
            [row["key"] for row in gate["changes"] if row["gain"]], ["c153"]
        )
        self.assertIn(
            "c163", [row["key"] for row in gate["changes"] if not row["gain"]]
        )
        self.assertEqual(
            [gate[k] for k in ("completeBoards", "completeFull", "individualBoards")],
            [13, 12, 40],
        )
        all_cases = local_gate_review()["cloud9All"]
        self.assertEqual(
            [
                all_cases[k]
                for k in (
                    "visible-pick-unsupported",
                    "candidate-unsupported",
                    "supported",
                )
            ],
            [104, 17, 35],
        )


if __name__ == "__main__":
    unittest.main()
