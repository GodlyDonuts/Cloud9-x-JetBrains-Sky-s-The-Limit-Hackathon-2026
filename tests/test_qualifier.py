from copy import deepcopy
from unittest import TestCase

from metis.clubs import window
from metis.draft import validate
from metis.qualifier import Study, api, earlier_games, extend_pool
from metis.wave import threats

DECISIVE = "LOLTMNT02_391510"


class QualifierTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study = Study()
        cls.result = api()

    def test_scope_and_observed_roles(self):
        result = self.result
        self.assertEqual(result["lcsGames"], {"F": 43, "S": 45})
        self.assertEqual(
            {k: len(rows) for k, rows in result["history"].items()}, {"F": 20, "S": 12}
        )
        self.assertEqual(
            (len(result["observedPrefix"]), len(result["locked"])), (14, 20)
        )
        self.assertEqual(result["evidenceThrough"], "2026-06-12T18:00:00")
        for k, rows in result["history"].items():
            for row in rows:
                self.assertLess(row["at"], result["cutoff"])
                self.assertEqual(
                    {r: v[0] for r, v in row["roles"].items()}, result["lineup"][k]
                )
        game = self.study.rows["S"][DECISIVE]
        self.assertEqual(
            (game["at"][:10], game["game"], game["opponent"]),
            ("2026-04-28", 3, "FlyQuest"),
        )
        self.assertEqual(game["roles"]["Jungle"], ["Josedeodo", "Maokai"])

    def test_no_outcome_input_and_boundary(self):
        raw = next(g for g in window()["games"] if g["ref"] == DECISIVE)
        no_outcomes = deepcopy(raw)
        for team in no_outcomes["sides"]:
            del team["won"]
        state = self.study.state
        self.assertEqual(
            earlier_games(state, [raw]), earlier_games(state, [no_outcomes])
        )
        no_outcomes["at"] = "2026-06-12 18:00:00"
        self.assertIn(DECISIVE, earlier_games(state, [no_outcomes])["S"])
        no_outcomes["at"] = "2026-06-12 18:00:01"
        self.assertFalse(earlier_games(state, [no_outcomes])["S"])
        no_outcomes["at"] = raw["at"]
        team = next(s for s in no_outcomes["sides"] if s["team"] == "Team Liquid")
        team["roles"][0], team["roles"][1] = team["roles"][1], team["roles"][0]
        self.assertFalse(earlier_games(state, [no_outcomes])["S"])

    def test_role_gates_and_unique_impact(self):
        for seat in "FS":
            self.assertEqual(
                extend_pool(self.study.state, seat, ()), self.study.state["pools"][seat]
            )
        self.assertNotIn(
            "Qiyana",
            extend_pool(self.study.state, "F", self.study.rows["F"].values())["Jungle"],
        )
        liquid = self.result["addedRoles"]["S"]
        self.assertEqual(
            {(a["role"], a["champion"]) for a in liquid},
            {
                ("Jungle", "Maokai"),
                ("Mid", "Jayce"),
                ("Mid", "Sylas"),
                ("Bot", "Senna"),
            },
        )
        omissions = self.result["omissions"]
        self.assertEqual(len(omissions), 30)
        self.assertEqual(sum(set(o["removed"]) == {"F", "S"} for o in omissions), 2)
        affected = [o for o in omissions if o["changes"]]
        self.assertEqual([o["ref"] for o in affected], [DECISIVE])
        self.assertEqual(
            affected[0]["changes"]["both-qiyana"]["addedWinningCount"], 135
        )
        self.assertEqual(affected[0]["changes"]["both"]["winningCount"], 0)
        self.assertEqual(self.result["minimalEnemy"], [DECISIVE])
        self.assertTrue(self.result["remainingSameMenus"])

    def test_unique_ban_and_rehearsal(self):
        s = self.result["scenarios"]
        self.assertEqual(self.result["testedBans"], 137)
        self.assertEqual(s["lcs"]["winningBans"], [])
        self.assertEqual(s["both"]["winningBans"], [])
        self.assertEqual(s["lcs-qiyana"]["winningCount"], 136)
        self.assertNotIn("Qiyana", s["lcs-qiyana"]["winningBans"])
        self.assertEqual(s["cloud9-qiyana"], s["lcs-qiyana"])
        self.assertEqual(s["both-qiyana"], s["liquid-qiyana"])
        self.assertEqual(s["both-qiyana"]["winningBans"], ["Maokai"])
        self.assertEqual(s["both-qiyana"]["orderedFinishes"], 198)
        self.assertEqual(
            {tuple(r["pair"]) for r in self.result["survivingPlans"]},
            {("Malphite", "Qiyana"), ("Galio", "Qiyana")},
        )
        for route in self.result["survivingPlans"]:
            self.assertEqual(len(route["answers"]), 19)

    def test_literal_turn_order_for_every_ban(self):
        for scenario in (
            "lcs",
            "lcs-qiyana",
            "both",
            "both-qiyana",
            "gragas-qiyana",
            "poppy-qiyana",
        ):
            p = self.study.scenario(scenario)
            for ban in p.bans:
                literal = {}
                for fourth, menu in p.menu.items():
                    unbanned = menu.keys() - {ban}
                    if fourth == ban or not unbanned:
                        continue
                    answers = 0
                    for route in p.routes:
                        if {ban, fourth}.intersection(route.pair):
                            continue
                        lasts = unbanned - set(route.pair)
                        if lasts and all(
                            not threats(route, menu[last][0], False) for last in lasts
                        ):
                            answers += 1
                    literal[fourth] = answers
                self.assertEqual(p.counts(ban), literal, (scenario, ban))
                self.assertEqual(ban in p.wins, bool(literal) and all(literal.values()))

    def test_specific_counters_and_legal_endings(self):
        for scenario, ban, fourth, counter in (
            ("both-qiyana", "Gragas", "Maokai", [["Jax", "K'Sante"]]),
            ("both-qiyana", "K'Sante", "Gragas", [["Maokai"]]),
            (
                "gragas-qiyana",
                "Maokai",
                "Gragas",
                [["Jax", "K'Sante"], ["K'Sante", "Naafiri"], ["K'Sante", "Skarner"]],
            ),
            (
                "poppy-qiyana",
                "Maokai",
                "Gragas",
                [
                    ["Naafiri", "Poppy"],
                    ["Poppy", "Sejuani"],
                    ["Poppy", "Skarner"],
                    ["Poppy", "Vi"],
                    ["Poppy", "Wukong"],
                ],
            ),
        ):
            detail = api(dict(scenario=scenario, ban=ban, fourth=fourth))
            self.assertTrue(detail["completePairs"])
            self.assertEqual(detail["counterMenus"], counter)
            self.assertFalse(any(r["holds"] for r in detail["routes"]))
            for route in detail["routes"]:
                for last in route["lasts"]:
                    draft = self.study.state["games"]
                    validate(
                        draft[:-1]
                        + [draft[-1] + ["Annie", ban, fourth, *route["pair"], last]]
                    )
        for scenario in ("gragas-qiyana", "poppy-qiyana"):
            self.assertEqual(self.result["scenarios"][scenario]["winningBans"], [])
