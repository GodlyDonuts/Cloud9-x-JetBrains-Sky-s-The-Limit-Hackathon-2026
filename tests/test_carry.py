"""Challenge the future-role bound with independent assignment and repair oracles."""

from collections import Counter
from itertools import combinations, permutations
from random import Random
from unittest import TestCase

from metis.carry import (
    _candidate_list,
    _field,
    bits,
    continuity,
    evaluate_branches,
    hall_margin,
    live_branches,
    repairs,
    unions,
)
from metis.catalog import CHAMPIONS, ROLES
from metis.draft import picks, validate
from metis.lab import context
from metis.server import api


def can_play(pool, remove):
    # Deliberately direct small-instance oracle, independent of the Hall calculation.
    names = set().union(*pool.values()) - remove
    return any(all(c in pool[r] for c, r in zip(order, ROLES)) for order in permutations(names, 5))


def exact_margin(pool, remove):
    names = set().union(*pool.values()) - remove
    for k in range(len(names) + 1):
        if any(not can_play(pool, remove.union(chosen)) for chosen in combinations(sorted(names), k)):
            return k


class FutureBound(TestCase):
    def test_all_removal_subsets(self):
        rng = Random(446)
        universe = sorted(CHAMPIONS)[:7]
        for _ in range(60):
            pool = {r: rng.sample(universe, rng.randrange(1, 6)) for r in ROLES}
            remove = set(rng.sample(universe, rng.randrange(3)))
            self.assertEqual(hall_margin(unions(pool), bits(remove))[0], exact_margin(pool, remove))
            self.assertEqual(bool(_field(pool, remove)), can_play(pool, remove))

    def test_joint_role_failure(self):
        a, b, c, d, e = sorted(CHAMPIONS)[:5]
        pool = dict(zip(ROLES, [[a, b], [b, a], [c], [d], [e]]))
        self.assertEqual(hall_margin(unions(pool), bits([a]))[0], 0)
        self.assertTrue(all(set(names) - {a} for names in pool.values()))
        self.assertIsNone(_field(pool, {a}))

    def test_repair_matches_all_approval_subsets(self):
        rng = Random(137)
        universe = sorted(CHAMPIONS)[:10]
        for _ in range(40):
            pool = {r: rng.sample(universe, rng.randrange(2, 7)) for r in ROLES}
            options = rng.sample([(r, c) for r in ROLES for c in universe if c not in pool[r]], 6)
            available = {x: dict(role=x[0], champion=x[1], n=1) for x in options}
            branches = [(bits(rng.sample(universe, 2)), (str(i),)) for i in range(3)]
            answers = []
            limit = rng.choice((1, 2))
            for k in range(5):
                for extra in combinations(options, k):
                    updated = {r: pool[r] + [c for z, c in extra if z == r] for r in ROLES}
                    if min(hall_margin(unions(updated), m)[0] for m, _ in branches) > limit:
                        answers.append(extra)
                if answers:
                    break
            result = repairs(pool, 0, branches, available, limit, 4)
            self.assertEqual(result["count"], len(answers))
            self.assertEqual(result["minimum"], len(answers[0]) if answers else None)

    def test_all_june_endings_and_minimal_first_selection_price(self):
        s = context({})
        first = api("/api/continuity", dict(attackerFirst=False))
        second = continuity({})
        self.assertEqual((first["low"], first["high"], first["branches"]), (3, 3, 1151))
        self.assertEqual(first["roles"], ("Support",))
        self.assertTrue(first["fixed"])
        self.assertEqual(first["remaining"], ["Alistar", "Karma", "Nami"])
        self.assertEqual(
            first["spent"], [["Rakan", "Seraphine"], ["Bard", "Nautilus"], ["Lulu", "Neeko"]]
        )
        prior = set(s["locked"])
        self.assertIn("Karma", s["games"][-1])
        self.assertNotIn("Karma", prior)
        self.assertEqual((first["legalLower"], first["repair"]["minimum"]), (1, 1))
        self.assertEqual({row[0]["champion"] for row in first["repair"]["options"]}, {"Braum", "Thresh"})
        self.assertEqual((second["legalLower"], second["repair"]["minimum"]), (4, 4))
        self.assertEqual(second["repair"]["count"], 12)
        for edits in second["repair"]["options"]:
            self.assertEqual(Counter(c["role"] for c in edits), {"Support": 2, "Bot": 1, "Jungle": 1})
            pool = {role: champions.copy() for role, champions in s["pools"]["F"].items()}
            for edit in edits:
                pool[edit["role"]].append(edit["champion"])
            result = evaluate_branches(pool, bits([*prior, *picks(s["games"][-1])]), live_branches(s))
            self.assertGreaterEqual(result["low"], 5)
        self.assertEqual(continuity(dict(scope="river"))["repair"]["minimum"], 4)
        side = continuity(dict(scope="side"))
        self.assertEqual((side["repair"]["minimum"], side["legalLower"], side["branches"]), (3, 3, 15))

    def test_every_shown_attack_is_playable_and_breaks_the_declared_role(self):
        for cfg in [{}, {"attackerFirst": False}, {"targetSeat": "S"}, {"id": 150}, {"id": 190}]:
            s = context(cfg)
            result = continuity(cfg)
            cases = [(result["attack"], None, [])]
            for row in result["rolesTested"]:
                cases.extend((w["attack"], row["role"], w["add"]) for w in row["witnesses"])
            for attack, role, extra in cases:
                if attack is None:
                    continue
                current = attack["current"]
                next_game = attack["next"]
                self.assertEqual(current[:16], s["games"][-1])
                locked = validate(s["games"][:-1] + [current, next_game])
                self.assertEqual(len(locked), 10 * len(s["games"]))
                seat = result["targetSeat"]
                other = "S" if seat == "F" else "F"
                team = s["scouts"][other]["team"]
                self.assertEqual(attack["first"] == team, result["attackerFirst"])
                self.assertTrue(
                    set(attack["bans"])
                    <= set(next_game[::2] if attack["first"] == team else next_game[1::2])
                )
                for name, champion in attack["lineup"].items():
                    self.assertIn(champion, s["pools"][other][name])
                    self.assertNotIn(champion, locked.union(next_game[:6]))
                if attack["picks"]:
                    self.assertEqual(next_game[-1], attack["picks"])
                    self.assertIn(next_game[-1], attack["lineup"].values())
                pool = s["pools"][seat].copy()
                if role:
                    pool[role] = pool[role] + list(extra)
                self.assertIsNone(_field(pool, locked.union(next_game)))
                self.assertIsNotNone(_field(pool, locked))

    def test_edits_and_seat_validation(self):
        s = context({})
        candidates = _candidate_list(s, "F", bits(s["locked"]), {"Support": {"Braum": False}})
        self.assertNotIn(("Support", "Braum"), candidates)
        for bad in [
            dict(targetSeat=1),
            dict(attackerFirst="yes"),
            dict(scope="forward"),
            dict(games=[[]]),
            dict(id=150, scope="river"),
        ]:
            with self.assertRaises(ValueError):
                continuity(bad)
        accepted = continuity(dict(edits={"F": {"Support": {"Braum": True}}}, attackerFirst=False))
        self.assertEqual(accepted["low"], 4)
        self.assertNotIn("repair", accepted)
        self.assertIsNone(accepted["attack"])
        self.assertEqual(continuity({"id": 176})["low"], 0)

    def test_complete_draft_freezes_current_finish(self):
        s = context({})
        game = continuity({})["attack"]["current"]
        report = continuity({"games": s["games"][:-1] + [game]})
        self.assertEqual(report["branches"], 1)
        self.assertEqual(report["ending"], tuple(game[-4:]))
        self.assertEqual(report["attack"]["current"], game)
