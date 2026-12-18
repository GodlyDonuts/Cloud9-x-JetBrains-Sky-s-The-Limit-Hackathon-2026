import unittest
from collections import Counter
from copy import deepcopy
from datetime import datetime, timedelta

from metis.catalog import CHAMPIONS
from metis.draft import ARCHIVE, PLAYOFFS
from metis.lab import DEFAULT, LAST_CUTOFF, context
from metis.opportunity import report


class OpportunityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prospective = context({"prospective": True})

    def test_both_benches_and_all_phases_against_archive(self):
        # Encode the two benches' decisions separately from the report's phase scan.
        turns = {
            "F": ((0, 2, 4), (6, 9, 10), (13, 15), (17, 18)),
            "S": ((1, 3, 5), (7, 8, 11), (12, 14), (16, 19)),
        }
        picks = tuple(t for phases in turns.values() for phase in (1, 3) for t in phases[phase])
        for bench, team in (("F", "Cloud9"), ("S", "Team Liquid")):
            for phase in range(4):
                with self.subTest(bench=bench, phase=phase):
                    result = report(self.prospective, bench, phase)
                    self.assertEqual(result["team"], team)
                    self.assertEqual(set(result["champions"]), set(CHAMPIONS))
                    ids = [
                        i for i, g in enumerate(ARCHIVE)
                        if team in (g["first"], g["second"])
                    ]
                    ids.sort(key=lambda i: (ARCHIVE[i]["at"], i), reverse=True)
                    self.assertEqual([game["id"] for game in result["games"]], ids)
                    for name, champion in result["champions"].items():
                        counts = Counter()
                        self.assertEqual(len(champion["history"]), len(ids))
                        for i, game in enumerate(result["games"]):
                            row = ARCHIVE[game["id"]]
                            seat = "F" if row["first"] == team else "S"
                            self.assertEqual(game["seat"], seat)
                            mine = turns[seat][phase]
                            self.assertEqual((game["firstTurn"], game["lastTurn"]), (mine[0], mine[-1]))
                            expected = ("available", mine[-1])
                            if name == "Locke" and row["patch"] < "26.13":
                                expected = ("unreleased", None)
                            for older in ARCHIVE:
                                if older["series"] == row["series"] and older["game"] < row["game"]:
                                    for t in picks:
                                        if older["actions"][t] == name:
                                            expected = ("locked", t, older["game"])
                            for t, drafted in enumerate(row["actions"]):
                                if drafted != name:
                                    continue
                                if t in mine:
                                    expected = ("chosen", t)
                                elif t < mine[0]:
                                    expected = ("before", t)
                                elif t < mine[-1]:
                                    expected = ("removed", t)
                            self.assertEqual(champion["history"][i], expected)
                            counts[game["game"], expected[0]] += 1
                        for number, bucket in enumerate(champion["byGame"], 1):
                            self.assertEqual(bucket, {
                                "game": number,
                                "chosen": counts[number, "chosen"],
                                "notChosen": counts[number, "available"],
                                "unreleased": counts[number, "unreleased"],
                                "locked": counts[number, "locked"],
                                "before": counts[number, "before"],
                                "removed": counts[number, "removed"],
                            })

    def test_closing_picks_count_the_consecutive_turns_as_one_pass(self):
        ours = report(self.prospective, "F", 3)
        theirs = report(self.prospective, "S", 3)

        def facts(result):
            index = next(i for i, game in enumerate(result["games"]) if game["id"] == 0)
            return {name: row["history"][index] for name, row in result["champions"].items()}

        c9, tl = facts(ours), facts(theirs)
        self.assertEqual(Counter(status for status, _ in c9.values()), {
            "before": 17, "chosen": 2, "unreleased": 1, "available": len(CHAMPIONS) - 20,
        })
        self.assertEqual(Counter(status for status, _ in tl.values()), {
            "before": 16, "chosen": 2, "removed": 2, "unreleased": 1, "available": len(CHAMPIONS) - 21,
        })
        self.assertEqual(c9["Nami"], ("available", 18))
        self.assertEqual(tl["Bard"], ("removed", 18))

    def test_seat_filter_preserves_cross_midnight_lock_sources(self):
        state = context({"prospective": True, "opponent": "Sentinels", "before": "2026-01-26"})
        result = report(state, "S", 0, "S")
        self.assertEqual([game["id"] for game in result["games"]], [3])
        self.assertEqual(result["champions"]["Azir"]["history"], [("locked", 6, 1)])
        self.assertEqual(result["champions"]["Jayce"]["history"], [("before", 0)])
        # These G2 bans were also G1 bans. They may reset, and lockouts may not.
        self.assertEqual(result["champions"]["Rumble"]["history"], [("chosen", 5)])
        result = report(state, "S", 1, "F")
        self.assertEqual([game["id"] for game in result["games"]], [4, 2])
        self.assertEqual(result["champions"]["Azir"]["history"], [("locked", 6, 1), ("chosen", 6)])
        self.assertEqual(result["champions"]["Vi"]["history"][0], ("locked", 8, 2))

    def test_patch_and_entire_series_cutoffs_match_independent_selection(self):
        for config in (
            {"id": DEFAULT, "patchOnly": True},
            {"id": DEFAULT, "patchOnly": False},
            {"id": len(ARCHIVE), "before": LAST_CUTOFF},
            {"prospective": True, "opponent": "Sentinels", "before": "2026-01-25"},
        ):
            with self.subTest(config=config):
                state = context(config)
                end = datetime.fromisoformat(state["before"]) - timedelta(hours=6)
                eligible = {
                    g["series"] for g in ARCHIVE
                    if all(
                        datetime.fromisoformat(h["at"]) <= end
                        and (not config.get("patchOnly") or h["patch"] == state["patch"])
                        for h in ARCHIVE if h["series"] == g["series"]
                    )
                }
                for bench in ("F", "S"):
                    result = report(state, bench, 2)
                    expected = {
                        i for i, g in enumerate(ARCHIVE)
                        if g["series"] in eligible and result["team"] in (g["first"], g["second"])
                    }
                    self.assertEqual({game["id"] for game in result["games"]}, expected)
                    self.assertFalse({game["series"] for game in result["games"]} &
                                     {game["series"] for game in PLAYOFFS})

    def test_zero_evidence_no_mutation_and_reset_between_series(self):
        empty = report(context({"prospective": True, "before": "2000-01-01"}), "F", 3)
        self.assertEqual(empty["games"], [])
        self.assertEqual(set(empty["champions"]), set(CHAMPIONS))
        self.assertEqual(empty["champions"]["Annie"]["history"], [])
        self.assertEqual(empty["champions"]["Annie"]["byGame"][-1], {
            "game": 5, "chosen": 0, "notChosen": 0, "unreleased": 0, "locked": 0, "before": 0, "removed": 0,
        })

        original = deepcopy(self.prospective)
        result = report(self.prospective, "F", 1)
        self.assertEqual(self.prospective, original)
        self.assertEqual(result, report(self.prospective, "F", 1))
        azir = dict(zip((game["id"] for game in result["games"]),
                        result["champions"]["Azir"]["history"]))
        self.assertEqual(azir[1], ("locked", 6, 1))
        self.assertEqual(azir[9], ("chosen", 6))

    def test_missing_prior_game_and_invalid_filters_raise(self):
        state = context({"prospective": True, "opponent": "Sentinels", "before": "2026-01-26"})
        state["scouts"]["S"]["games"] = state["scouts"]["S"]["games"][1:]
        with self.assertRaisesRegex(ValueError, "missing or duplicate"):
            report(state, "S", 0, "S")
        for filters in (("X", 0, None), ("F", True, None), ("F", 4, None), ("F", 0, "X")):
            with self.subTest(filters=filters), self.assertRaises(ValueError):
                report(self.prospective, *filters)
