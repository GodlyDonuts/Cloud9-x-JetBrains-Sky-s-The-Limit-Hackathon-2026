"""Checks for the current-pick role diagnostic."""

from copy import deepcopy
from itertools import combinations
from random import Random
import unittest

from metis.catalog import ROLES
from metis.draft import REPLAYS
from metis.lab import DEFAULT, context
from metis.role_gap import diagnose


def _can_seat(names, edges):
    """Independent augmenting-path check on champion-to-role edges."""
    occupants = {}

    def place(name, tried):
        for role in ROLES:
            if (name, role) not in edges or role in tried:
                continue
            tried.add(role)
            if role not in occupants or place(occupants[role], tried):
                occupants[role] = name
                return True
        return False

    return all(place(name, set()) for name in names)


def _reference(names, eligible):
    all_edges = {(name, role) for name in names for role in ROLES}
    missing = all_edges - eligible
    for cost in range(len(names) + 1):
        repairs = {
            frozenset(extra)
            for extra in combinations(missing, cost)
            if _can_seat(names, eligible.union(extra))
        }
        if repairs:
            return cost, repairs
    raise AssertionError("Allowing all edges must seat all picks.")


def _set_pools(state, eligible):
    state["pools"]["F"] = {
        role: [name for name, assigned in eligible if assigned == role] for role in ROLES
    }


