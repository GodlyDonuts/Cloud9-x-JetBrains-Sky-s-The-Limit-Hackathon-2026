"""Offline regression for the uninterrupted turn-17 forecast and blind reveals."""

from collections import Counter
import json
from unittest import TestCase

from metis import anticipate, closing_view
from metis.closing_trial import DATA
from metis.draft import REPLAYS, snapshot
from metis.lab import DEFAULT


def current(i=DEFAULT - 1, stage=17, **kw):
    games = snapshot(i)
    games[-1] = REPLAYS[i]["actions"][:stage]
    return {"config": dict(id=i, games=games, **kw)}


class Rehearsal(TestCase):
    def test_all_local_forecasts_reproduce(self):
        expected = json.loads((DATA / "closing-lcs.json").read_bytes())
        self.assertEqual(json.loads(json.dumps(anticipate.replays())), expected)
        self.assertEqual(expected["all"]["model"], 20)
        self.assertEqual(expected["opponents"]["n"], 43)
        self.assertEqual(expected["ourselves"]["n"], 35)
        self.assertEqual(expected["all"]["supported"], 35)
        self.assertEqual(expected["all"]["taken"], 15)

    def test_no_new_prediction_after_both_intervening_picks_or_answer(self):
        read = anticipate.api(current())
        self.assertEqual(read["expired"], 1)
        self.assertEqual(read["row"]["tips"]["model"], ["Rumble", "Ornn"])
        self.assertFalse(any(p["removed"] for p in read["closing"]))
        for i in (18, 19, 20):
            step = anticipate.api(current(stage=i))
            self.assertEqual(step["row"], read["row"])
            self.assertEqual(step["closing"][0]["removed"], i >= 19)
            self.assertFalse(step["closing"][1]["removed"])
        altered = current(stage=20)
        altered["config"]["games"][-1][17:] = ["Ornn", "Gnar", "Rumble"]
        step = anticipate.api(altered)
        self.assertEqual(step["row"], read["row"])
        self.assertEqual([p["removed"] for p in step["closing"]], [False, True])

    def test_policy_affects_eligibility_only(self):
        state = anticipate.api(current(DEFAULT))
        self.assertEqual(state["row"]["tips"]["model"], ["K'Sante", "Ambessa"])
        self.assertEqual(state["row"]["tips"]["comfort"], ["Ambessa", "Shen"])
        self.assertEqual(state["closing"][0]["roles"], [])
        edited = anticipate.api(current(DEFAULT, opponentMinimum=1))
        self.assertEqual(state["row"], edited["row"])
        self.assertEqual(edited["closing"][0]["roles"][0]["player"], "Morgan")
        self.assertEqual(edited["closing"][0]["roles"][0]["starts"], 1)
        self.assertEqual(
            anticipate.api({**current(DEFAULT), "previous": [None]})["expired"], 0
        )

    def test_boundary(self):
        for invalid in (
            {},
            {"config": None},
            {**current(), "previous": "first"},
            {**current(), "previous": [{}, {}]},
            current(before="2025-08-31"),
            {**current(), "answer": "Ornn"},
        ):
            with self.assertRaises(ValueError):
                anticipate.api(invalid)


