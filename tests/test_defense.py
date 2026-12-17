"""Differential checks for the second-selection game tree and its witnesses."""

import copy
import json
import unittest
from collections import Counter
from itertools import combinations, permutations

from metis.catalog import CHAMPIONS, ROLES
from metis.defense import answer, audit, defense
from metis.draft import ARCHIVE, picks, second_cases, validate
from metis.lab import context
from metis.search import _plans, evaluate, features


def fixture():
    """Original position with shared finishers, a forced role gap and no-tag pairs."""
    prefix = [
        "Fiora",
        "Ivern",
        "Orianna",
        "Lucian",
        "Bard",
        "Poppy",
        "Azir",
        "Gnar",
        "Ahri",
        "Xayah",
        "Rakan",
        "Jinx",
        "Jayce",
        "Renekton",
        "Rell",
        "Annie",
    ]
    pools = {
        "F": dict(Top=["Gnar"], Jungle=["Vi", "Viego"], Mid=["Ahri"], Bot=["Jinx"], Support=["Braum"]),
        "S": dict(
            Top=["Sion", "Braum", "Ornn"],
            Jungle=["Vi", "Viego", "Amumu"],
            Mid=["Azir"],
            Bot=["Xayah"],
            Support=["Rakan"],
        ),
    }
    tags = {name: [] for name in CHAMPIONS}
    tags.update(Sion=["side", "reset"], Vi=["start", "zone"], Azir=["clear", "move"], Gnar=["start"])
    return dict(
        first="Synthetic Opponent",
        games=[prefix],
        pools=pools,
        tags=tags,
        scouts={"F": {"counts": Counter()}, "S": {"counts": Counter()}},
        sequential=False,
        rejoin=False,
    )


def brute_ends(state, team, opened):
    pools = state["pools"][team]
    legal = (
        set.union(*(set(p) for p in pools.values())) - set(state["games"][-1]) - validate(state["games"])
    )
    ends = {}
    for pair in combinations(sorted(legal), 2):
        maps = [
            dict(zip(ROLES, roster))
            for roster in permutations(opened + list(pair))
            if all(c in pools[r] for r, c in zip(ROLES, roster))
        ]
        if maps:
            ends[pair] = maps
    return ends


def brute_defense(state):
    """Derive exact legal leaves with role permutations and enumerate both move orders."""
    prefix = state["games"][-1]
    cloud9, enemy = picks(prefix, "S"), picks(prefix, "F")
    friendly = brute_ends(state, "F", cloud9)
    opposing = brute_ends(state, "S", enemy)
    result = {}
    for fourth in sorted({c for pair in friendly for c in pair}):
        rows = {}
        for pair in opposing:
            if fourth in pair:
                continue
            last = sorted(
                p[0] if p[1] == fourth else p[1]
                for p in friendly
                if fourth in p and not set(p).intersection(pair)
            )
            plans = list(
                _plans(
                    enemy,
                    {pair: opposing[pair]},
                    Counter(),
                    state["tags"],
                    state["rejoin"],
                    state["sequential"],
                )
            )
            if not last or not plans:
                rows[pair] = len(last), len(plans), None, None
                continue
            matrix = [
                [
                    sum(
                        evaluate(
                            p["mode"],
                            p["features"],
                            features(cloud9 + [fourth, c], state["tags"]),
                            clear=p["clear"],
                        )
                    )
                    for p in plans
                ]
                for c in last
            ]
            rows[pair] = len(last), len(plans), min(map(max, matrix)), max(map(min, zip(*matrix)))
        result[fourth] = rows
    return result