class RoleGapTests(unittest.TestCase):
    def setUp(self):
        self.state = context({})
        self.names = ["Lulu", "Yunara", "Twisted Fate"]

    def test_empty_benches_and_bans(self):
        pool = context({"games": [self.state["games"][-1][:6]]})
        for bench, team in zip("FS", ("Cloud9", "Team Liquid")):
            self.assertEqual(
                diagnose(pool)[bench],
                dict(team=team, picks=[], roles={}, placements=[], supported=True, cost=0, repairs=[],
                     repairCount=0, witness=[], slots=[]),
            )

    def test_displays_only_roles_in_a_joint_assignment(self):
        _set_pools(self.state, {
            ("Lulu", "Top"), ("Lulu", "Mid"), ("Yunara", "Top"),
            ("Twisted Fate", "Jungle"), ("Twisted Fate", "Support"),
        })
        result = diagnose(self.state)["F"]
        self.assertTrue(result["supported"])
        self.assertEqual(result["roles"], {
            "Lulu": ["Mid"], "Yunara": ["Top"], "Twisted Fate": ["Jungle", "Support"],
        })
        self.assertEqual((result["cost"], result["repairs"], result["repairCount"]), (0, [], 0))
        self.assertEqual(result["placements"], [
            ["Mid", "Top", "Jungle"], ["Mid", "Top", "Support"],
        ])

    def test_explicit_approval_changes_support_but_does_not_create_observations(self):
        rejected = context({"edits": {"F": {"Support": {"Lulu": False}}}})
        prior = deepcopy(rejected)
        result = diagnose(rejected)["F"]
        self.assertEqual(rejected, prior)
        self.assertFalse(result["supported"])
        self.assertEqual((result["witness"], result["slots"], result["cost"]), (["Lulu"], [], 1))
        self.assertIn([dict(role="Support", champion="Lulu", starts=3, player="Vulcan",
                            team_starts=3)], result["repairs"])
        self.assertIn([dict(role="Top", champion="Lulu", starts=0, player="Thanatos",
                            team_starts=3)], result["repairs"])
        approved = context({"edits": {"F": {"Support": {"Lulu": False}, "Top": {"Lulu": True}}}})
        self.assertEqual(diagnose(approved)["F"]["roles"]["Lulu"], ["Top"])
        self.assertEqual(approved["scouts"]["F"]["played"]["Top"]["Lulu"], 0)

    def test_coupled_witness_and_cap(self):
        _set_pools(self.state, {(name, role) for name in self.names for role in ROLES[:2]})
        result = diagnose(self.state)["F"]
        self.assertFalse(result["supported"])
        self.assertEqual(result["roles"], {})
        self.assertEqual(result['placements'], [])
        self.assertEqual(result["witness"], self.names)
        self.assertEqual(result["slots"], ["Top", "Jungle"])
        self.assertEqual((result["cost"], result["repairCount"]), (1, 9))
        self.assertEqual(
            [(rows[0]["role"], rows[0]["champion"]) for rows in result["repairs"]],
            [("Mid", name) for name in self.names] + [("Bot", name) for name in self.names[:2]],
        )

    def test_team_keys_use_benches_and_include_late_picks(self):
        actions = REPLAYS[DEFAULT]["actions"]
        for length, opponent, cloud9 in (
            (16, ["Lulu", "Yunara", "Twisted Fate"], ["Neeko", "Viktor", "Ezreal"]),
            (17, ["Lulu", "Yunara", "Twisted Fate"], ["Neeko", "Viktor", "Ezreal", "Naafiri"]),
            (20, ["Lulu", "Yunara", "Twisted Fate", "Sejuani", "Ambessa"],
             ["Neeko", "Viktor", "Ezreal", "Naafiri", "Shen"]),
        ):
            draft = context({"games": [actions[:length]], "first": "Team Liquid"})
            result = diagnose(draft)
            self.assertEqual(result["F"]["team"], "Cloud9")
            self.assertEqual(result["F"]["picks"], cloud9)
            self.assertEqual(result["S"]["team"], "Team Liquid")
            self.assertEqual(result["S"]["picks"], opponent)

    def test_earlier_locks_do_not_change_a_current_diagnostic(self):
        series = self.state["games"]
        just_current = context({"games": series[-1:]})
        self.assertEqual(len(self.state["locked"]), 20)
        self.assertEqual(just_current["locked"], [])
        self.assertEqual(diagnose(just_current), diagnose(self.state))

    def test_unobserved_full_lineup_reports_tie_and_exact_distinct_count(self):
        full = context({"before": "2000-01-01", "games": [REPLAYS[DEFAULT]["actions"]]})
        result = diagnose(full)["F"]
        self.assertEqual((result["cost"], result["repairCount"]), (5, 120))
        self.assertEqual(result["witness"], ["Lulu"])
        self.assertEqual(result["slots"], [])
        self.assertEqual(len(result["repairs"]), 5)
        for repair in result["repairs"]:
            self.assertEqual([edge["role"] for edge in repair], list(ROLES))
            self.assertEqual({edge["champion"] for edge in repair}, set(result["picks"]))
            self.assertTrue(all(edge["player"] is None for edge in repair))
            self.assertTrue(all(edge["starts"] == edge["team_starts"] == 0 for edge in repair))

    def test_against_independent_matching_oracle(self):
        rng = Random(162)
        edges = [(name, role) for name in self.names for role in ROLES]
        for probability in (0.12, 0.35, 0.65):
            for _ in range(36):
                eligible = {edge for edge in edges if rng.random() < probability}
                _set_pools(self.state, eligible)
                result = diagnose(self.state)["F"]
                cost, all_repairs = _reference(self.names, eligible)
                self.assertEqual(result["cost"], cost)
                self.assertEqual(result["supported"], cost == 0)
                if not cost:
                    feasible = {}
                    for name in self.names:
                        feasible[name] = [
                            role for role in ROLES if (name, role) in eligible
                            and _can_seat([c for c in self.names if c != name],
                                          {e for e in eligible if e[1] != role})
                        ]
                    self.assertEqual(result["roles"], feasible)
                    continue
                reported = {
                    frozenset((row["champion"], row["role"]) for row in repair)
                    for repair in result["repairs"]
                }
                self.assertEqual(result["repairCount"], len(all_repairs))
                self.assertEqual(len(reported), min(5, len(all_repairs)))
                self.assertLessEqual(reported, all_repairs)
                witness = result["witness"]
                self.assertFalse(_can_seat(witness, eligible))
                self.assertEqual(set(result["slots"]), {r for c, r in eligible if c in witness})
                self.assertTrue(all(
                    _can_seat(subset, eligible)
                    for size in range(1, len(witness))
                    for subset in combinations(self.names, size)
                ))