class BlindView(TestCase):
    def test_later_actions_arrive_only_on_request(self):
        landing = closing_view.api({})
        first = closing_view.api({"stage": 1})
        end = closing_view.api({"stage": 2})
        self.assertEqual(landing["row"], first["row"])
        self.assertEqual(end["row"], first["row"])
        self.assertNotIn("between", landing)
        for data in (landing, first):
            self.assertNotIn("answer", data)
            self.assertNotIn("hits", data)
            self.assertIsNone(data["next"])
            self.assertNotIn("transfer", data["row"])
        self.assertEqual(first["between"], ["Jhin", "Rumble"])
        self.assertEqual(end["answer"], "Ornn")
        self.assertEqual(end["next"], f"c{DEFAULT}")
        loss = closing_view.api({"key": end["next"], "stage": 2})
        self.assertEqual(loss["answer"], "Shen")
        self.assertNotIn(loss["answer"], loss["row"]["tips"]["model"])
        self.assertIn(loss["answer"], loss["row"]["tips"]["comfort"])
        self.assertIsNone(loss["next"])

    def test_each_ranked_opening_is_playable_and_consistent(self):
        menu = closing_view.api({"mode": "menu"})["cases"]
        self.assertEqual(len(menu), 1223)
        self.assertEqual(len({v["key"] for v in menu}), 1223)
        for v in menu:
            self.assertFalse({"answer", "hits", "tips", "between"}.intersection(v))
        data = closing_view.api({"mode": "ledger"})
        tally = Counter()
        for r in data["ledger"]:
            category = ("model" in r["hits"], "role" in r["hits"], bool(r["key"]))
            tally[category] += 1
            if r["key"] is None:
                self.assertFalse(r["hits"])
                continue
            detail = closing_view.api({"key": r["key"], "stage": 2})
            tips = detail["row"]["tips"]
            self.assertEqual(detail["row"]["ref"], r["ref"])
            self.assertEqual(detail["teams"][1], r["opponent"])
            self.assertEqual(
                set(r["hits"]), {k for k, v in tips.items() if detail["answer"] in v}
            )
        self.assertEqual(
            tally,
            {
                (True, False, True): 71,
                (True, True, True): 96,
                (False, True, True): 44,
                (False, False, True): 209,
                (False, False, False): 15,
            },
        )
        self.assertEqual(data["summary"]["pooled"]["n"], sum(tally.values()))
        self.assertTrue(data["summary"]["passes"])

    def test_replication_uses_its_own_strongest_control(self):
        track = closing_view.api({"mode": "retest"})
        self.assertEqual(track["baseline"], "comfort")
        self.assertEqual(
            track["pairs"]["hits"]["foreign"], track["pairs"]["hits"]["model"]
        )
        witness = track["pairs"]["examples"]["alone"]
        self.assertEqual(witness["evidence"]["pair"], ["Xin Zhao", "Yunara"])
        self.assertEqual(witness["hits"], ["model"])
        self.assertEqual(
            witness["ref"], closing_view.api({"key": witness["key"]})["row"]["ref"]
        )
        self.assertEqual(
            track["pairs"]["examples"]["missed"]["evidence"]["pair"], ["Corki", "Ryze"]
        )
        self.assertEqual(track["cost"]["model"]["added"], 27)
        tally = Counter()
        for r in track["ledger"]:
            tally["model" in r["hits"], "comfort" in r["hits"], bool(r["key"])] += 1
            if r["key"] is None:
                self.assertFalse(r["hits"])
                self.assertTrue(r["issue"])
                continue
            case = closing_view.api({"key": r["key"], "stage": 2})
            self.assertEqual(case["teams"][1], r["opponent"])
            self.assertEqual(case["published"], 745)
            self.assertEqual(case["seat"], r["seat"])
            self.assertEqual(case["row"]["ref"], r["ref"])
            self.assertEqual(
                set(r["hits"]),
                {
                    m
                    for m, tips in case["row"]["tips"].items()
                    if case["answer"] in tips
                },
            )
        self.assertEqual(
            tally,
            {
                (True, False, True): 129,
                (False, True, True): 59,
                (True, True, True): 124,
                (False, False, True): 413,
                (False, False, False): 20,
            },
        )

    def test_replication_stages_and_blind_boundary(self):
        blind = closing_view.api({"key": "r722", "mode": "call"})
        self.assertTrue({"Alistar", "Shen", "Seraphine"}.issubset(blind["options"]))
        self.assertFalse(
            {"tips", "between", "answer", "rank", "next", "film"}
            & (set(blind) | set(blind["row"]))
        )
        for stage in range(3):
            r = closing_view.api({"key": "r722", "stage": stage})
            self.assertEqual(r["row"]["tips"]["model"], ["Seraphine", "Alistar"])
            self.assertNotIn("reserves", r)
            self.assertEqual("answer" in r, stage == 2)
            self.assertEqual("between" in r, stage >= 1)
        self.assertEqual((r["answer"], r["rank"]), ("Shen", 3))
        self.assertEqual(r["between"], ["Seraphine", "Caitlyn"])
        self.assertIsNone(closing_view.api({"key": "r144", "stage": 2})["rank"])
        with self.assertRaises(ValueError):
            closing_view.api({"key": "r745"})
        with self.assertRaises(ValueError):
            closing_view.api({"mode": "retest", "key": "r1"})

    def test_calls_hide_model_names_and_answers(self):
        blind = closing_view.api({"mode": "call"})
        self.assertEqual(blind["options"], sorted(set(blind["options"])))
        self.assertEqual(len(blind["options"]), 141)
        self.assertFalse(
            {"answer", "between", "next", "rank", "local", "film"}.intersection(blind)
        )
        self.assertFalse(
            {"role", "tips", "evidence", "transfer"}.intersection(blind["row"])
        )
        self.assertTrue({"Rumble", "Ornn"}.issubset(blind["options"]))
        self.assertFalse(set(blind["options"]).intersection(blind["row"]["locked"]))
        for bad in (
            {"mode": "call", "stage": 2},
            {"mode": "comparison"},
            {"mode": "comparison", "key": "c152", "a": [], "b": "Ornn"},
        ):
            with self.assertRaises(ValueError):
                closing_view.api(bad)

    def test_working_draft_agrees_with_historical_contributions(self):
        for i, a, b in ((152, "Rumble", "Ornn"), (153, "Ambessa", "Shen")):
            frozen = closing_view.api(dict(mode="comparison", key=f"c{i}", a=a, b=b))
            working = anticipate.api({**current(i), "compare": [a, b]})
            self.assertEqual(working.pop("order"), sorted(frozen.pop("order")))
            # Python 3.12 changed floating-point summation. Names, ranks and
            # factor order are exact. Only the numeric scores get a tolerance.
            gap = frozen.pop("gap")
            self.assertAlmostEqual(gap, working.pop("gap"), delta=1e-12)
            current_factors = working.pop("factors")
            original_factors = frozen.pop("factors")
            self.assertEqual(frozen, working)
            self.assertEqual(len(original_factors), 6)
            for ref, live in zip(original_factors, current_factors, strict=True):
                self.assertEqual(ref["label"], live["label"])
                self.assertAlmostEqual(ref["value"], live["value"], delta=1e-12)
            self.assertAlmostEqual(
                sum(f["value"] for f in original_factors), gap, delta=1e-12
            )
        self.assertEqual(frozen["rankB"], 3)
        self.assertEqual(closing_view.api(dict(key="c153", stage=2))["rank"], 3)
        with self.assertRaises(ValueError):
            anticipate.api({**current(), "compare": ["Bard", "Ornn"]})

    def test_replay_query_validation(self):
        for query in (
            {"stage": -1},
            {"stage": True},
            {"stage": 3},
            {"key": []},
            {"key": "t420"},
            {"key": "c9999"},
            {"mode": 1},
            {"mode": "ledger", "stage": 0},
            {"answer": True},
        ):
            with self.assertRaises(ValueError):
                closing_view.api(query)
