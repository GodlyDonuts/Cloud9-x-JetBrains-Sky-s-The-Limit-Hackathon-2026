import unittest
from unittest.mock import patch

from metis.draft import REPLAYS, snapshot, validate
from metis.lab import context
from metis.role_concealment import CONTROLS, audit, compare, explore, solve, summarize


class InformationTests(unittest.TestCase):
    def test_distinct_answers_and_shared_first_pick(self):
        roles = {"Top": ["T1", "T2"], "Jungle": ["J1", "J2"]}
        ab, ac, bc = ("A", "B"), ("A", "C"), ("B", "C")
        routed = {ab: [0], ac: [1], bc: []}
        passes = {(ab, "T1"): {0}, (ab, "T2"): {0}, (ac, "J1"): {1}, (ac, "J2"): {1}}
        report = compare(roles, routed, passes)
        self.assertTrue(report["concealment"])
        self.assertTrue(report["concealmentWithoutDenial"])
        self.assertEqual(report["firstChoicesBeforeReveal"], ["A"])
        self.assertEqual(report["opposingPairs"], 3)
        self.assertEqual(report["scorablePairs"], 2)
        self.assertEqual(report["fixedAnswers"]["Top"][0]["pair"], ab)
        self.assertEqual(report["fixedAnswers"]["Jungle"][0]["pair"], ac)
        self.assertEqual(
            dict((w["pair"], w["replies"]) for w in report["witnesses"])[ab],
            [("Jungle", "J1"), ("Jungle", "J2")],
        )

    def test_opponent_adapting_jobs_refutes_strong_certificate(self):
        roles = {"Top": ["T"], "Jungle": ["J"]}
        ab, cd = ("A", "B"), ("C", "D")
        routed = {ab: [0, 1], cd: [2]}
        passes = {(ab, "T"): {0}, (ab, "J"): {1}, (cd, "J"): {2}}
        report = compare(roles, routed, passes)
        self.assertTrue(report["fixedPlanConcealment"])
        self.assertFalse(report["concealment"])
        self.assertEqual(report["adaptiveCommonAnswers"], [ab])
        self.assertEqual(report["firstChoicesBeforeReveal"], ["A", "B"])

    def test_role_exhaustion_and_empty_menu_never_pass(self):
        roles = {"Top": ["T"], "Jungle": ["J"]}
        at, ab, cd = ("A", "T"), ("A", "B"), ("C", "D")
        passes = {(ab, "T"): {0}, (cd, "J"): {1}}
        self.assertFalse(compare(roles, {}, {})["eligible"])
        denied = compare(roles, {ab: [0], cd: [1], at: [2]}, passes)
        self.assertEqual(denied["emptyRoles"], 1)
        self.assertFalse(denied["concealment"])

    def test_partial_denial_is_explicit(self):
        roles = {"Top": ["A", "T"], "Jungle": ["J"]}
        ab, cd = ("A", "B"), ("C", "D")
        report = compare(roles, {ab: [0], cd: [1]}, {(ab, "T"): {0}, (cd, "J"): {1}})
        self.assertTrue(report["concealment"])
        self.assertFalse(report["concealmentWithoutDenial"])
        self.assertEqual(report["fixedAnswers"]["Top"][0]["legalLasts"], ["T"])


class ArchiveTests(unittest.TestCase):
    def test_controls_are_null_on_the_public_scope(self):
        for control in CONTROLS:
            with self.subTest(control=control):
                result = summarize(audit(control))
                self.assertEqual((result["windows"], result["series"]), (35, 23))
                self.assertEqual(
                    (result["flexFourths"], result["flexWithOpponent"]), (4, 2)
                )
                self.assertEqual(result["eligible"], 1)
                self.assertEqual(result["concealment"], 0)
                self.assertEqual(result["fixedPlanConcealment"], 0)
                self.assertEqual(
                    result["bothMenus"], 9 if control == "symmetric_one" else 8
                )

    def test_may_liquid_ambessa_keeps_a_route_in_both_roles(self):
        state = context({"id": 120, **CONTROLS["simultaneous"]})
        (result,) = solve(state, fourth="Ambessa")["candidates"]
        self.assertEqual(
            result["prior"],
            {
                "Jungle": {"player": "Blaber", "starts": 3},
                "Top": {"player": "Thanatos", "starts": 1},
            },
        )
        self.assertEqual(
            {r: len(games) for r, games in result["priorEvidence"].items()},
            {"Jungle": 3, "Top": 1},
        )
        self.assertTrue(
            all(
                game["at"][:10] < state["before"] and game["reference"]
                for games in result["priorEvidence"].values()
                for game in games
            )
        )
        self.assertEqual((result["opposingPairs"], result["scorablePairs"]), (63, 36))
        self.assertEqual(result["fixedAnswers"], {"Jungle": [], "Top": []})
        self.assertFalse(result["concealment"])
        self.assertEqual(
            result["cloud9Routes"]["Top"]["fixedLast"], ["Malphite", "Nidalee"]
        )
        self.assertEqual(
            result["cloud9Routes"]["Jungle"]["fixedLast"],
            ["Gwen", "K'Sante", "Rek'Sai"],
        )
        for role, report in result["cloud9Routes"].items():
            self.assertEqual(report["withRouteAndStop"], 63)
            for reply in report["answers"]:
                last = reply["both"][0]
                self.assertEqual(
                    result["cloud9Assignments"][role][last][0][role], "Ambessa"
                )
                validate(
                    state["games"][:-1]
                    + [[*state["games"][-1], "Ambessa", *reply["pair"], last]]
                )

    def test_june_lyon_ambessa_exposes_same_fixed_answers(self):
        state = context({"id": 150, **CONTROLS["simultaneous"]})
        (result,) = solve(state, fourth="Ambessa")["candidates"]
        self.assertEqual(len(result["commonAnswers"]), 69)
        self.assertEqual(
            {key: len(value) for key, value in result["fixedAnswers"].items()},
            {"Jungle": 69, "Top": 69},
        )
        self.assertFalse(result["concealment"])

    def test_current_game_suffix_is_withheld(self):
        index = 120
        before = solve(context({"id": index, **CONTROLS["simultaneous"]}))
        self.assertEqual(len(snapshot(index)[-1]), 16)
        observed = REPLAYS[index]["actions"]
        with patch.dict(
            REPLAYS[index], {"actions": observed[:16] + list(reversed(observed[16:]))}
        ):
            after = solve(context({"id": index, **CONTROLS["simultaneous"]}))
        self.assertEqual(before, after)

    def test_ban_classes_leave_the_deception_result_unchanged(self):
        from itertools import combinations
        from math import comb

        from metis.role_concealment import _classes, ban_audit

        # Count concrete pairs independently, including 0/1/2 neutral names.
        free = set("ABCDEF")
        for size in range(7):
            active = set(sorted(free)[:size])
            for effect, weight in _classes(free, active):
                self.assertEqual(
                    weight,
                    sum(set(p) & active == effect for p in combinations(free, 2)),
                )
        results = ban_audit()
        self.assertEqual([r["id"] for r in results], [120, 150])
        self.assertEqual([r["checked"] for r in results], [comb(147, 2), comb(137, 2)])
        self.assertEqual([r["eligible"] for r in results], [10585, 9316])
        self.assertTrue(
            all(r["common"] == r["eligible"] and not r["concealed"] for r in results)
        )

    def test_single_role_exceptions_stay_null(self):
        rows = explore()
        self.assertEqual(sum(len(row["exceptions"]) for row in rows), 451)
        self.assertFalse(any(row["hits"] for row in rows))