class DefenseTests(unittest.TestCase):
    def assert_mapping(self, state, game, team, seat, mapping):
        self.assertEqual(set(mapping), set(ROLES))
        self.assertEqual(set(mapping.values()), set(picks(game, seat)))
        self.assertTrue(all(c in state["pools"][team][r] for r, c in mapping.items()))

    def test_reference_tree_and_gap_certificates(self):
        state = fixture()
        want = brute_defense(state)
        result = defense(state)
        self.assertEqual(result["recommended"], "Braum")
        self.assertTrue(next(row for row in result["fourths"] if row["name"] == "Vi")["roleGaps"])
        self.assertTrue(next(row for row in result["fourths"] if row["name"] == "Viego")["roleGaps"])
        for summary in result["fourths"]:
            selected = summary["name"]
            with self.subTest(selected=selected):
                r = defense(state, selected)
                got = {
                    row["pair"]: (row["answers"], len(row["plans"]), row["hidden"], row["informed"])
                    for row in r["replies"]
                }
                self.assertEqual(got, want[selected])
                self.assertEqual(
                    summary["replies"], summary["scored"] + summary["unscored"] + summary["roleGaps"]
                )
                self.assertEqual(summary["roleGaps"], sum(not row[0] for row in got.values()))
                self.assertEqual(
                    summary["unscored"], sum(row[0] > 0 and row[1] == 0 for row in got.values())
                )
                for key, idx in (("hidden", 2), ("informed", 3)):
                    self.assertEqual(
                        summary[key],
                        max((v[idx] for v in got.values() if v[idx] is not None), default=None),
                    )
                if summary["roleGaps"]:
                    gap = answer(state, selected, summary["gap"])
                    self.assertTrue(gap["roleGap"])
                    self.assertFalse(summary["viable"])
                    self.assertEqual(gap["alternatives"], [])
                    self.assertEqual(gap["legalLast"], [])
                    self.assertEqual(gap["optimalLast"], [])
                    self.assertEqual(gap["blockedLast"], ["Braum"])
                    self.assertIsNone(gap["replay"])
                    validate([gap["visible"]])
                if summary["unscored"]:
                    detail = answer(state, selected, summary["coverageGap"])
                    self.assertFalse(detail["roleGap"])
                    self.assertTrue(detail["alternatives"])
                    self.assertEqual(detail["legalLast"], [a["last"] for a in detail["alternatives"]])
                    self.assertEqual(detail["optimalLast"], [])
                    self.assertIsNone(detail["hidden"])
                    self.assertIsNone(detail["informed"])
                    validate([detail["replay"]])

    def test_plan_jobs_and_both_checks_on_one_visible_pair(self):
        state = fixture()
        pair = ("Vi", "Sion")
        baseline = answer(state, "Braum", pair)
        by_mode = baseline["alternatives"][0]["checks"]
        self.assertEqual(baseline["plans"], ["river", "side"])
        self.assertEqual(baseline["bestLast"], "Viego")
        self.assertEqual(baseline, answer(state, "Braum", pair[::-1]))
        self.assertEqual(by_mode["side"]["solo"], "Sion")
        self.assertEqual(by_mode["side"]["mover"], "Azir")
        self.assertIsNone(by_mode["side"]["holder"])
        self.assertFalse(by_mode["side"]["tests"][3])
        rejoin = answer(dict(state, rejoin=True), "Braum", pair)["alternatives"][0]["checks"]
        self.assertTrue(rejoin["side"]["tests"][3])
        sequential = answer(dict(state, sequential=True), "Braum", pair)["alternatives"][0]["checks"]
        self.assertEqual(sequential["side"]["holder"], "Azir")
        validate([baseline["replay"]])

    def test_invalid_window_and_illegal_pair(self):
        state = fixture()
        with self.assertRaises(ValueError):
            defense(dict(state, first="Cloud9"))
        with self.assertRaises(ValueError):
            defense(dict(state, games=[state["games"][-1][:15]]))
        with self.assertRaises(ValueError):
            defense(state, "Azir")
        for pair in (
            ("Vi", "Braum"),
            ("Viego", "Vi"),
            ("Vi", "Fiora"),
            ("Vi", "Vi"),
            "Vi",
            None,
            ("Vi", {}),
        ):
            with self.subTest(pair=pair):
                with self.assertRaises(ValueError):
                    answer(state, "Braum", pair)

    def test_role_gaps_are_counted_even_without_a_tactic(self):
        state = fixture()
        state["tags"] = {name: [] for name in CHAMPIONS}
        result = defense(state, "Vi")
        row = next(row for row in result["fourths"] if row["name"] == result["selected"])
        self.assertIsNone(result["recommended"])
        self.assertGreater(row["roleGaps"], 0)
        self.assertTrue(all(not r["plans"] for r in result["replies"]))
        self.assertFalse(row["viable"])
        self.assertIsNone(result["worst"])

    def test_information_penalty_and_historical_isolation(self):
        config = {"id": 150}
        state = context(config)
        result = defense(state)
        self.assertEqual(result["recommended"], "Gnar")
        self.assertEqual((result["worst"]["hidden"], result["informedWorst"]["informed"]), (4, 4))
        detail = answer(state, "Gnar", ["Aatrox", "K'Sante"])
        self.assertEqual((detail["hidden"], detail["informed"]), (3, 2))
        self.assertEqual(detail["informedLast"], {"river": "Xin Zhao", "side": "Ambessa"})
        self.assertEqual(
            detail["optimalLast"], ["Ambessa", "Malphite", "Nidalee", "Sejuani", "Vi", "Xin Zhao"]
        )
        self.assertEqual(detail["legalLast"], [])
        future = ARCHIVE[150]["actions"]
        original = future[:]
        try:
            future[16:] = original[16:][::-1]
            self.assertEqual(defense(context(config)), result)
        finally:
            future[:] = original
        self.assertEqual(result, defense(copy.deepcopy(state)))
        json.dumps(result)

    def test_every_case_has_legal_full_witnesses_and_consistent_summary(self):
        for case in second_cases():
            with self.subTest(case=case["id"]):
                state = context({"id": case["id"]})
                self.assertTrue(
                    all(
                        g["series"] != case["series"]
                        for team in state["scouts"].values()
                        for g in team["games"]
                    )
                )
                result = defense(state)
                if result["recommended"]:
                    row = next(row for row in result["fourths"] if row["name"] == result["recommended"])
                    self.assertTrue(row["viable"])
                    self.assertEqual(row["roleGaps"], 0)
                    self.assertEqual(row["scored"] + row["unscored"], len(result["replies"]))
                for reply in result["replies"]:
                    detail = answer(state, result["selected"], reply["pair"])
                    self.assertEqual({k: detail[k] for k in reply}, reply)
                    if detail["replay"]:
                        replay = detail["replay"]
                        self.assertEqual(replay[16:19], list((result["selected"], *detail["pair"])))
                        validate(state["games"][:-1] + [replay])
                        self.assert_mapping(state, replay, "S", "F", detail["opponent"])
                    for response in detail["alternatives"]:
                        game = [*detail["visible"], response["last"]]
                        validate(state["games"][:-1] + [game])
                        self.assert_mapping(state, game, "F", "S", response["cloud9"])
                        for p in response["checks"].values():
                            self.assert_mapping(state, game, "S", "F", p["mapping"])
                            self.assertEqual(p["score"], sum(p["tests"]))

    def test_audit_reports_failures_and_honest_denominators(self):
        report = audit()
        self.assertEqual((report["cases"], report["series"], report["viable"]), (24, 18, 7))
        self.assertEqual(report["observed"], {"fourthCovered": 8, "pairCovered": 3, "lastCovered": 2})
        self.assertEqual((report["casesWithLocalPenalty"], report["casesWithWorstPenalty"]), (1, 0))


if __name__ == "__main__":
    unittest.main()
