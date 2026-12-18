"""Freeze the closing-book inputs and independently check the two objectives."""

from itertools import combinations
from random import Random
from unittest import TestCase
from unittest.mock import patch

from metis import hinge, wave
from metis.catalog import CHAMPIONS
from metis.draft import REPLAYS, validate
from metis.lab import DEFAULT
from metis.partners import DRAFTS


class HingeTests(TestCase):
    def test_book_with_no_new_pair_takes_two_cards(self):
        result = hinge.api({"first": "Jayce", "second": "Xin Zhao"})
        self.assertEqual(len(result["legal"]["first"]), 138)
        self.assertEqual(len(result["legal"]["second"]), 137)
        self.assertEqual(sum(r["count"] for r in result["incoming"]), 138)
        self.assertEqual(sum(r["count"] for r in result["final"]), 137)
        self.assertEqual(
            [r["name"] for r in result["final"] if r["playedPlanCount"]], ["Xin Zhao"]
        )
        row = result["row"]
        self.assertEqual((row["fourths"], row["gaps"], row["playedGaps"]), (17, [], []))
        book = row["playedBook"]
        self.assertEqual((book["plans"], book["newPairs"]), (2, 0))
        self.assertEqual(row["book"], book)
        self.assertEqual(
            (row["minimumBook"]["plans"], row["minimumBook"]["newPairs"]), (1, 1)
        )
        self.assertEqual(
            {c["pair"] for c in book["cards"]}, {("Annie", "Vi"), ("Annie", "Wukong")}
        )
        x = wave.load(DEFAULT, "sequential")
        covered = set()
        for card in book["cards"]:
            self.assertEqual(len(card["covers"]), 16)
            self.assertEqual((card["mode"], card["roles"]["Mid"]), ("river", "Annie"))
            self.assertEqual(result["players"]["F"]["Mid"], "APA")
            self.assertEqual(result["players"]["F"]["Jungle"], "Blaber")
            role_pair = card["roles"]
            past = [
                g
                for g in x.s["scouts"]["F"]["games"]
                if all(
                    g.get("players", {}).get(r, [])[:2]
                    == [result["players"]["F"][r], c]
                    for r, c in role_pair.items()
                )
            ]
            self.assertEqual(len(card["earlier"]), len(past))
            self.assertTrue(past)
            for game, e in zip(past, card["earlier"]):
                self.assertLess(e["at"][:10], result["cutoff"])
                self.assertEqual(e["ref"], game["reference"])
                draft = DRAFTS[game["series"], game["game"]]
                self.assertEqual(
                    e["turns"], {c: draft.index(c) + 1 for c in card["pair"]}
                )
            for witness in card["covers"]:
                fourth = witness["fourth"]
                covered.add(fourth)
                legal = {
                    b
                    for a, b in x.enemy
                    if a == fourth and b not in {"Jayce", "Xin Zhao", *card["pair"]}
                }
                self.assertTrue(legal)
                self.assertEqual(set(witness["lasts"]), legal)
                for last in legal:
                    validate(
                        x.s["games"][:-1]
                        + [
                            x.prefix
                            + ["Jayce", "Xin Zhao", fourth, *card["pair"], last]
                        ]
                    )
        self.assertEqual(covered, {r["fourth"] for r in row["replies"]})

    def test_same_champions_with_a_different_player_are_novel(self):
        x = wave.Study(key="sequential")
        scout = x.s["scouts"]["F"]
        scout["games"] = [
            {
                **game,
                "players": {**game.get("players", {}), "Mid": ["Substitute", "Annie"]},
            }
            if game.get("players", {}).get("Mid", [])[:2] == ["APA", "Annie"]
            else game
            for game in scout["games"]
        ]
        model = hinge.Hinge(x)
        row = model.row("Jayce", "Xin Zhao")
        self.assertIsNone(row["playedBook"])
        self.assertEqual(row["minNew"], 1)

    def test_played_ban_and_forcing_alternative(self):
        jax = hinge.api({"first": "Jayce", "second": "Jax", "fourth": "Xin Zhao"})
        row = jax["row"]
        self.assertEqual(row["playedGaps"], ["Gragas", "K'Sante", "Xin Zhao"])
        self.assertEqual((row["gaps"], row["minNew"], row["newPlanCount"]), ([], 1, 2))
        self.assertIsNone(row["playedBook"])
        reply = next(r for r in row["replies"] if r["fourth"] == "Xin Zhao")
        counter = next(
            r for r in reply["playedObstructions"] if r["reason"] == "countered"
        )
        self.assertEqual(counter["last"], "Gragas")
        answer = next(r for r in jax["line"]["answers"] if r["pair"] == counter["pair"])
        self.assertTrue(any(a["earlier"] for a in answer["assignments"]))
        self.assertEqual(
            next(t["reasons"] for t in answer["trials"] if t["last"] == "Gragas"),
            ["exit"],
        )

        annie = hinge.api({"first": "Annie", "second": "Gragas", "fourth": "Wukong"})
        self.assertEqual(
            [r["name"] for r in annie["final"] if r["minPlans"]], ["Gragas"]
        )
        self.assertEqual(annie["row"]["minNew"], 1)
        passing = [r for r in annie["line"]["answers"] if r["works"]]
        self.assertTrue(passing)
        for r in passing:
            self.assertIn("Xin Zhao", r["pair"])
            self.assertTrue(all(not a["earlier"] for a in r["assignments"]))
        baseline = hinge.api(
            {"first": "Annie", "second": "Gragas", "variant": "default"}
        )
        self.assertEqual(baseline["row"]["gaps"], ["Wukong"])

    def test_expands_literal_neutrals_without_using_one_twice(self):
        result = hinge.api({"first": "Other", "second": "Other"})
        row = result["row"]
        self.assertNotEqual(row["first"], row["second"])
        self.assertEqual(sum(r["count"] for r in result["final"]), 137)
        literal = hinge.api({"first": row["first"], "second": row["second"]})
        self.assertEqual(literal["row"], row)
        switched = hinge.api({"first": "Other", "second": row["first"]})
        self.assertNotEqual(switched["row"]["first"], switched["row"]["second"])
        x = wave.load(DEFAULT, "sequential")
        self.assertEqual(
            set(result["legal"]["first"]), set(CHAMPIONS) - {"Locke"} - x.locked
        )
        for bad in [
            {"first": "Locke"},
            {"first": "Jayce", "second": "Locke"},
            {"first": "Gnar"},
            {"first": "Jayce", "second": "Jayce"},
            {"first": row["first"], "second": row["first"]},
            {"second": "Jayce"},
            {"fourth": "Ambessa"},
            {"first": ["Jayce"]},
            {"variant": "unknown"},
            {"first": "Jayce", "second": "Jax", "fourth": "Jax"},
        ]:
            with self.subTest(bad), self.assertRaises(ValueError):
                hinge.api(bad)

    def test_variants_keep_wave_coverage_and_expose_tf_top_evidence(self):
        for variant in wave.VARIANTS:
            with self.subTest(variant):
                result = hinge.api({"first": "Jayce", "variant": variant})
                x = wave.load(DEFAULT, variant)
                first = "Jayce" if "Jayce" in x.codes else wave.OTHER
                self.assertEqual(
                    {r["name"]: set(r["gaps"]) for r in result["final"]},
                    x.matrix[first],
                )
                tf_top = next(
                    r
                    for r in result["visibleRoles"]["F"]["Twisted Fate"]
                    if r["role"] == "Top"
                )
                self.assertEqual(tf_top["starts"], 1)
                self.assertEqual(tf_top["eligible"], variant != "player_two")
                if variant == "player_two":
                    self.assertFalse(any(r["playedPlanCount"] for r in result["final"]))

    def test_future_turns_and_same_series_cannot_enter_evidence(self):
        body = {"first": "Jayce", "second": "Xin Zhao", "fourth": "Vi"}
        baseline = hinge.api(body)
        with patch.dict(REPLAYS[DEFAULT], actions=baseline["prefix"] + ["invalid"] * 6):
            with patch.object(
                hinge, "cached", lambda i, v: hinge.Hinge(wave.Study(i, v))
            ):
                self.assertEqual(hinge.api(body), baseline)

    def test_solver_matches_exhaustive_search_with_shared_new_pairs(self):
        rng = Random(153)
        scenarios = [
            [(0, 0b0011, 1), (1, 0b1100, 1), (2, 0b1111, 2)],
            [(0, 0b0011, 1), (1, 0b1100, 1), (2, 0b0101, 2), (3, 0b1010, 4)],
            [(0, 0b0111, 0), (1, 0b0011, 1), (2, 0b1000, 2)],
        ]
        scenarios.extend(
            [(i, rng.randrange(1, 16), rng.choice([0, 0, 1, 2, 4])) for i in range(n)]
            for n in range(1, 9)
            for _ in range(5)
        )
        for options in scenarios:
            with self.subTest(options):
                covers = []
                for count in range(1, len(options) + 1):
                    for choice in combinations(options, count):
                        coverage = 0
                        for _, mask, _ in choice:
                            coverage |= mask
                        if coverage == 15:
                            covers.append(
                                (
                                    count,
                                    len({new for _, _, new in choice} - {0}),
                                    tuple(i for i, _, _ in choice),
                                )
                            )
                minimum, book = hinge.exact_books(options, 15)
                self.assertEqual(minimum, min(covers)[2] if covers else None)
                self.assertEqual(
                    book,
                    min(covers, key=lambda r: (r[1], r[0], r[2]))[2]
                    if covers
                    else None,
                )
