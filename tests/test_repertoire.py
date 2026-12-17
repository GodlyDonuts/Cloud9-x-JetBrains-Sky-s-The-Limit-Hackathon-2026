"""Reconstruct feasible job sets by direct assignment and check exact witnesses."""

import itertools
import random
import unittest
from datetime import datetime, timedelta

from metis.catalog import ROLES
from metis.draft import REPLAYS
from metis.lab import DEFAULT, decision
from metis.repertoire import JOBS, audit, compare, history, requests, separating_tests, shortage
from metis.server import api


def direct(mapping, mode, tags, cap, selected=None, held=None):
    positions = list(mapping.values())
    if held:
        positions.remove(held)
    duties = JOBS[mode]
    result = set()
    for choice in itertools.product(
        *[
            [None]
            + [
                t
                for t in jobs
                if t in duties
                or (
                    mode == "side"
                    and t == "side"
                    and c in (mapping["Top"], mapping["Mid"])
                    and (not selected or c == selected)
                )
            ]
            for c in positions
            for jobs in (tags[c],)
        ]
    ):
        if mode == "side" and choice.count("side") != 1:
            continue
        counts = tuple(choice.count(j) for j in duties)
        if counts[0] and max(counts) <= cap:
            result.add(counts)
    return result


def brute(masks, costs):
    options = range(len(masks))
    total = 0
    for m in masks:
        total |= m
    for size in range(len(masks) + 1):
        winners = []
        for subset in itertools.combinations(options, size):
            merged = 0
            for i in subset:
                merged |= masks[i]
            if merged == total:
                winners.append((sum(costs[i] for i in subset), subset))
        if winners:
            return min(winners)[1]


