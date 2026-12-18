import unittest
from unittest.mock import patch
from itertools import product
from functools import reduce
from operator import or_

from metis.draft import REPLAYS, validate
from metis.may_bans import MAY, Board, api, board
from tools.audit_hinge import audit


class MayBanTests(unittest.TestCase):
    def test_independent_rule_engine_and_direct_enumeration(self):
        for args, control, passing, names in (
            ({}, {}, 294, 1),
            ({"mega": False}, {"gnar_start": False}, 21756, 148),
            ({"traps": True}, {"caitlyn_zone": True}, 0, 0),
            ({"familiar": "either"}, {"paired_c9": False}, 21756, 148),
            ({"familiar": "both"}, {"paired_tl": True}, 21756, 148),
            ({"deny": False}, {"deny_tl": False}, 21756, 148),
        ):
            with self.subTest(args=args):
                study = Board(**args)
                counts = study.surface()
                check = audit(board().state, **control)
                self.assertEqual(len(study.free), 148)
                self.assertEqual(check["tl_pick_pairs"], len(study.enemy))
                self.assertEqual(sum(counts.values()), passing)
                self.assertEqual(check["successful_ban_pairs"], passing)
                self.assertEqual(sum(n == 147 for n in counts.values()), names)
                self.assertEqual(study.surface(adaptive=True), counts)
                recorded = api(args)
                self.assertEqual(
                    check["recorded_bans_winning_cards"], recorded["replies"]["Gnar"]
                )

    def test_surviving_lines_are_legal_and_the_order_matters(self):
        study = board()
        menu = study.menu("Gnar")
        self.assertEqual((menu["target"], menu["best"], menu["count"]), (147, 145, 20))
        self.assertEqual(
            [(study.lines[i].fourth, study.lines[i].last) for i in menu["chosen"]],
            [("Ambessa", "K'Sante"), ("Gwen", "Malphite")],
        )
        base = study.state["games"]
        for name in study.free:
            if name == "Gnar":
                continue
            surviving = [
                i for i in menu["chosen"] if study.coverage("Gnar")[i] & study.bit[name]
            ]
            self.assertTrue(surviving)
            c = study.lines[surviving[0]]
            self.assertTrue(c.past)
            self.assertTrue(all(p["at"][:10] < study.state["before"] for p in c.past))
            for enemy in study.enemy:
                if set(enemy).isdisjoint({"Gnar", name, c.fourth}):
                    self.assertNotIn(enemy, c.failures)
                    validate(
                        [
                            *base[:-1],
                            [*base[-1], "Gnar", name, c.fourth, *enemy, c.last],
                        ]
                    )
        offered = api(dict(first="Gnar", second="K'Sante"))
        self.assertEqual(offered["selected"], menu["chosen"][1])
        self.assertFalse(offered["lines"][menu["chosen"][0]]["active"])

    def test_the_first_fourteen_only(self):
        with patch.dict(REPLAYS[MAY], actions=REPLAYS[MAY]["actions"][:14]):
            report = Board().surface()
        self.assertEqual(report, board().surface())
        self.assertEqual(report["Naafiri"], 1)
        self.assertEqual([c for c, n in report.items() if n > 1], ["Gnar"])
        d = api({})
        self.assertNotIn("actions", d)
        self.assertEqual(
            d["opening"], [["Ashe", "Seraphine", "Annie"], ["Karma", "Caitlyn", "Ryze"]]
        )
        self.assertEqual(d["replies"]["Gnar"], 9)
        self.assertEqual(len(d["trial"]["pairs"]), 63)
        self.assertEqual(
            api({"mode": "record"})["actions"][14:],
            ["Naafiri", "Gnar", "Nocturne", "Xin Zhao", "Renekton", "Sion"],
        )

    def test_witnesses_preserve_all_failures(self):
        data = api(dict(second="Vi"))
        self.assertEqual(data["replies"]["Vi"], 0)
        self.assertEqual(data["trial"]["counts"], dict(theirs=3))
        self.assertTrue(
            all(
                r["plan"]["mode"] == "river" and "Gnar" in r["pair"]
                for r in data["trial"]["pairs"]
                if r["why"]
            )
        )
        self.assertFalse(any(r["together"] for r in data["trial"]["pairs"] if r["why"]))

    def test_all_policy_combinations_are_consistent(self):
        for mega, traps, deny, familiar in product(
            (False, True), (False, True), (False, True), ("cloud9", "both", "either")
        ):
            study = Board(mega=mega, traps=traps, deny=deny, familiar=familiar)
            for name in ("Gnar", "Naafiri", "Vi", "Skarner"):
                fixed = reduce(or_, study.coverage(name), 0)
                self.assertFalse(fixed & ~study.adaptive(name))
                self.assertEqual(study.menu(name)["target"], fixed.bit_count())
                self.assertFalse(fixed & study.bit[name])

    def test_invalid_requests(self):
        for body in [
            dict(first="Gnar"),
            dict(mega=0),
            dict(deny="yes"),
            dict(familiar=None),
            dict(second="Annie"),
            dict(line=True),
            dict(line=-1),
            dict(mode="record", first="Ashe"),
        ]:
            with self.assertRaises(ValueError):
                api(body)
