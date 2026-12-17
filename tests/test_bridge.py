"""Post-cutoff draft stress, reveal isolation and small combinatorial controls."""

from __future__ import annotations

from collections import Counter
from copy import deepcopy
from itertools import combinations, product
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from metis.bridge import slate
from metis.draft import ARCHIVE, PLAYOFFS, REPLAYS, holdout_cases, snapshot, validate
from metis.lab import context, decision, metadata, reveal
from metis.reserve_control import combine, draw_distribution
from metis.reserve_forecast import FROZEN_DIGEST
from metis.server import api

REPLAY = next(c["id"] for c in holdout_cases() if c["at"].startswith("2026-09-27") and c["game"] == 2)


def permit_visible(state):
    edits = {}
    for x in state["approvals"]:
        edits.setdefault(x["seat"], {}).setdefault(x["role"], {})[x["champion"]] = True
    return {"id": state["id"], "edits": edits}


class WatchlistTests(unittest.TestCase):
    def test_only_prior_fields_and_earlier_closing_context(self):
        data = api("/api/forecast", {})
        self.assertEqual(data["digest"], FROZEN_DIGEST)
        self.assertEqual((data["registered"], data["slots"], len(data["cards"])), (1479, 4, 8))
        for k in ("reveal", "holdout", "winner", "examples", "miss", "opportunity_maps"):
            self.assertNotIn('"' + k + '":', json.dumps(data))
        for card in data["cards"]:
            self.assertEqual(len(card["queue"]), 4)
            for entry in card["queue"]:
                self.assertTrue(all(g["at"] < data["cutoff"] for g in entry["prior"]))
        watch = next(t for t in data["cards"] if t["team"] == "Team Liquid")["queue"][3]
        self.assertEqual(
            (watch["handle"], watch["champion"], watch["lane"]), ("Morgan", "Camille", "Top")
        )
        self.assertEqual(watch["prior"][0]["order"][-2:], ["Camille", "Galio"])
        self.assertEqual(watch["prior"][0]["seat"], "F")

    def test_cohorts_are_disjoint_and_earlier_locks_available(self):
        self.assertEqual((len(ARCHIVE), len(PLAYOFFS)), (210, 17))
        self.assertEqual(len({g["series"] for g in PLAYOFFS}), 5)
        self.assertTrue(all(x["at"] < "2026-09-01" for x in ARCHIVE))
        for entry in metadata()["playoffs"]:
            self.assertTrue(entry["at"] > "2026-09-01")
            self.assertFalse(set(entry) & {"actions", "players", "roles", "winner"})
            x = context({"id": entry["id"]})
            self.assertTrue(x["historical"] and x["holdout"])
            self.assertEqual(len(x["games"][-1]), 16)
            self.assertEqual(len(x["locked"]), 10 * (entry["game"] - 1))
            self.assertEqual(x["maximum"], "2026-09-01")
            self.assertEqual(len(x["scouts"]["F"]["games"]), 61)
            self.assertEqual(len(x["priorSeats"]), entry["game"] - 1)
            validate(x["games"][:-1] + [x["games"][-1] + reveal({"id": x["id"]})["actions"]])
        with self.assertRaises(ValueError):
            context({"id": REPLAY, "before": "2026-09-02"})

    def test_current_suffix_and_later_records_do_not_affect_decisions(self):
        base = decision({"id": REPLAY})
        config = permit_visible(base)
        expected = decision(config)
        attack = deepcopy(REPLAYS[REPLAY])
        attack["actions"][16:] = ["invalid"] * 4
        with patch.dict(REPLAYS[REPLAY], attack), patch.dict(REPLAYS[-1], actions=[]):
            self.assertEqual(base, decision({"id": REPLAY}))
            self.assertEqual(expected, decision(config))
        original = deepcopy(snapshot(REPLAY))
        original[-1][15] = "Nami"
        with self.assertRaises(ValueError):
            reveal({"id": REPLAY, "games": original})

    def test_inferred_flexes_and_staff_veto(self):
        s = decision({"id": REPLAY})
        self.assertFalse(s["defense"]["replies"])
        self.assertEqual(
            {(r["champion"], r["role"], r["choices"]) for r in s["approvals"]},
            {("Yunara", "Bot", 1), ("Ziggs", "Bot", 2), ("Ziggs", "Mid", 2)},
        )
        self.assertTrue(all(r["champion"] in s["games"][-1] for r in s["approvals"]))
        s = decision({"id": REPLAY, "edits": {"S": {"Mid": {"Ziggs": False}}}})
        self.assertEqual(
            [(r["role"], r["choices"]) for r in s["approvals"] if r["champion"] == "Ziggs"], [("Bot", 1)]
        )

    def test_forecast_watch_expands_the_pair_set_and_keeps_the_missed_pick(self):
        cfg = permit_visible(decision({"id": REPLAY}))
        after = decision(cfg)
        self.assertEqual(after["approvals"], [])
        self.assertEqual(after["defense"]["selected"], "Jarvan IV")
        before = {tuple(sorted(r["pair"])) for r in after["defense"]["replies"]}
        cfg["edits"]["S"]["Top"] = {"Camille": True}
        more = decision({**cfg, "fourth": "Jarvan IV"})
        pairs = {tuple(sorted(r["pair"])) for r in more["defense"]["replies"]}
        self.assertEqual((len(before), len(pairs)), (164, 179))
        self.assertTrue(before < pairs)
        self.assertIn(("Camille", "Galio"), pairs - before)
        self.assertTrue(all("Camille" in p for p in pairs - before))
        s4, a, b, last = reveal(cfg)["actions"]
        self.assertEqual((s4, a, b, last), ("Xin Zhao", "Camille", "Galio", "Jax"))
        detail = api("/api/answer", {**cfg, "fourth": s4, "pair": [a, b]})
        self.assertNotIn(last, [r["last"] for r in detail["alternatives"]])
        self.assertEqual(set(detail["optimalLast"]), {"Ambessa", "Gwen"})
        self.assertEqual(slate()["cutoff"], more["before"])

    def test_exact_queue_control_against_enumeration(self):
        pools = [(7, 3, 4), (5, 2, 4), (4, 1, 4)]
        answer = [1]
        for pool in pools:
            answer = combine(answer, draw_distribution(*pool))
        outcomes = Counter(
            sum(sum(i < good for i in selected) for selected, (_, good, _) in zip(bundle, pools))
            for bundle in product(*(combinations(range(n), k) for n, _, k in pools))
        )
        self.assertEqual(answer, [outcomes[i] for i in range(13)])
        data = json.loads((Path(__file__).parents[1] / "metis/public/control.json").read_text())
        self.assertEqual((data["forecast"], data["regional"], data["matched"]), (FROZEN_DIGEST, 13, 11))
        self.assertAlmostEqual(sum(data["probabilities"]), 1)
        self.assertAlmostEqual(
            data["expected"], sum(t["positive"] * 4 / t["eligible"] for t in data["teams"])
        )
        self.assertAlmostEqual(data["tail"], sum(data["probabilities"][13:]))
