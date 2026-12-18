"""The map call may wait for the last pick. The lineup may not."""

from collections import Counter
from dataclasses import replace
from types import SimpleNamespace
import unittest

from metis.catalog import ROLES
from metis.relay import Matchup, VARIANTS, alternatives, exercise
from metis.relay_study import report
from metis.relay_view import api, after_last, score
from tools.verify_last_call import BANS, OPENING, Ending


def position(key="signal"):
    return exercise(VARIANTS[key]).branch(*OPENING)


class DecisionClockTests(unittest.TestCase):
    def test_two_different_quantifiers(self):
        b = position()
        self.assertEqual([k for k, v in b.guarantees().items() if v], ["react"])
        p = b.policy("react")
        self.assertEqual(p.options(["Annie"]), ["Maokai"])
        for second, required in (
            ("Kennen", "Xin Zhao"),
            ("Sylas", "Xin Zhao"),
            ("Taliyah", "Poppy"),
        ):
            self.assertEqual(p.options(["Annie", "Maokai", second]), [required])
        hold = position("pin").guarantees()
        self.assertFalse(any(hold.values()))
        for field in ("zone", "shove", "sequential"):
            rule = replace(VARIANTS["signal"], **{field: False})
            self.assertFalse(exercise(rule).branch(*OPENING).policy("react").holds())
        for field in ("ambessa", "jax"):
            rule = replace(VARIANTS["signal"], **{field: False})
            self.assertTrue(exercise(rule).branch(*OPENING).policy("react").holds())

    def test_every_ban_in_the_independent_proof(self):
        oracle = Ending()
        self.assertEqual(oracle.prevention(), 139 * 137)
        self.assertEqual(oracle.response(), {"Poppy": 413, "Xin Zhao": 18904, "Vi": 3})
        self.assertEqual(sum(oracle.response().values()), 140 * 138)
        self.assertEqual(sum(oracle.turn_fourteen().values()), 138)
        self.assertEqual(Ending(pin=True).prevention(late=True), 139 * 137)

    def test_all_lineups_and_instructions_have_the_same_lasts(self):
        b = position()
        z = b.mask_of(BANS)
        literal = Ending()
        for fourth in b.fourths(z):
            table = literal.table(BANS, fourth)
            masks = b.answers(z, fourth)
            actual = {}
            for route, available, lost in masks:
                for seat in route.seats:
                    key = tuple(seat["mapping"][r] for r in ROLES)
                    group = actual.setdefault(key, (set(b.names(available)), {}))
                    self.assertEqual(group[0], set(b.names(available)))
                    group[1][route.mode] = set(b.names(lost))
            self.assertEqual(actual, table, fourth)
            self.assertTrue(score(masks)["react"])
            self.assertEqual(
                score(masks)["either"], fourth not in {"Corki", "Ezreal", "Senna"}
            )

    def test_minimal_two_opponent_strategies(self):
        baseline = Ending().describe()
        self.assertEqual(len(baseline["all_lasts"]), 2)
        self.assertEqual([a[0] for a in baseline["all_lasts"]], ["Ambessa", "Jax"])
        self.assertEqual(len(baseline["minimal_attacks"]), 4)
        self.assertIn(["Poppy", "Vi"], baseline["minimal_attacks"])
        for key in ("signal", "pin"):
            row = api(
                dict(
                    case=key,
                    goal="react",
                    opener=OPENING[0],
                    third=OPENING[1],
                    bans=list(BANS),
                    fourth="Ezreal",
                )
            )
            phases = row["trials"]
            self.assertEqual(row["fourths"]["Ezreal"]["react"], key == "signal")
            self.assertEqual(len({tuple(t["lasts"]) for t in phases}), 1)
            self.assertEqual(len({tuple(t["pair"]) for t in phases}), 17)
            self.assertEqual(
                Counter(t["mode"] for t in phases), {"river": 10, "side": 9}
            )
            for t in phases:
                self.assertIn(
                    "Poppy" if t["mode"] == "river" or key == "pin" else "Vi", t["lost"]
                )

    def test_every_order_of_the_21_enemy_pairs(self):
        for key in ("signal", "pin"):
            b = position(key)
            z = b.mask_of(BANS)
            for top in ("Jax", "Ambessa"):
                outcomes = []
                for fourth in b.fourths(z):
                    for last in set(b.lasts[fourth]) - set(BANS):
                        poppy = "Poppy" in (fourth, last)
                        mode = "side" if poppy else "river"
                        support = any(
                            t.mode == mode
                            and t.pair == (top, "Taliyah")
                            and (v & ~x) & b.codes[last]
                            for t, v, x in b.answers(z, fourth)
                        )
                        self.assertEqual(support, key == "signal" or not poppy)
                        outcomes.append(support)
                self.assertEqual(
                    (len(outcomes), sum(outcomes)), (42, 42 if key == "signal" else 36)
                )

    def test_last_ban_bits_against_literal_last_picks(self):
        for key in ("signal", "pin"):
            b = position(key)
            first = ["Annie", "Maokai", "Kennen"]
            answer = []
            for n in b.free:
                if n in first:
                    continue
                z = b.mask_of(first + [n])
                if b.fourths(z) and all(
                    after_last(b.answers(z, f)) for f in b.fourths(z)
                ):
                    answer.append(n)
            self.assertEqual(b.policy("react").options(first), answer)

    def test_intersection_before_pruning_and_no_role_switch(self):
        # Two individually disqualified plans can have no common refutation.
        def route(mode, roles):
            seat = {"mapping": dict(zip(ROLES, roles))}
            return SimpleNamespace(mode=mode, seats=[seat], denied=3)

        def rows(roles):
            live = ((1 << 10) - 1) << 2
            lower = 31 << 2
            return [
                Matchup(route("river", "abcde"), live, lower),
                Matchup(route("side", roles), live, live ^ lower),
            ]

        matched = rows("abcde")
        self.assertTrue(after_last(matched))
        self.assertFalse(alternatives(matched)["either"])
        self.assertFalse(alternatives(matched)["same"])
        self.assertEqual(alternatives(matched)["react"][0].losses, 0)
        changed = rows("bacde")
        self.assertFalse(after_last(changed))
        self.assertFalse(alternatives(changed)["react"])

    def test_no_hidden_success_in_the_index(self):
        tables = report()["cases"]
        for case in tables.values():
            for row in case.values():
                self.assertTrue(
                    set(row["either"]) <= set(row["react"]) <= set(row["replies"])
                )
        # The effect is rare. Exhaust the three large comparison grids.
        cases = [
            (k, op, tl)
            for k in ("full", "zyra", "flex")
            for op, row in tables[k].items()
            for tl in row["react"]
            if tl not in row["either"]
        ]
        self.assertEqual(len(cases), 6)
        self.assertEqual({k for k, _, _ in cases}, {"flex"})
        for k, op, tl in cases:
            branch = exercise(VARIANTS[k]).branch(op, tl)
            self.assertFalse(branch.policy("either").holds())
            self.assertTrue(branch.policy("react").holds())
