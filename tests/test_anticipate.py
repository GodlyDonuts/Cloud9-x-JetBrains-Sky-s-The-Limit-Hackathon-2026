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
        self.assertEqual(len(menu), 498)
        self.assertEqual(len({v["key"] for v in menu}), 498)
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
