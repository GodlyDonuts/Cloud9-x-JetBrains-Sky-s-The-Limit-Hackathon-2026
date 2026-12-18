"""Synthetic checks for the optional post-hoc closing-turn analysis."""

from dataclasses import replace
from datetime import datetime, timedelta
import unittest

from metis.closing_data import FixtureSet, Game, opening
from metis.role_transfer import ROLES
from tools.closing_stress import (
    hidden_opening,
    history_at,
    rank_hits,
    ranked,
    resample,
    worst_omission,
)


CUTOFF = datetime(2025, 5, 1, 12)


def game(ref, at, first="First bot", last="Last bot", *, league="LCP"):
    return Game(
        ref,
        at,
        league,
        "15.09",
        1,
        ("a", "b"),
        ("A", "B"),
        (
            (first, "First jungle", "First mid", "First support", "First top"),
            ("Last jungle", "Last mid", "Last support", "Last top", last),
        ),
        (
            tuple(f"first ban {i}" for i in range(5)),
            tuple(f"last ban {i}" for i in range(5)),
        ),
        (ROLES, (*ROLES[1:], ROLES[0])),
        ((), ()),
    )


def score(series, team, model, role):
    return {
        "series": series,
        "league": "LCP",
        "opponent": team,
        "model": {"hit": model},
        "role": {"hit": role},
    }


class ClosingStressTests(unittest.TestCase):
    def test_ready_boundary_and_hidden_opening(self):
        old = game("prior", CUTOFF - timedelta(hours=6))
        new = game("pending", old.at + timedelta(seconds=1))
        series = [FixtureSet(g.at, (g,), 1) for g in (old, new)]
        self.assertEqual(history_at(series, CUTOFF), series[:1])

        a = game("current", CUTOFF)
        b = replace(new, number=2)
        current = FixtureSet(CUTOFF, (a, b), 3)
        self.assertEqual(hidden_opening(current, 0), opening(current, 0))
        self.assertEqual(hidden_opening(current, 1), opening(current, 1))
        self.assertEqual(opening(current, 1).locked, frozenset(a.picks[0] + a.picks[1]))

    def test_frequency_windows_and_last_pick_bias(self):
        op = opening(FixtureSet(CUTOFF, (game("current", CUTOFF),)), 0)
        op = replace(op, locked=frozenset({"Locked bot"}))
        old_at, new_at = (CUTOFF - timedelta(days=d) for d in (55, 15))
        earlier = game("old", old_at, "Old popularity", "Old last")
        recent = game("recent", new_at, "Recent popularity", "Recent last")
        repeat = replace(
            earlier, ref="repeat", picks=(earlier.picks[0], recent.picks[1])
        )
        locked = replace(
            recent,
            ref="locked",
            picks=(("Locked bot", *recent.picks[0][1:]), recent.picks[1]),
        )
        candidates, role, tips = ranked(op, [earlier, recent, repeat, locked])

        self.assertEqual(role, "bot")
        self.assertNotIn("Locked bot", candidates)
        self.assertNotIn("First jungle", candidates)
        self.assertEqual(tips["role"], ["Recent last", "Recent popularity"])
        self.assertEqual(tips["role_14"], ["First support", "First top"])
        self.assertEqual(tips["role_56"], ["Recent last", "Old popularity"])
        self.assertEqual(tips["turn20_42"], ["Recent last", "Old last"])
        self.assertEqual(tips["turn20_all"], ["Recent last", "Old last"])

    def test_paired_counts_keep_quarantined_maps_as_misses(self):
        totals = rank_hits(
            [
                {"actual": "a", "tips": {"model": ["z", "a"], "role": ["a", "q"]}},
                {"actual": "c", "tips": {"model": ["c"], "role": ["d"]}},
                {"actual": "d", "tips": {"model": ["c"], "role": ["b", "d"]}},
                {"actual": None, "tips": {}},
            ],
            "role",
        )
        self.assertEqual(totals["n"], 4)
        self.assertEqual(totals["model"], 2)
        self.assertEqual(totals["control"], 2)
        self.assertEqual(totals["model_rank2"], 1)
        self.assertEqual(totals["control_rank2"], 1)
        self.assertEqual(totals["model_only"], 1)
        self.assertEqual(totals["control_only"], 1)

    def test_dependence_keeps_series_maps_together(self):
        rows = [
            score("one", "A", 1, 0),
            score("one", "A", 0, 1),
            score("two", "B", 1, 1),
        ]
        interval = resample(rows, lambda r: r["series"], draws=80)
        self.assertEqual(interval["clusters"], 2)
        self.assertEqual(interval["p1_25_pp"], 0)
        self.assertEqual(interval["p97_5_pp"], 0)
        self.assertEqual(interval["nonpositive_draws"], 80)
        self.assertEqual(worst_omission(rows)["removed"], "A")

        rows.append(score("three", "A", 1, 0))
        rows.append(score("four", "B", 0, 1))
        self.assertEqual(worst_omission(rows)["gain_pp"], -50)


if __name__ == "__main__":
    unittest.main()