class Repertoire(unittest.TestCase):
    def test_requests_and_gaps_agree_with_every_person_choice(self):
        rng = random.Random(2097)
        mapping = dict(zip(ROLES, "ABCDE"))
        for mode, jobs in JOBS.items():
            for _ in range(25):
                tags = {c: [t for t in (*jobs, "side") if rng.random() < 0.5] for c in mapping.values()}
                for cap in (1, 2, 5):
                    for solo, held in [(None, None), ("A", "B"), ("C", None), ("C", "C")]:
                        available = requests(mapping, mode, tags, solo, cap, held)
                        self.assertEqual(set(available), direct(mapping, mode, tags, cap, solo, held))
                        for d, witness in available.items():
                            self.assertEqual(len(witness), len({c for j, c in witness}))
                            self.assertFalse(any(c == held for j, c in witness))
                            self.assertTrue(all(j in tags[c] for j, c in witness))
                            self.assertEqual(d, tuple(sum(j == job for j, c in witness) for job in jobs))
                unfilled = set(itertools.product(range(3), repeat=len(jobs))) - direct(
                    mapping, mode, tags, 2
                )
                for demand in unfilled:
                    if not demand[0] or sum(demand) > 5:
                        continue
                    proof = shortage(mapping, mode, tags, demand)
                    for p in proof:
                        self.assertLess(len(p["people"]), p["need"])
                        self.assertEqual(p["need"], sum(demand[jobs.index(j)] for j in p["jobs"]))
                        self.assertEqual(
                            set(p["people"]),
                            {c for c in tags if c != p["solo"] and set(tags[c]) & set(p["jobs"])},
                        )
                    if not proof:
                        self.assertTrue(mode == "side" and "side" not in tags["A"] + tags["C"])

    def test_exhaustive_battery_beats_redundancy_and_greedy(self):
        rng = random.Random(1177)
        for _ in range(450):
            masks = [rng.randrange(32) for i in range(rng.randrange(11))]
            costs = [rng.randrange(1, 6) for i in masks]
            self.assertEqual(separating_tests(masks, costs), brute(masks, costs))
        self.assertEqual(separating_tests([15, 19, 44], [1, 2, 2]), (1, 2))

    def test_evidence_join_fails_closed(self):
        s = decision({})["scouts"]["S"]
        self.assertEqual(history(s, {})[1], list(range(len(s["games"]))))
        g = s["games"][0]
        wrong = {g["vs"]: {r: ["Player", "Akali"] for r in ROLES}}
        with self.assertRaisesRegex(ValueError, "disagrees"):
            history(s, {f"{g['series']}/{g['game']}": wrong})
        with self.assertRaises(ValueError):
            api("/api/repertoire", {"config": {}, "held": "not a role"})
        with self.assertRaises(ValueError):
            api("/api/repertoire", {"config": {}, "cap": True})
        with self.assertRaises(ValueError):
            api("/api/repertoire", {"config": {"first": "Team Liquid"}})

    def test_counterexamples_trace_to_the_earlier_five(self):
        s = decision({})
        for held, expected in [(None, (14, 1)), ("Jungle", (41, 8)), ("Mid", (14, 8))]:
            x = compare(s, held=held)
            self.assertEqual((x["games"], x["series"], x["missing"]), (45, 16, []))
            self.assertEqual(tuple(r["matching"] for r in x["routes"]), expected)
            for p, r in zip(s["result"]["plans"], x["routes"]):
                self.assertTrue(r["evaluable"])
                self.assertEqual(len(r["scripts"]), r["requests"])
                for t in r["scripts"]:
                    self.assertNotIn(p["mapping"].get(held), {champ for _, champ in t["assignment"]})
                for row in r["rows"]:
                    history_game = s["scouts"]["S"]["games"][row["index"]]
                    self.assertNotEqual(history_game["series"], REPLAYS[DEFAULT]["series"])
                    self.assertLessEqual(
                        datetime.fromisoformat(history_game["at"]),
                        datetime.fromisoformat(s["before"]) - timedelta(hours=6),
                    )
                    self.assertEqual(set(history_game["faced"]), set(row["mapping"].values()))
                    self.assertEqual(
                        row["full"],
                        all(
                            "assignment" in t["tests"][row["index"]] for t in r["scripts"][: r["probes"]]
                        ),
                    )
        river, side = compare(s)["routes"]
        self.assertEqual(
            [
                (r["requests"], r["independent"], r["eligibleMatches"], r["probes"])
                for r in (river, side)
            ],
            [(5, 10, 2, 4), (6, 0, 0, 1)],
        )
        match = next(r for r in side["rows"] if r["full"])
        self.assertEqual(match["ref"], "LOLTMNT02_349426")
        self.assertEqual(match["mapping"]["Mid"], "Taliyah")
        self.assertEqual(side["scripts"][0]["demand"], (2, 0, 1))
        self.assertFalse(compare(s, held="Top")["routes"][1]["evaluable"])

    def test_default_and_edited_profiles_use_the_same_tags(self):
        baseline = api("/api/solve", {})["repertoire"]
        self.assertEqual(baseline, api("/api/repertoire", {"config": {}}))
        edited = decision({})
        # Drop only one historical right, without changing the proposed five.
        edited["tags"]["Taliyah"] = [k for k in edited["tags"]["Taliyah"] if k != "move"]
        self.assertEqual(compare(edited)["routes"][1]["matching"], 0)
        self.assertEqual(api("/api/solve", {})["repertoire"], baseline)

    def test_full_archive_never_drops_unsupported_windows(self):
        study = audit()
        self.assertEqual(
            (study["windows"], study["series"], study["supported"], len(study["unsupported"])),
            (43, 23, 12, 31),
        )
        for cap, totals in study["summary"].items():
            self.assertEqual(totals["missing"], 0)
            self.assertEqual(totals["proposed"], dict(routes=24, games=12, series=10))
            self.assertEqual(totals["unseen"], dict(routes=15, games=10, series=8))
            self.assertEqual(totals["scored"], dict(routes=13, games=9, series=7))
            self.assertEqual(
                (
                    totals["counterexamples"]["routes"],
                    totals["withSameOptions"]["routes"],
                    totals["withOpportunity"]["routes"],
                ),
                {1: (13, 11, 10), 2: (7, 4, 6), 5: (6, 4, 5)}[cap],
            )
