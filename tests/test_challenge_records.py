"""Recompute both registered comparisons using the shipped public ledgers."""

from collections import Counter
from unittest import TestCase

from metis.challenge_check import verify
from metis.challenge_records import games, records, sensitivity


class Evidence(TestCase):
    def test_every_published_grade(self):
        result = verify()
        self.assertEqual(
            result,
            dict(
                clubs=558,
                drafts=745,
                active=725,
                ranks=103229,
                draws=40000,
                pairs=dict(model=64, club=28, local=59, foreign=64, combined=59),
                closing=dict(model=253, team=55, field=42, role=167, comfort=183),
            ),
        )

    def test_both_threshold_decisions_and_reserve(self):
        _, result = records()
        self.assertFalse(result["summary"]["pairs"]["passes"])
        self.assertTrue(result["summary"]["drafts"]["passes"])
        costs = result["diagnostics"]["drafts"]["cost"]
        self.assertEqual(
            costs["model"], dict(prepared=725, callable=194, denied=194, added=27)
        )
        self.assertEqual(costs["comfort"]["added"], 12)
        missing = [
            (key, g["end"][-1])
            for key, _, _, g in games()
            if g["end"] and not g["rank"]
        ]
        self.assertEqual(missing, [("r144", "Master Yi")])

    def test_additional_seat_checks_separate(self):
        study = sensitivity()
        self.assertEqual(
            Counter(study["primary"]["status"]), dict(agree=446, blank=256, disputed=43)
        )
        self.assertEqual(sum(study["drop"]["series"].values()), 252)
        for name, n, model, best in (
            ("primary", 745, 253, 183),
            ("disputed", 745, 259, 190),
            ("drop", 675, 226, 170),
            ("allUnknown", 745, 285, 194),
        ):
            row = study[name]["counts"]
            self.assertNotIn("passes", row)
            totals = row["pooled"]
            self.assertEqual(totals["n"], n)
            self.assertEqual(totals["hits"]["model"], model)
            self.assertEqual(
                max(c for k, c in totals["hits"].items() if k != "model"), best
            )
