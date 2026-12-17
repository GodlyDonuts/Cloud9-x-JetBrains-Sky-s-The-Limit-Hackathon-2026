"""Walk both seats, inspect practice witnesses and test the prospective cutoff."""

from itertools import combinations
from random import Random
from unittest import TestCase

from metis.coverage import practice_menu
from metis.draft import ARCHIVE, cases, picks, second_cases, snapshot
from metis.lab import context, decision, metadata, reveal
from metis.server import api


class Preparation(TestCase):
    def test_opening_filter_matches_both_seats(self):
        found = set(api("/api/openings", {}))
        self.assertEqual(len(found), 17)
        self.assertEqual(len({g["id"] for g in second_cases()} & found), 7)
        self.assertIn(150, found)
        self.assertNotIn(132, found)

    def test_all_public_openings(self):
        menu = cases() + second_cases()
        self.assertEqual((len(cases()), len(second_cases()), len(menu)), (37, 24, 61))
        self.assertEqual(len({g["id"] for g in menu}), len(menu))
        for case in menu:
            i = case["id"]
            state = context({"id": i})
            self.assertTrue(state["historical"])
            self.assertEqual(state["side"], case["side"])
            self.assertEqual(state["first"], ARCHIVE[i]["first"])
            self.assertEqual(state["scouts"]["S"]["team"], case["opponent"])
            self.assertEqual(state["games"], snapshot(i))
            self.assertEqual(reveal({"id": i})["actions"], ARCHIVE[i]["actions"][16:])
            self.assertEqual(len(state["priorSeats"]), case["game"] - 1)
            for j, prior in enumerate(state["priorSeats"]):
                row = next(g for g in menu if g["game"] == j + 1 and g["series"] == case["series"])
                self.assertEqual(prior, {"first": ARCHIVE[row["id"]]["first"], "side": row["side"]})
            for seat in "FS":
                past = state["scouts"][seat]["games"]
                self.assertNotIn(case["series"], {g["series"] for g in past})

    def test_maximum_held_to_series_start(self):
        self.assertEqual(context({"id": 28})["maximum"], "2026-02-08")
        with self.assertRaises(ValueError):
            context({"id": 28, "before": "2026-02-09"})

    def test_new_series_admits_latest_complete_public_history(self):
        for opponent in metadata()["teams"]:
            settings = dict(opponent=opponent, prospective=True, first=opponent)
            state = decision(settings)
            self.assertEqual(state["before"], metadata()["lastCutoff"])
            self.assertEqual(state["maximum"], "2026-09-01")
            self.assertEqual(state["games"], [[]])
            self.assertEqual(state["priorSeats"], [])
            self.assertFalse(state["historical"])
            self.assertEqual(len(state["scouts"]["F"]["games"]), 61)
            self.assertEqual(state["patch"], ARCHIVE[-1]["patch"])
            self.assertEqual(state["first"], opponent)
            self.assertNotIn("result", state)
            with self.assertRaises(ValueError):
                reveal(settings)
            with self.assertRaises(ValueError):
                context({**settings, "before": "2026-09-02"})
        with self.assertRaises(ValueError):
            context({"prospective": "yes"})

    def test_defense_switch_and_replay(self):
        s = api("/api/solve", dict(id=150))
        d = s["defense"]
        self.assertEqual(d["selected"], "Gnar")
        self.assertEqual(s["first"], "LYON")
        self.assertEqual(picks(s["games"][-1], "S"), ["Cassiopeia", "Ezreal", "Rakan"])
        req = dict(id=150, fourth="Gnar", pair=["K'Sante", "Aatrox"])
        r = api("/api/answer", req)
        self.assertEqual((r["hidden"], r["informed"], r["answers"]), (3, 2, 6))
        self.assertEqual(r["replay"][:16], s["games"][-1])
        self.assertEqual(r["replay"][16], "Gnar")
        self.assertEqual(set(r["replay"][17:19]), set(req["pair"]))
        self.assertNotIn("defense", decision(dict(id=150, games=s["games"][:-1] + [r["replay"]])))
        self.assertEqual(decision(dict(id=150, fourth="Gwen"))["defense"]["selected"], "Gwen")
        for route in ["sensitivity", "stress", "intervention"]:
            with self.assertRaises(ValueError):
                api("/api/" + route, dict(id=150, target=3))

    def test_defense_holdout_isolation(self):
        opening = decision(dict(id=150))
        original = ARCHIVE[150]["actions"]
        try:
            ARCHIVE[150]["actions"] = original[:16] + original[16:][::-1]
            self.assertEqual(opening, decision(dict(id=150)))
        finally:
            ARCHIVE[150]["actions"] = original


class PracticeMenu(TestCase):
    def test_known_pressure_points(self):
        d = decision(dict(id=150))["defense"]
        ladder = d["practice"]
        self.assertEqual([r["covered"] for r in ladder], [41, 45, 46, 46, 46, 46])
        self.assertEqual(ladder[1]["miss"], ("Malphite", "Vi"))
        self.assertEqual(ladder[-1]["menu"], ["Ambessa", "Xin Zhao", "Sejuani"])
        for step in ladder:
            for drill in step["drills"]:
                r = next(x for x in d["replies"] if x["pair"] == drill["pair"])
                self.assertEqual(set(r["optimalLast"]).intersection(step["menu"]), {drill["champion"]})

    def test_matches_exhaustive_search(self):
        rng = Random(417)
        for _ in range(120):
            names = list("ABCDEFGH")
            counts = {c: rng.randrange(10) for c in names}
            rows = [
                dict(
                    hidden=rng.randrange(6),
                    ambiguity=0,
                    pair=(str(i), "X"),
                    optimalLast=rng.sample(names, rng.randrange(1, 8)),
                )
                for i in range(rng.randrange(1, 25))
            ]
            result = practice_menu(rows + [{"hidden": None}], counts)

            def objective(menu):
                return (
                    -sum(bool(set(menu) & set(r["optimalLast"])) for r in rows),
                    len(menu),
                    -sum(counts[c] for c in menu),
                    tuple(sorted(menu)),
                )

            for step in result:
                possible = (m for k in range(1, step["slots"] + 1) for m in combinations(names, k))
                expected = min(possible, key=objective)
                self.assertEqual(tuple(sorted(step["menu"])), expected)
                self.assertEqual(step["covered"], -objective(expected)[0])
        self.assertEqual(practice_menu([dict(hidden=None)], {}), [])
