from collections import Counter
from itertools import combinations
import json
import os
import unittest

from metis.catalog import TAGS
from metis.draft import snapshot, validate
from metis.lab import DEFAULT
from metis.relay import GOALS, VARIANTS, Rules, Exercise, exercise
from metis.relay_book import BANS, practice
from metis.relay_graph import opening, pivots, minimum_covers
from metis.relay_study import load, pack, rebuild, report, OUTPUT
from metis.relay_view import api, score
from metis.server import api as endpoint


class RelayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results = load()

    def test_independent_eligibility_and_denominators(self):
        study = exercise()
        self.assertEqual((len(study.free), len(study.locked)), (142, 20))
        self.assertEqual(study.prefix, snapshot(DEFAULT)[-1][:10])
        self.assertNotIn("Locke", study.free)
        self.assertNotIn("Ryze", study.openers)
        self.assertEqual(len(study.openers), 27)
        self.assertEqual(len(study.replies), 24)
        self.assertEqual(set(study.openers), set(self.results["full"]))
        self.assertEqual(sum(len(study.thirds(n)) for n in study.openers), 634)
        for key in ("full", "zyra", "flex"):
            comparisons = self.results[key]
            self.assertEqual(
                [c for c, d in comparisons.items() if d["both"]], ["Taliyah"]
            )
            for c, d in comparisons.items():
                self.assertNotIn(c, d["replies"])
                self.assertTrue(set(d["both"]) <= set(d["river"]) & set(d["side"]))
                self.assertTrue(set(d["river"]) | set(d["side"]) <= set(d["either"]))
                self.assertEqual(d["same"], [])
        for values in study.openers["Twisted Fate"].values():
            self.assertTrue(all(seat["Top"] == "Twisted Fate" for seat in values))
        self.assertEqual(self.results["tf"]["Twisted Fate"]["both"], [])
        self.assertEqual(len(self.results["tf-zyra"]["Twisted Fate"]["both"]), 9)

    def test_replay_the_hard_cases_and_fair_controls(self):
        scenarios = {
            "full": (10, 24),
            "senior": (7, 24),
            "one": (6, 43),
            "three": (0, 18),
            "xin": (9, 24),
            "shove": (0, 24),
            "split": (0, 24),
            "fresh": (31, 35),
            "archive": (30, 46),
            "flex": (17, 25),
            "early": (21, 24),
            "zyra": (24, 24),
            "jungle": (23, 25),
            "top": (23, 25),
            "galio": (19, 25),
        }
        for key, (good, total) in scenarios.items():
            row = self.results[key]["Taliyah"]
            self.assertEqual(
                (len(row["both"]), len(row["replies"])), (good, total), key
            )
        for case, third in (
            ("full", "Xin Zhao"),
            ("full", "Ezreal"),
            ("early", "Ezreal"),
            ("top", "Xin Zhao"),
            ("zyra", "Ezreal"),
            ("shove", "Xin Zhao"),
            ("xin", "Xin Zhao"),
        ):
            live = exercise(VARIANTS[case]).branch("Taliyah", third).guarantees()
            row = self.results[case]["Taliyah"]
            self.assertEqual(live, {k: third in row[k] for k in GOALS})
        self.assertNotIn("start", TAGS["Xin Zhao"])
        self.assertIn("reset", TAGS["Taliyah"])

    def test_actual_intervention_search(self):
        changed = report()["early"]
        self.assertEqual(len(changed), 141)
        self.assertEqual(
            {n for n, row in changed.items() if row["guarantee"]},
            {"Gragas", "Maokai", "K'Sante"},
        )
        self.assertEqual(
            [n for n, row in changed.items() if row["after"] is None], ["Ambessa"]
        )
        self.assertEqual(changed["Akali"]["after"], [])
        self.assertEqual(changed["Maokai"]["after"], ["Poppy"])
        self.assertEqual(changed["Poppy"]["after"], ["Gragas", "K'Sante", "Maokai"])
        mids = pivots()
        self.assertEqual(mids, report()["pivots"])
        self.assertIsNone(mids["Taliyah"])
        self.assertEqual(
            {n for n, row in mids.items() if row and not row["guarantee"]},
            {"Annie", "Galio", "Azir"},
        )

    def test_wheel_is_a_lower_bound(self):
        boards = opening()
        full = boards["flex"]
        self.assertEqual((len(full["edges"]), len(full["pairs"])), (8, 14))
        self.assertEqual(
            Counter(c for e in full["edges"] for c in e),
            {"Poppy": 4, "Maokai": 3, "Xin Zhao": 3, "K'Sante": 3, "Gragas": 3},
        )
        self.assertEqual(full["first"], [])
        self.assertEqual(
            full["covers"],
            [("Gragas", "K'Sante", "Poppy"), ("Maokai", "Poppy", "Xin Zhao")],
        )
        self.assertEqual(boards["jungle"]["first"], ["Gragas", "K'Sante"])
        self.assertEqual(boards["top"]["first"], ["Maokai", "Xin Zhao"])
        self.assertEqual(boards["early"]["first"], ["Poppy"])
        self.assertEqual(boards["early"]["reply"]["Xin Zhao"], ["Poppy"])
        self.assertEqual(minimum_covers([]), [()])
        # Verify all 14 river pairs fail against each edge, whichever
        # enemy champion is shown first. No response can steal the last.
        branch = exercise(VARIANTS["flex"]).branch("Taliyah", "Ezreal")
        gone = branch.mask_of(full["removed"])
        for left, right in full["edges"]:
            for first, last in ((left, right), (right, left)):
                options = [
                    t for t in branch.answers(gone, first) if t.route.mode == "river"
                ]
                self.assertEqual(len(options), 14)
                self.assertTrue(all(t.losses & branch.codes[last] for t in options))
        for two in combinations(full["bans"], 2):
            self.assertTrue(any(set(two).isdisjoint(e) for e in full["edges"]))

    def test_the_order_matters_even_with_a_graph_cover(self):
        b = exercise(VARIANTS["early"]).branch("Taliyah", "Ezreal")
        p = b.policy()
        self.assertEqual(p.options(["Ambessa"]), ["Poppy"])
        self.assertEqual(p.options(["Ambessa", "Poppy", "Kennen"]), ["Xin Zhao"])
        self.assertEqual(p.options(["Ambessa", "Xin Zhao", "Kennen"]), ["Poppy"])
        self.assertEqual(p.options(["Ambessa", "Xin Zhao", "Zyra"]), [])
        keep = p.options(["Ambessa", "Poppy", "Zyra"])
        self.assertEqual(len(keep), 135)
        self.assertNotIn("Xin Zhao", keep)
        self.assertNotIn("Kennen", keep)

    def test_bit_parallel_bans_match_literal_enumeration(self):
        for key, third, triple in (
            ("early", "Ezreal", ["Ambessa", "Poppy", "Kennen"]),
            ("early", "Ezreal", ["Ambessa", "Poppy", "Zyra"]),
            ("full", "Xin Zhao", ["Akshan", "Sejuani", "Annie"]),
            ("full", "Ezreal", ["Poppy", "Gnar", "Xin Zhao"]),
            ("flex", "Ezreal", ["Kennen", "Poppy", "Gnar"]),
        ):
            b = exercise(VARIANTS[key]).branch("Taliyah", third)
            winning = {goal: [] for goal in GOALS}
            for last in b.free:
                if last in triple:
                    continue
                mask = b.mask_of(triple + [last])
                outcomes = [score(b.answers(mask, n)) for n in b.fourths(mask)]
                for goal in GOALS:
                    if outcomes and all(row[goal] for row in outcomes):
                        winning[goal].append(last)
            for goal in GOALS:
                self.assertEqual(
                    b.policy(goal).options(triple), winning[goal], (key, triple, goal)
                )

    def test_no_free_win_for_running_out_of_players(self):
        d = api(
            dict(
                case="three", third="Xin Zhao", bans=["Ezreal", "Gnar", "Corki", "Gwen"]
            )
        )
        self.assertIsNone(d["fourth"])
        self.assertEqual(d["fourths"], {})
        self.assertFalse(d["path"][-1]["keeps"])
        self.assertEqual((d["trials"], d["enemies"]), ([], {}))

    def test_drill_is_a_lineup_book_and_not_a_claim_of_execution(self):
        book = practice()
        self.assertEqual((book["cells"], book["lineups"]), (36, 70))
        for goal, choices in book["menus"].items():
            self.assertEqual([d["covered"] for d in choices], [34, 35, 36])
            self.assertEqual([d["tested"] for d in choices], [70, 2415, 54740])
            self.assertEqual([d["tied"] for d in choices], [1, 31, 270])
            self.assertEqual(choices[0]["cards"][0]["mapping"]["Top"], "Jax")
            self.assertEqual(
                choices[1]["remaining"],
                [("Jax", "side" if goal == "river" else "river")],
            )
            self.assertEqual(
                {c["mapping"]["Top"] for c in choices[2]["cards"]},
                {"Gnar", "Jax", "K'Sante"},
            )
            self.assertEqual(
                {c["mapping"]["Jungle"] for c in choices[2]["cards"]}, {"Zyra"}
            )
        b = exercise(VARIANTS["early"]).branch("Taliyah", "Ezreal")
        mask = b.mask_of(BANS)
        self.assertEqual(
            [f for f in b.fourths(mask) if not score(b.answers(mask, f))["same"]],
            ["Jax"],
        )
        self.assertTrue(all(score(b.answers(mask, f))["both"] for f in b.fourths(mask)))

    def test_api_replays_are_legal_and_scopes_stay_separate(self):
        meta = endpoint("/api/relay", {})
        self.assertEqual(len(meta["duo"]), 3)
        self.assertEqual(len(meta["graphs"]["flex"]["bans"]), 139)
        self.assertEqual(meta["counts"]["Loki"]["champs"]["Twisted Fate"], [0, 0, 1])
        self.assertEqual(meta["counts"]["Blaber"]["champs"]["Zyra"], [0, 0, 3])
        self.assertEqual(
            len(api(dict(player="Josedeodo", champion="Poppy"))["starts"]), 1
        )
        self.assertEqual(
            len(api(dict(player="Morgan", champion="Poppy"))["earlier"]), 3
        )
        for key in ("early", "flex", "top", "fresh"):
            line = api(dict(case=key))
            self.assertEqual(
                [step["available"] for step in line["path"]],
                list(range(len(line["available"]), len(line["available"]) - 4, -1)),
            )
            previous = snapshot(DEFAULT)[:-1] if key != "fresh" else []
            for trial in line["trials"]:
                self.assertTrue(trial["lasts"])
                for last in trial["lasts"]:
                    game = line["prefix"] + [
                        line["opener"],
                        line["third"],
                        *line["bans"],
                        line["fourth"],
                        *trial["pair"],
                        last,
                    ]
                    self.assertEqual(len(game), 20)
                    validate(previous + [game])
            json.dumps(line)

    def test_reject_contradictory_inputs(self):
        for query in (
            None,
            dict(case=[]),
            dict(case="gravy"),
            dict(goal="best"),
            dict(bans=["Poppy", "Poppy"]),
            dict(bans=["Lulu"]),
            dict(bans=["Ryze"]),
            dict(bans=[[]]),
            dict(player="Somebody", champion="Ahri"),
            dict(fourth="Taliyah"),
            dict(third="Locke"),
            dict(case="early", mid="Taliyah"),
            dict(case="early", mid="Lulu"),
            dict(mid="Annie"),
            dict(loss=True),
        ):
            with self.assertRaises(ValueError, msg=query):
                api(query)
        for setup in (
            Rules(early=(1, "Poppy")),
            Rules(early=(4, "Ryze")),
            Rules(mid="Jax"),
        ):
            with self.assertRaises(ValueError):
                Exercise(setup)

    @unittest.skipUnless(
        os.environ.get("METIS_RELAY_FULL"), "Optional full recomputation"
    )
    def test_rebuild(self):
        self.assertEqual(pack(rebuild(2)), OUTPUT.read_bytes())


if __name__ == "__main__":
    unittest.main()
