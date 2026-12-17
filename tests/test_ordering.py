"""The radius sweep and the missing-slot bounds in ORDER_PROTOCOL.md."""

import json
import os
import unittest
from collections import defaultdict
from itertools import combinations, product
from math import ceil, dist
from pathlib import Path

from metis import movement as m
from metis import ordering as o


def by_counts(teams):
    """Independent check. Count strictly nearer players when a new distance enters.

    For every B entry at radius r, A must already have that many strictly
    inside *before* r. This handles tied B distances and cross-team ties.
    """
    if any(None in row for row in teams):
        return None
    for i in range(2):
        a, b = teams[i], teams[1 - i]
        if all(sum(d < r for d in a) >= sum(d <= r for d in b) for r in b):
            return i
    return None


def verify_sweep(test, moments, clocks, archived):
    eligible = []
    flips = []
    unknown = defaultdict(list)
    for moment in moments:
        if not moment.complete:
            continue
        before = o.distance_rows(moment.cue, moment.site)
        after = o.distance_rows(moment.after, moment.site)
        side = by_counts(before)
        test.assertEqual(side, o.lead(before))
        if side is None:
            continue
        eligible.append(moment.key)
        info = o.classify(moment, clocks)
        test.assertEqual(side, info["first"])
        if None in moment.after:
            if info["low"] != info["high"]:
                unknown[(moment.game.game, moment.minute)].append(moment.key)
            continue
        end = by_counts(after)
        test.assertEqual(end, o.lead(after))
        if end != 1 - side:
            continue
        flips.append(moment.key)
        for team, values in [(side, before), (1 - side, after)]:
            for radius in {*values[0], *values[1]}:
                test.assertGreaterEqual(
                    sum(d <= radius for d in values[team]),
                    sum(d <= radius for d in values[1 - team]),
                )
    # Intervals can be summed here. No two variable outcomes share a final frame.
    test.assertTrue(all(len(v) == 1 for v in unknown.values()))
    test.assertEqual(len(eligible), archived["ordered"]["n"])
    test.assertEqual(flips, archived["examples"])
    test.assertEqual(len(unknown), archived["high"] - archived["low"])
    test.assertEqual(o.cohort(moments, clocks), archived)


class OrderStatistics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.replay = json.loads(
            (Path(m.__file__).parent / "public/movement.json").read_text(encoding="utf-8")
        )["replay"]

    def test_strict_distances_defeat_ties_and_allow_role_changes(self):
        a = (1, 2, 3, 4, 5)
        # Closer by sorted distance. Player to player the comparison is mixed.
        b = (6, 5, 4, 3, 2)
        self.assertEqual(o.lead((a, b)), 0)
        self.assertIsNone(o.lead((a, b), ordered=False))
        self.assertIsNone(o.lead((a, (2, 3, 4, 5, 5))))
        self.assertIsNone(o.lead((a, (None, 3, 4, 5, 6))))
        for x in product(range(4), repeat=5):
            for y in ((0, 1, 2, 3, 3), (2, 1, 2, 3, 1), (2,) * 5):
                self.assertEqual(o.lead((x, y)), by_counts((x, y)))
        with self.assertRaises(ValueError):
            o.lead((a, b[:-1]))
        with self.assertRaises(ValueError):
            o.distance_rows([], m.UPPER)

    def test_exact_completions(self):
        base = (0, 1, 2, 1, 1, 1, 1, 2, 2, 2)
        for size in range(4):
            for missing in combinations(range(10), size):
                points = list(base)
                for j in missing:
                    points[j] = None
                for early in range(2):
                    verdicts = set()
                    for completion in product(range(4), repeat=size):
                        filled = points.copy()
                        for j, value in zip(missing, completion):
                            filled[j] = value
                        verdicts.add(by_counts((filled[:5], filled[5:])) == 1 - early)
                    self.assertEqual(
                        o.bounds(early, (points[:5], points[5:]), 3),
                        (min(verdicts), max(verdicts)),
                    )

    def test_no_credit_for_early_or_unknown_kill(self):
        clocks = {"a": (1500, 1), "b": (1500.01, 1), "c": (None, None)}
        self.assertEqual([o.clock(i, 1500, clocks) for i in "abc"], ["prior", "later", "unknown"])

    def test_worlds_rebuild_from_release(self):
        moments, clocks = [], {}
        for r in self.replay["records"]:
            gid = r["key"].split("-")[0]
            game = m.Game(m.EVENTS[1], gid, "source", r["series"], r["game"], r["date"], r["teams"])
            moments.append(m.Moment(game, r["kind"], r["ordinal"], r["spawn"], r["cue"], r["after"]))
            clocks[r["key"]] = r["kill"], r["owner"]
        d = self.replay["ordering"]["Worlds 2025"]
        verify_sweep(self, moments, clocks, d)
        self.assertEqual(d["reversals"], dict(n=19, games=15, series=12))
        self.assertEqual((d["full"]["n"], d["low"], d["high"]), (64, 19, 60))
        self.assertEqual(d["clock"]["later"], dict(full=52, reversals=16, split=2))
        for event, value in self.replay["ordering"].items():
            for key in ("full", "reversals"):
                self.assertEqual(sum(s[key] for s in value["clock"].values()), value[key]["n"])
            for counts in value["counts"].values():
                self.assertEqual(sum(counts["full"].values()), value["full"]["n"])
                self.assertEqual(sum(counts["flips"].values()), value["reversals"]["n"])
                self.assertEqual(counts["flips"]["near"], 0)

    def test_selected_teaching_case_never_uses_detector_positions(self):
        r = self.replay["records"][self.replay["first"]]
        self.assertEqual(r["key"], "LOLTMNT01_302227-Baron1")
        self.assertEqual(r["minute"], 24)
        self.assertEqual(r["teams"][r["owner"]], "Top Esports")
        self.assertEqual(r["kill"], 1647.096)
        start, end = [
            [sorted(dist(p, r["site"]) for p in r[t][j : j + 5]) for j in (0, 5)]
            for t in ("cue", "after")
        ]
        self.assertEqual((by_counts(start), by_counts(end)), (1, 0))
        self.assertEqual([ceil(row[3]) for row in end], [2861, 5238])
        for radius in range(9501):
            alone = sum(x <= radius for x in end[0]) >= 4 > sum(x <= radius for x in end[1])
            self.assertEqual(alone, 2861 <= radius <= 5237)

    @unittest.skipUnless(os.environ.get("METIS_MOVEMENT_SNAPSHOTS"), "optional Gao et al. snapshot")
    def test_msi_cross_check(self):
        path = Path(os.environ["METIS_MOVEMENT_SNAPSHOTS"])
        moments, _ = m.load(path)
        msi = [x for x in moments if x.game.event == "MSI 2025"]
        archive = self.replay["ordering"]["MSI 2025"]
        verify_sweep(self, msi, o.notes(path), archive)
        self.assertEqual(archive["clock"]["later"], dict(full=58, reversals=14, split=4))
        self.assertEqual((archive["low"], archive["high"]), (18, 43))
