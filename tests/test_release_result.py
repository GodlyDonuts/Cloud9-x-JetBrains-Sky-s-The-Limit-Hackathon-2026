"""The evaluated result and its negative decision must survive packaging."""

from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import unittest

from tools.release_audit import (
    EVENTS,
    METHODS,
    adjusted,
    opportunities,
    rates,
    canonical,
    checksum,
    decisions,
    freeze,
    reveal,
    scores,
)

LOCK = "789d83d525d5866e01d836b8891c75095cc9deb5f0d0391c5e28f0823b116772"
RESULT = "2553b5b0440e31aec49f16cb0b5ea44f2a15615c69cdc31e720c618d38e55305"
SOURCES = os.environ.get("METIS_RELEASE_SNAPSHOTS")
SCORECARD = Path(__file__).resolve().parents[1] / "metis/open/releases.json"


class ReleaseResult(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = json.loads(SCORECARD.read_bytes())
        cls.rows = cls.result["decisions"]

    def test_complete_ordered_replay(self):
        self.assertEqual(LOCK, self.result["forecast_sha256"])
        self.assertEqual(RESULT, checksum(SCORECARD.read_bytes()))
        self.assertEqual(len(self.rows), 182)
        grouped = Counter((row["ref"], row["seat"]) for row in self.rows)
        self.assertEqual(set(grouped.values()), {1})
        for row in self.rows:
            self.assertIn((row["ref"], 1 - row["seat"]), grouped)
            unavailable = set(row["prior_picks"])
            self.assertEqual(len(unavailable), 10 * (row["game"] - 1))
            for bans in row["current_bans"]:
                self.assertEqual(len(bans), 3)
                unavailable.update(bans)
            self.assertEqual(len(unavailable), 10 * (row["game"] - 1) + 6)
            self.assertEqual(len(set(row["picks"] + row["opposing"])), 6)
            self.assertFalse(unavailable.intersection(row["picks"] + row["opposing"]))
            for m in METHODS:
                order = row["warnings"][m]
                self.assertEqual(len(set(order)), 3)
                self.assertFalse(unavailable.intersection(order))
                self.assertEqual(row["hits"][m], int(order[0] in row["picks"]))
                self.assertEqual(row["top3"][m], len(set(order) & set(row["picks"])))

    def test_fails_simple_rule_and_complexity_tests(self):
        a = self.result
        self.assertEqual(a["counts"]["all"], scores(self.rows))
        for k, value in adjusted(self.rows).items():
            self.assertEqual(a["interpretation"]["all"][k], value)
        self.assertEqual(
            a["interpretation"]["all"]["all"], rates(opportunities(self.rows))
        )
        for k in EVENTS:
            self.assertEqual(
                a["counts"][k], scores([r for r in self.rows if r["event"] == k])
            )
        self.assertEqual(
            a["verdict"],
            decisions(a["counts"], a["coverage"]["international"], a["intervals"]),
        )
        self.assertFalse(a["verdict"]["gates"]["simple_rules"])
        self.assertFalse(a["verdict"]["primary"])
        self.assertFalse(a["verdict"]["complexity"])
        self.assertEqual(
            (45, 58, 58, 59),
            tuple(
                a["counts"]["all"]["hits"][k]
                for k in ("history", "series", "prior_ban", "ban_history")
            ),
        )

    def test_both_extremes_are_preserved(self):
        for key, expected, change in [
            ("gain", "Vi", (1, 0)),
            ("loss", "Caitlyn", (0, 1)),
        ]:
            ref = self.result["illustrations"][key]
            (r,) = [r for r in self.rows if [r["ref"], r["seat"]] == ref]
            self.assertEqual(r["warnings"]["series"][0], expected)
            self.assertEqual((r["hits"]["series"], r["hits"]["history"]), change)
            self.assertEqual(
                r["places"][expected][0],
                max(
                    s["full_choice_rank"]["history"]
                    for s in self.rows
                    if (s["hits"]["series"], s["hits"]["history"]) == change
                ),
            )

    @unittest.skipUnless(
        SOURCES, "set METIS_RELEASE_SNAPSHOTS to pinned public ChainCC files"
    )
    def test_full_replay_from_public_files(self):
        with TemporaryDirectory() as d:
            path = Path(d) / "forecasts.json"
            self.assertEqual(freeze(Path(SOURCES), path), LOCK)
            self.assertEqual(
                canonical(reveal(Path(SOURCES), path, LOCK)), SCORECARD.read_bytes()
            )
