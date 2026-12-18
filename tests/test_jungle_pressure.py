from itertools import combinations
from unittest import TestCase

from metis.draft import assignments, validate
from metis.jungle_pressure import (
    ALL,
    ARCHIVE,
    GRAGAS,
    PERMISSIONS,
    QIYANA,
    JunglePressure,
)
from metis.reciprocal import HIDDEN, Reciprocal


def literal_ends(opening, pool, denied, grants):
    """Try pairs, then fill five distinct roles, without using completions."""
    roles = {role: set(names) for role, names in pool.items()}
    for role, champion in grants:
        roles[role].add(champion)
    eligible = set().union(*roles.values()) - denied - set(opening)
    return {
        pair: seats
        for pair in combinations(sorted(eligible), 2)
        if (seats := list(assignments([*opening, *pair], roles)))
    }


def literal_plans(seats, tags):
    """Derive the job counts directly from each mapping and eligible solo."""
    plans = set()
    for seat in seats:
        names = set(seat.values())
        starts = sum("start" in tags[c] for c in names)
        if starts >= 2 and any("zone" in tags[c] for c in names):
            plans.add(("river", starts, sum("reach" in tags[c] for c in names)))
        for role in ("Top", "Mid"):
            solo = seat[role]
            if "side" not in tags[solo]:
                continue
            four = names - {solo}
            jobs = {job for c in four for job in tags[c]}
            if {"clear", "move"} <= jobs:
                plans.add(("side", sum("reset" in tags[c] for c in four), 0))
    return plans


def enemy_rows(pressure, world):
    tags = pressure.state["tags"]
    ends = literal_ends(
        pressure.opponent,
        pressure.liquid_pool,
        pressure.cut,
        [p for p in PERMISSIONS if p[1] in world],
    )
    rows = {}
    for a, b in ends:
        names = (*pressure.opponent, a, b)
        counts = tuple(
            sum(job in tags[c] for c in names) for job in ("start", "reset", "anchor")
        )
        rows.setdefault(a, {})[b] = counts
        rows.setdefault(b, {})[a] = counts
    return rows


def survives(plan, enemy):
    mode, first, second = plan
    start, reset, anchor = enemy
    if mode == "side":
        return first >= start
    return first > reset or second > anchor


def literal_wins(pressure, worlds, grants):
    own = literal_ends(pressure.own, pressure.pool, pressure.cut, grants)
    routes = {
        pair: literal_plans(seats, pressure.state["tags"])
        for pair, seats in own.items()
    }
    enemy = [enemy_rows(pressure, w) for w in worlds]
    wins = []
    for ban in pressure.bans:
        clauses = {}
        for replies in enemy:
            for fourth, lasts in replies.items():
                active = {c: skills for c, skills in lasts.items() if c != ban}
                if fourth != ban and active:
                    clauses.setdefault(fourth, []).append(active)
        if clauses and all(
            any(
                all(
                    (after := [skills for c, skills in lasts.items() if c not in pair])
                    and all(survives(plan, skills) for skills in after)
                    for lasts in checks
                )
                for pair, map_plans in routes.items()
                if fourth not in pair and ban not in pair
                for plan in map_plans
            )
            for fourth, checks in clauses.items()
        ):
            wins.append(ban)
    return wins


class JunglePressureTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study = JunglePressure()

    def test_frozen_board_and_league_evidence(self):
        pressure = self.study
        self.assertEqual(
            (pressure.state["before"], pressure.state["patch"]), ("2026-06-13", "26.11")
        )
        self.assertEqual(len(pressure.state["games"][-1]), 14)
        self.assertEqual(
            (
                len(pressure.bans),
                len(pressure.earlier_league),
                len(pressure.candidates),
            ),
            (137, 76, 77),
        )
        self.assertEqual(
            [pressure.liquid_evidence[c]["leagueStarts"] for c in ALL], [0, 3, 2, 4, 3]
        )
        self.assertTrue(
            all(
                not row["alreadyInPool"] and not row["playerStarts"]
                for row in pressure.liquid_evidence.values()
            )
        )
        self.assertEqual(pressure.evidence[GRAGAS]["leagueStarts"], 0)

    def test_archived_roles_reproduce_reciprocal(self):
        old = Reciprocal()
        for grant in (
            QIYANA,
            ("Jungle", "Diana"),
            ("Mid", "Lissandra"),
            ("Top", "Kennen"),
        ):
            earlier = old.names(old.wins(HIDDEN, (grant,)))
            for hidden in (False, True):
                worlds = self.study.worlds(ARCHIVE, hidden)
                self.assertEqual(
                    self.study.names(self.study.winning_bans(worlds, (grant,))), earlier
                )

    def test_exact_ban_masks_against_literal_role_and_job_checks(self):
        pressure = self.study
        cases = (
            ((), False, (GRAGAS,)),
            (ARCHIVE, True, (QIYANA,)),
            (("Maokai",), False, (QIYANA,)),
            (("Poppy",), True, (QIYANA,)),
            (("Gragas", "Poppy"), True, (QIYANA, GRAGAS)),
            (("Maokai", "Poppy"), False, (QIYANA, ("Jungle", "Diana"))),
            (ALL, False, pressure.candidates),
            (ALL, True, pressure.candidates),
        )
        for permissions, hidden, grants in cases:
            with self.subTest(
                permissions=permissions, hidden=hidden, grants=len(grants)
            ):
                worlds = pressure.worlds(permissions, hidden)
                actual = pressure.names(pressure.winning_bans(worlds, grants))
                self.assertEqual(actual, literal_wins(pressure, worlds, grants))

    def test_joint_and_hidden_single_worlds_have_different_legal_pairs(self):
        pressure = self.study
        joint = pressure.enemy_menu(ALL)
        hidden = [pressure.enemy_menu(w) for w in pressure.worlds(ALL, True)]
        # Kennen plus Maokai needs both roles. Multiple new junglers are
        # possible one at a time, through different legal last-pick names.
        self.assertIn("Maokai", joint["Kennen"])
        self.assertTrue(all("Maokai" not in menu.get("Kennen", {}) for menu in hidden))
        self.assertIn("Maokai", joint["Gragas"])
        self.assertIn("Poppy", joint["Gragas"])

    def test_every_single_and_double_fails_and_minimal_enemy_pairs(self):
        pressure = self.study
        for label, report in pressure.summary().items():
            with self.subTest(label=label):
                self.assertEqual(len(report["scenarios"]), 32)
                self.assertEqual(
                    report["minimalBlockingSets"],
                    [("Gragas", "Maokai"), ("Maokai", "Poppy")],
                )
                rows = {r["permissions"]: r for r in report["scenarios"]}
                self.assertEqual(rows[ALL]["singles"], [])
                self.assertEqual(rows[ALL]["doubles"]["earlierLeague"], 0)
                self.assertEqual(rows[ALL]["doubles"]["withBlaberGragas"], 0)
                self.assertEqual(
                    rows[("Maokai",)]["allCloud9Permissions"]["bans"], ["Maokai"]
                )
                self.assertEqual(
                    rows[("Poppy",)]["allCloud9Permissions"]["bans"],
                    ["Gragas", "Poppy"],
                )

    def test_specific_failed_and_passing_replays(self):
        pressure = self.study
        worlds = pressure.worlds(ALL, False)
        for ban, fourth, last_menu, count in (
            ("Gragas", "Maokai", ["Jax", "K'Sante"], 78),
            ("K'Sante", "Gragas", ["Maokai"], 69),
        ):
            fail = pressure.witness(worlds, ban, (QIYANA,), fourth)
            self.assertFalse(fail["passes"])
            cert = fail["failure"]
            visible = cert["visiblePairByWorld"][0]
            self.assertEqual(visible["lastMenu"], last_menu)
            self.assertEqual(visible["pairs"], count)
            for suffix in visible["replies"]:
                self.assertEqual(suffix[:3], ["Annie", ban, fourth])
                self.assertIn(suffix[-1], last_menu)
                self.assertIn(suffix[-1], enemy_rows(pressure, ALL)[fourth])
                validate(
                    [
                        *pressure.state["games"][:-1],
                        [*pressure.state["games"][-1], *suffix],
                    ]
                )
        worlds = pressure.worlds(ARCHIVE, True)
        hit = pressure.witness(worlds, "Gragas", (QIYANA,))
        self.assertTrue(hit["passes"])
        self.assertEqual(len(hit["responses"]), 19)

    def test_minimal_two_fourth_menu_against_all_77_grants(self):
        pressure = self.study
        grants = pressure.candidates
        tags = pressure.state["tags"]
        own = literal_ends(pressure.own, pressure.pool, pressure.cut, grants)
        all_plans = {pair: literal_plans(seats, tags) for pair, seats in own.items()}
        for hidden in (False, True):
            with self.subTest(hidden=hidden):
                worlds = pressure.worlds(("Maokai", "Poppy"), hidden)
                result = pressure.forcing_menu(worlds, grants)
                self.assertEqual(result["coveredBans"], 137)
                # A single fourth cannot answer that same champion's ban.
                self.assertEqual(result["minimumFourthMenu"], 2)
                seen = set()
                for script in result["scripts"]:
                    fourth = script["fourth"]
                    enemy = enemy_rows(pressure, script["world"])[fourth]
                    lasts = {row["champion"] for row in script["lastMenu"]}
                    for ban in script["bans"]:
                        self.assertNotIn(ban, seen)
                        seen.add(ban)
                        self.assertNotEqual(ban, fourth)
                        for pair, plans in all_plans.items():
                            if ban in pair or fourth in pair:
                                continue
                            self.assertTrue(
                                any(
                                    all(not survives(plan, enemy[c]) for plan in plans)
                                    for c in lasts - set(pair) - {ban}
                                ),
                                (hidden, ban, fourth, pair),
                            )
                self.assertEqual(seen, set(pressure.bans))
