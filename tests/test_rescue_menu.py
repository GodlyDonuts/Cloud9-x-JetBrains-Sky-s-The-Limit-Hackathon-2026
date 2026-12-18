"""Replay every assigned line and prove the menu minima by enumeration."""

from itertools import combinations, product
from unittest import TestCase

from metis.catalog import ROLES
from metis.draft import validate
from metis.rescue_menu import signature
from metis.salvage import Audit, GRAGAS, RULES, api


class RescueMenuTests(TestCase):
    def test_check_independent_assignments_and_card_pairs(self):
        for variant, permit, reset, start in product(RULES, *([(False, True)] * 3)):
            with self.subTest(variant=variant, permit=permit, reset=reset, start=start):
                state = api(
                    dict(variant=variant, permit=permit, reset=reset, start=start)
                )
                denied = [] if start else [("Gragas", "start")]
                audit = Audit(
                    variant,
                    withdraw=denied + ([] if reset else [("Gragas", "reset")]),
                    enemy_withdraw=denied,
                )
                extra = (GRAGAS,) if permit else ()
                universe = set(state["responses"])
                answers = {}
                # This is a plain set comparison. No packed clauses, menu
                # solver or candidate pruning for the minimum check.
                for pick, options in audit.branches("Jax", extra).items():
                    for route, results in options:
                        if results and not any(results.values()):
                            for job in route.seats:
                                card = signature(route.pair, job)
                                answers.setdefault(card, set()).add(pick)
                summary = state["policy"]
                self.assertEqual(len(answers), summary["choices"])
                self.assertFalse(any(value == universe for value in answers.values()))
                both = [
                    (a, b)
                    for a, b in combinations(answers, 2)
                    if answers[a] | answers[b] == universe
                ]
                self.assertEqual(summary["alternatives"], len(both))
                if not state["covered"]:
                    self.assertIsNone(summary["minimum"])
                    self.assertEqual(summary["missing"], ["Wukong"])
                    self.assertEqual(state["drills"], [])
                    continue
                self.assertEqual(summary["minimum"], 2)
                self.assertTrue(both)
                for drill in state["drills"]:
                    menu = drill["menu"]
                    self.assertEqual(len(menu["cards"]), 2)
                    first, other = menu["cards"]
                    self.assertEqual(
                        first["assignment"], drill["play"]["assignments"][0]
                    )
                    self.assertIn("Wukong", first["use"])
                    self.assertFalse(first["use"].keys() & other["use"].keys())
                    self.assertEqual(
                        first["use"].keys() | other["use"].keys(), universe
                    )
                    pin = signature(first["pair"], first["assignment"])
                    self.assertEqual(menu["alternatives"], sum(pin in p for p in both))
                    for card, alternate in (first, other), (other, first):
                        expected = answers[signature(card["pair"], card["assignment"])]
                        self.assertEqual(set(card["covers"]), expected)
                        self.assertEqual(
                            set(card["necessary"]), universe - set(alternate["covers"])
                        )

    def test_published_line_before_the_last_pick(self):
        for key in ("both_top_starts", "yunara_both_top_starts"):
            state = api(dict(variant=key, permit=True))
            audit = Audit(key)
            menu = state["drills"][0]["menu"]
            side, river = menu["cards"]
            self.assertEqual(side["pair"], ("Ambessa", "Gragas"))
            self.assertEqual(river["pair"], ("Malphite", "Wukong"))
            self.assertEqual(side["necessary"], ["Wukong"])
            self.assertEqual(river["necessary"], ["Ambessa", "Gragas"])
            self.assertEqual(menu["alternatives"], 2)
            self.assertEqual(len(river["use"]), 17)
            self.assertEqual(len(side["use"]["Wukong"]), 6)
            terminals = set()
            for card in menu["cards"]:
                self.assertEqual(card["together"], 0)
                mapping = card["assignment"]["mapping"]
                self.assertEqual(mapping["Mid"], "Twisted Fate")
                for role in ROLES:
                    if (role, mapping[role]) != GRAGAS:
                        self.assertIn(mapping[role], audit.pool[role])
                for fourth, lasts in card["use"].items():
                    # Derive all remaining last picks from complete opponent roles.
                    predicted = {
                        b
                        for a, b in audit.enemy
                        if a == fourth and b not in (*card["pair"], "Jax", "Annie")
                    }
                    self.assertEqual(set(lasts), predicted)
                    self.assertTrue(lasts)
                    for last in lasts:
                        line = (
                            *audit.base.prefix,
                            "Annie",
                            "Jax",
                            fourth,
                            *card["pair"],
                            last,
                        )
                        validate(audit.state["games"][:-1] + [list(line)])
                        terminals.add(line)
                        enemy = audit.enemy[fourth, last]
                        if fourth == "Wukong":
                            self.assertLessEqual(
                                len(enemy["start"]), len(card["tools"]["reset"])
                            )
                        else:
                            self.assertTrue(
                                len(card["tools"]["start"]) > len(enemy["reset"])
                                or len(card["tools"]["reach"]) > len(enemy["anchor"])
                            )
            self.assertEqual(menu["terminals"], len(terminals))
            self.assertEqual(len(terminals), 150)
