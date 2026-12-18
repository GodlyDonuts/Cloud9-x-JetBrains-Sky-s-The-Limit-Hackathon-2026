from itertools import combinations
from unittest import TestCase

from metis.draft import assignments, validate
from metis.reciprocal import (
    DIANA,
    FIRST,
    GRAGAS,
    HIDDEN,
    OPTIONS,
    QIYANA,
    RULES,
    WORLDS,
    Reciprocal,
    common_bans,
    expanded,
    passing_bans,
)
from metis.wave import credit, threats


def literal_wins(audit, grants):
    """Delete the literal ban and picks from each world's legal closing pairs."""
    routes = audit.own_routes(grants)
    partners = {w: audit.enemy_menu(w) for w in WORLDS}
    wins = {w: [] for w in (*WORLDS, HIDDEN)}
    for ban in audit.bans:
        for world in wins:
            worlds = WORLDS if world == HIDDEN else (world,)
            legal = {}
            for w in worlds:
                for fourth, menu in partners[w].items():
                    lasts = menu.keys() - {ban}
                    if fourth != ban and lasts:
                        legal.setdefault(fourth, []).append((menu, lasts))
            if legal and all(
                any(
                    ban not in route.pair
                    and fourth not in route.pair
                    and all(
                        (after := lasts - set(route.pair))
                        and all(
                            not threats(route, menu[last][0], False) for last in after
                        )
                        for menu, lasts in checks
                    )
                    for route in routes
                )
                for fourth, checks in legal.items()
            ):
                wins[world].append(ban)
    return wins


class ReciprocalTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.audits = {rule: Reciprocal(rule) for rule in RULES}

    def test_closing_menu_and_hidden_world_guards(self):
        codes = {"X": 0b001, "Y": 0b010, "Z": 0b100}
        self.assertEqual(passing_bans(set(), set(), codes, 0b111), 0)
        self.assertEqual(passing_bans({"X"}, {"X"}, codes, 0b111), 0)
        self.assertEqual(passing_bans({"X"}, set(), codes, 0b111), 0b110)
        self.assertEqual(passing_bans({"X", "Y"}, {"X"}, codes, 0b111), 0b001)
        self.assertEqual(passing_bans({"X", "Y"}, {"X", "Y"}, codes, 0b111), 0)
        # Ban X admits this fourth in both worlds. Each route has a different
        # answer there. Ban Y admits it only in the second world.
        required = {"a": 0b01, "b": 0b11}
        self.assertEqual(common_bans(required, {"a": 0b01, "b": 0b00}), 0)
        self.assertEqual(common_bans(required, {"a": 0b00, "b": 0b11}), 0b10)

    def test_exact_ban_masks_against_literal_deletions(self):
        for rule, audit in self.audits.items():
            self.assertEqual(len(audit.bans), 137)
            for grants in (
                (),
                (GRAGAS,),
                (QIYANA,),
                (("Top", "Jax"),),
                (("Top", "Kennen"), ("Mid", "Lissandra")),
            ):
                with self.subTest(rule=rule, grants=grants):
                    expected = literal_wins(audit, grants)
                    for world, bans in expected.items():
                        self.assertEqual(audit.names(audit.wins(world, grants)), bans)

    def test_search_evidence_tiers_and_policy_boundary(self):
        known = {QIYANA, DIANA, ("Top", "Kennen"), ("Mid", "Lissandra")}
        for rule, audit in self.audits.items():
            report = audit.search()
            for world in (*WORLDS, HIDDEN):
                self.assertEqual(report[world]["oldGragas"]["count"], 0)
                prior = report[world]["tiers"]["prior_player"]
                self.assertEqual(
                    (prior["testedSingles"], prior["winningSingles"]), (12, 0)
                )
                self.assertEqual((prior["testedPairs"], prior["winningPairs"]), (66, 0))
            listed = audit.groups["catalog_seen"]
            shared = {p for p in listed if audit.wins(HIDDEN, (p,))}
            self.assertEqual(shared, known)
            for permission in shared:
                self.assertEqual(
                    audit.names(audit.wins(HIDDEN, (permission,))),
                    ["Gragas", "K'Sante"],
                )
                self.assertEqual(audit.evidence[permission]["starts"], 0)

            failure = audit.probe(HIDDEN, "Jax", (QIYANA,))
            self.assertFalse(failure["passes"])
            self.assertEqual(failure["fourth"], "Gragas")
            galio = next(
                row
                for row in failure["testedPlans"]
                if row["pair"] == ("Galio", "Qiyana") and row["mode"] == "river"
            )
            self.assertEqual(
                galio["worlds"]["Gragas"]["failures"], {"K'Sante": ["river"]}
            )
            self.assertFalse(galio["worlds"]["Kennen"]["failures"])

    def test_shortest_cards_replay_against_independent_role_assignments(self):
        for rule, audit in self.audits.items():
            for grant in (QIYANA, DIANA):
                for ban in audit.names(audit.wins(HIDDEN, (grant,))):
                    with self.subTest(rule=rule, grant=grant, ban=ban):
                        report = audit.menu(ban, (grant,))
                        self.assertEqual(
                            (report["minimum"], report["alternatives"]), (1, 2)
                        )
                        self.assertEqual(report["fourths"], 19)
                        self.assertEqual(
                            report["checked"], 340 if ban == "Gragas" else 354
                        )
                        chosen = report["cards"][0]
                        self.assertEqual(set(chosen["pair"]), {"Galio", grant[1]})
                        self.assertEqual(
                            chosen["assignment"]["mapping"]["Top"], "Twisted Fate"
                        )
                        alternate = report["otherSingletons"][0]
                        self.assertEqual(set(alternate["pair"]), {"Malphite", grant[1]})
                        self.assertEqual(
                            alternate["assignment"]["mapping"]["Mid"], "Twisted Fate"
                        )
                        for card in (chosen, alternate):
                            self.assertEqual(card["assignment"]["mode"], "river")
                            own = [*audit.own, *card["pair"]]
                            pool = expanded(audit.pool, (grant,))
                            self.assertIn(
                                card["assignment"]["mapping"],
                                list(assignments(own, pool)),
                            )
                            self.assertGreaterEqual(
                                len(credit(own, audit.state["tags"], "start")), 2
                            )
                            self.assertTrue(credit(own, audit.state["tags"], "zone"))
                            self.check_every_last(audit, ban, card, own)

    def check_every_last(self, audit, ban, card, own):
        tags = audit.state["tags"]
        free = set(audit.bans) - {ban}
        expected = {}
        for world, (permission, _) in OPTIONS.items():
            pool = expanded(audit.state["pools"]["S"], (permission,))
            playable = free & set().union(*pool.values())
            for a, b in combinations(sorted(playable), 2):
                liquid = [*audit.opponent, a, b]
                if not any(assignments(liquid, pool)):
                    continue
                for fourth, last in ((a, b), (b, a)):
                    legal = expected.setdefault(fourth, {}).setdefault(world, [])
                    self.assertNotIn(fourth, card["pair"])
                    if last in card["pair"]:
                        continue
                    legal.append(last)
                    game = [
                        *audit.state["games"][-1],
                        FIRST,
                        ban,
                        fourth,
                        *card["pair"],
                        last,
                    ]
                    validate(audit.state["games"][:-1] + [game])
                    self.assertTrue(
                        len(credit(own, tags, "start"))
                        > len(credit(liquid, tags, "reset"))
                        or len(credit(own, tags, "reach"))
                        > len(credit(liquid, tags, "anchor"))
                    )
        self.assertTrue(
            all(lasts for checks in expected.values() for lasts in checks.values())
        )
        self.assertEqual(
            card["use"],
            {
                f: {w: sorted(ls) for w, ls in checks.items()}
                for f, checks in expected.items()
            },
        )
