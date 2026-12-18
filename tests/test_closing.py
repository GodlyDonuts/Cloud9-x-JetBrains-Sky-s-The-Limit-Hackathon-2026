"""No champion columns from a held-out league are needed by these tests."""

from dataclasses import replace
from datetime import datetime, timedelta
from math import isfinite
import unittest

from metis.closing import Chronology, FEATURES, METHODS, missing
from metis.closing_data import FixtureSet, Game, opening
from metis.closing_trial import case, choice, coefficients, report, score_rows
from metis.role_transfer import ROLES
from tools.audit_closing import controls

NOW = datetime(2025, 5, 21)


def make(ref, hours, clubs=("alpha", "beta"), league="LCK", seed=0):
    ts = NOW - timedelta(hours=hours)

    def group(key):
        return tuple(f"{key}/{seed}/{i}" for i in range(5))

    return Game(
        ref,
        ts,
        league,
        "patch",
        1,
        clubs,
        clubs,
        (group("f"), group("s")),
        (group("a"), group("b")),
        (ROLES, ROLES),
        (group("people"), group("staff")),
    )


def solo(g):
    return FixtureSet(g.at, (g,))


def projections():
    op = make("current", 0)
    old = [
        solo(make(str(i), h, seed=i % 4))
        for i, h in enumerate([6, 12, 48, 24 * 42, 24 * 42 + 1, 48 * 60])
    ]
    return old, op


class Timing(unittest.TestCase):
    def test_current_and_future_taint_do_not_change_any_feature(self):
        groups, live = projections()
        altered = replace(
            live,
            picks=(
                live.picks[0][:3] + ("NEW", "UNEXPECTED"),
                live.picks[1][:4] + ("HIDDEN",),
            ),
            roles=((), ()),
            players=((), ()),
        )
        unsafe = [
            solo(make("not-ready", 5, seed=12)),
            solo(live),
            solo(make("future", -45, seed=11)),
        ]
        before = Chronology(groups).view(opening(solo(live), 0))
        after = Chronology(groups + unsafe).view(opening(solo(altered), 0))
        self.assertEqual(before.options, after.options)
        self.assertGreater(len(after.options), 10)
        matrix = list(before.matrix())
        self.assertEqual(matrix, list(after.matrix()))
        self.assertTrue(all(isfinite(x) for row in matrix for x in row))
        self.assertTrue(all(len(row) == len(FEATURES) for row in matrix))
        version = choice(coefficients(), NOW)
        self.assertEqual(case(before, version), case(after, version))
        self.assertEqual(controls(groups, after.op), after.controls())
        self.assertEqual(after.history.games, 6)
        self.assertFalse(
            after.history.seen.intersection({"future", "current", "not-ready"})
        )

    def test_no_previous_game_no_suggestion(self):
        _, live = projections()
        board = Chronology([]).view(opening(solo(live), 0))
        self.assertEqual(
            board.forecast([0.0] * len(FEATURES)), {m: [] for m in METHODS}
        )
        self.assertEqual(missing([[1] * 5] * 4), [24] * 5)

    def test_ordered_stream_has_exact_expiry(self):
        old, g = projections()
        h = Chronology(old)
        for days in [62, 50, 42, 16, 14, 3, 0]:
            cutoff = NOW - timedelta(days=days)
            op = opening(solo(replace(g, at=cutoff)), 0)
            live = h.view(op)
            fresh = Chronology(old).view(op)
            self.assertEqual(live.options, fresh.options)
            self.assertEqual(list(live.matrix()), list(fresh.matrix()))
            self.assertEqual(
                live.controls(), controls([s for s in old if s.ready <= cutoff], op)
            )
        with self.assertRaises(ValueError):
            h.move(NOW - timedelta(minutes=1))
        h.move(NOW + timedelta(days=1))
        with self.assertRaises(ValueError):
            live.forecast([0.0] * len(FEATURES))

    def test_one_team_playing_twice_is_one_foreign_source(self):
        _, g = projections()
        seen = replace(
            make("a", 50, ("left", "right"), "LEC"), picks=(g.picks[0], g.picks[1])
        )
        h = Chronology([solo(seen), solo(replace(seen, ref="b"))])
        board = h.view(opening(solo(g), 0))
        self.assertEqual(board.transfer(g.picks[1][-1]), (0, 1))

    def test_weights_are_pinned_before_testing(self):
        model = coefficients()
        self.assertEqual(len(model["versions"]), 5)
        self.assertEqual(len(FEATURES), 60)
        self.assertEqual(
            choice(model, datetime(2025, 2, 28, 23, 59))["date"], "2025-01-01"
        )
        self.assertEqual(choice(model, datetime(2025, 3, 1))["date"], "2025-03-01")
        with self.assertRaises(ValueError):
            choice(dict(versions=[dict(date="2025-03-01", last="2025-03-02")]), NOW)


class Scoring(unittest.TestCase):
    def trial(self):
        data = []
        labels = []
        for league, team in (("LTA S", "a"), ("LCP", "b")):
            for game in (1, 2):
                ref = f"{league}/{game}"
                tips = {
                    m: ["held", "taken"] if m == "model" else ["held", "wrong"]
                    for m in METHODS
                }
                data.append(
                    dict(
                        league=league,
                        game=game,
                        series=league,
                        teams=["home", team],
                        ref=ref,
                        cutoff=NOW.isoformat(),
                        tips=tips,
                        transfer=["held", "taken"],
                    )
                )
                labels.append(
                    dict(
                        ref=ref,
                        end=["taken", "x", "held"],
                        available=True,
                        earlier=0,
                        foreign=3,
                    )
                )
        return dict(rows=data, quarantine=[]), labels

    def test_whole_group_weighting_and_transfer_false_positives(self):
        data, labels = self.trial()
        for r in data["rows"]:
            for m in METHODS[1:]:
                r["tips"][m] = []
        summary = report(data, labels, draws=100)
        self.assertTrue(summary["passes"])
        self.assertEqual(summary["comparisons"]["comfort"]["lower"], 1.0)
        totals = summary["pooled"]["model"]
        self.assertEqual(
            (totals["signals"], totals["matched"], totals["false"], totals["taken"]),
            (8, 4, 4, 4),
        )
        self.assertEqual(summary["later"]["n"], 2)
        self.assertEqual(summary["scheduled"]["model"], 4 / 7)

    def test_repeat_missing_and_stolen_choices_are_never_replaced(self):
        data, labels = self.trial()
        labels[0]["end"][-1] = "unexpected"
        labels[0]["available"] = False
        data["quarantine"] = [
            dict(
                ref="gap",
                series="other",
                league="LCP",
                teams=["a", "b"],
                game=1,
                cutoff=NOW.isoformat(),
            )
        ]
        result = report(data, labels, draws=100)
        self.assertEqual(result["pooled"]["n"], 5)
        self.assertEqual(result["pooled"]["model"]["hit"], 3)
        self.assertEqual(result["pooled"]["missing"], 1)
        self.assertEqual(result["pooled"]["quarantined"], 1)
        self.assertFalse(result["passes"])
        data["rows"][0]["tips"]["model"] = ["x", "x"]
        with self.assertRaises(ValueError):
            score_rows(data, labels)
        with self.assertRaises(ValueError):
            score_rows(data, labels[::-1])
