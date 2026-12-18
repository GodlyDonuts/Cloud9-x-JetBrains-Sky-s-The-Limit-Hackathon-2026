from collections import defaultdict
from itertools import combinations
from unittest import TestCase
from unittest.mock import patch

from metis.maokai import BANS, WITHDRAW, api, minimum_counters, position
from metis.server import api as endpoint
from metis.wave import threats


class MaokaiTests(TestCase):
    def test_fixed_older_roles(self):
        r = endpoint("/api/maokai", {"mode": "archives"})
        self.assertEqual((r["bans"], r["tested"], r["oldGragas"]), (137, 76, []))
        self.assertEqual(
            [x["champion"] for x in r["winning"]],
            ["Diana", "Qiyana", "Lissandra", "Kennen"],
        )
        self.assertEqual([m["ban"] for m in r["menus"]], list(BANS))
        for m, orders in zip(r["menus"], [180, 194]):
            self.assertEqual(
                (m["alternatives"], m["fourths"], m["minimum"]), (2, 19, 1)
            )
            for row in m["cards"] + m["otherSingletons"]:
                self.assertEqual(row["ordered"], orders)
                self.assertEqual(row["starts"]["Jungle"], 0)
                self.assertEqual(row["assignment"]["mapping"]["Jungle"], "Qiyana")

    def test_fixed_fork_and_visible_counter(self):
        data = api({})
        self.assertEqual(len(data["grants"]), 61)
        self.assertEqual(
            (data["rolePairs"], len(data["counts"]), data["orders"]), (362, 38, 712)
        )
        self.assertEqual(
            (data["pairs"], len(data["trials"]), len(data["unplayable"])), (78, 32, 48)
        )
        self.assertEqual([f for f, v in data["counts"].items() if not v], ["Maokai"])
        self.assertEqual(data["needsQiyana"], ["Wukong"])
        self.assertEqual(data["certificates"][0]["proofs"], [["Jax", "K'Sante"]])
        losses = defaultdict(list)
        for row in data["trials"]:
            losses[row["pair"]].append(set(row["lost"]))
        self.assertEqual(losses["Ambessa", "Xin Zhao"], [{"Jax"}])
        for top in ("Malphite", "Galio"):
            self.assertEqual(losses[top, "Qiyana"], [{"K'Sante"}])
        # The plan can stay secret. The same TL last has to stop them all.
        for pair in [*losses, *data["unplayable"]]:
            self.assertTrue(
                {"Jax", "K'Sante"}.difference(pair).intersection(*losses[pair])
            )
        for last in data["alternatives"]:
            self.assertFalse(
                all(
                    last not in p and all(last in v for v in sets)
                    for p, sets in losses.items()
                )
            )
        switch = api({"ban": "K'Sante"})
        self.assertEqual(switch["certificates"][0]["proofs"], [["Gragas"]])
        self.assertEqual(
            [n for n, v in switch["counts"].items() if not v], ["Gragas", "Maokai"]
        )

    def test_disjoint_plans_or_no_last_do_not_certify_a_counter(self):
        allowed = {"A", "B"}
        self.assertEqual(minimum_counters(allowed, [(allowed, [{"A"}, {"B"}])]), [])
        self.assertEqual(minimum_counters(allowed, [(set(), [])]), [])
        self.assertEqual(
            minimum_counters(allowed, [(allowed, [{"A"}]), (allowed, [{"B"}])]),
            [["A", "B"]],
        )

    def test_rehearsal_literal_minimum(self):
        for ban in BANS:
            for veto in WITHDRAW:
                study = position(ban, veto)
                r = study.rehearsal()
                goal = {k for k, v in study.cover.items() if v}
                self.assertEqual(goal, set(r["use"]))
                for fourth, index in r["use"].items():
                    self.assertIn(index, r["chosen"])
                    choice = study.routes[index]
                    self.assertNotIn(fourth, choice.pair)
                    for lasts in study.partners[fourth].values():
                        legal = lasts.difference(choice.pair)
                        self.assertTrue(legal)
                        for last in legal:
                            self.assertFalse(
                                threats(choice, study.tools[fourth][last], False)
                            )
                # Independent cardinality check with explicit combinations.
                cover = [
                    {k for k in goal if i in study.cover[k]}
                    for i in range(len(study.routes))
                ]
                self.assertFalse(
                    any(
                        set().union(*group) == goal
                        for group in combinations(cover, r["size"] - 1)
                    )
                )
                self.assertEqual(
                    sum(
                        set().union(*group) == goal
                        for group in combinations(cover, r["size"])
                    ),
                    r["options"],
                )

    def test_advance_notice_never_steals_the_announced_pick(self):
        d = api({})
        yes = d["notice"]["answers"]["K'Sante"]
        self.assertEqual(d["notice"]["questions"], ["K'Sante"])
        self.assertEqual(d["notice"]["same"], [])
        self.assertEqual((len(yes["yes"]), len(yes["no"])), (2, 4))
        self.assertEqual(len(d["notice"]["minimumMenu"]), 2)
        self.assertEqual(api({"ban": "K'Sante"})["notice"]["unanswerable"], ["Gragas"])
        for ban in BANS:
            s = position(ban, "none")
            for f, lasts in s.worlds.items():
                n = s.advance_notice(f)
                for key, options in n["answers"].items():
                    for k, targets in (("yes", {key}), ("no", set(lasts) - {key})):
                        expected = [
                            i
                            for i, r in enumerate(s.routes)
                            if targets
                            and not set(r.pair) & (targets | {f})
                            and all(
                                not threats(r, s.tools[f][last], False)
                                for last in targets
                            )
                        ]
                        self.assertEqual(options[k], expected)

    def test_credits_and_scope(self):
        def check(veto):
            return api({"veto": veto})

        jax = check("jax")
        self.assertEqual(
            [r["pair"] for r in jax["trials"] if r["holds"]], [("Ambessa", "Xin Zhao")]
        )
        self.assertEqual(jax["certificates"], [])
        self.assertTrue(all(jax["counts"].values()))
        neeko = check("neeko")
        self.assertEqual(neeko["needsQiyana"], [])
        self.assertEqual(neeko["rehearsal"]["size"], 2)
        self.assertTrue(all(neeko["counts"].values()))
        self.assertEqual(check("wall")["counts"]["Wukong"], 0)
        self.assertEqual(check("xin")["counts"]["Poppy"], 0)
        self.assertEqual(check("none")["counts"]["Maokai"], 0)
        self.assertEqual(api({"fourth": "Qiyana"})["counts"]["Qiyana"], 3)
        for invalid in (
            {"ban": []},
            {"veto": True},
            {"fourth": "Neeko"},
            {"fourth": "Annie"},
            {"last": "Jax"},
            {"mode": "archives", "ban": "Gragas"},
        ):
            with self.assertRaises(ValueError):
                api(invalid)

    def test_no_read_of_later_window(self):
        from metis.maokai import Position

        with patch(
            "metis.liquid_review.observe",
            side_effect=AssertionError("post-cutoff data"),
        ):
            self.assertEqual(len(Position().partners), 38)
