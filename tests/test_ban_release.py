"""Causal ordering under a synthetic two-game series, including deliberate traps."""

from dataclasses import replace, fields
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from metis.ban_release import (
    FIRST,
    HISTORY,
    SERIES,
    Game,
    Opening,
    History,
    Snapshot,
    public_state,
    series_columns,
)
from tools.release_audit import (
    EVENTS,
    METHODS,
    adjusted,
    checksum,
    decisions,
    forecast,
    grade,
    intervals,
    locked_model,
    make_forecasts,
    opportunities,
    prediction_bytes,
    rates,
    scores,
    verify_file,
)

AT = datetime(2026, 10, 12, 12)
TEAMS = ("A", "B")


def fake(number=1, at=AT, event="DCGI", reverse=False, ref="A", prefix=""):
    teams = TEAMS[::-1] if reverse else TEAMS
    stem = prefix + str(number)

    def group(key, n):
        return tuple(f"{stem}-{key}-{j}" for j in range(n))

    bans = group("early", 6)
    picks = group("chosen", 10)
    late = group("late", 4)
    return Game(
        Opening(
            ref + str(number),
            at,
            event,
            "test",
            number,
            teams,
            teams,
            ("Red", "Blue"),
            (bans[:3], bans[3:]),
        ),
        (picks[:5], picks[5:]),
        (late[:2], late[2:]),
    )


class TestRelease(TestCase):
    def setUp(self):
        self.first = fake()
        self.second = fake(2, AT + timedelta(hours=1), reverse=True)
        self.past = (self.first,)
        self.now = self.second.opening
        self.series = self.past + (self.second,)
        self.model = locked_model()

    def view(self, *series):
        history = History(series)
        history.advance(AT)
        return history.view(self.now)

    def test_seat_ownership(self):
        prior = self.first.opening.bans
        x = series_columns(self.now, self.past, FIRST)
        marks = dict(zip(SERIES, x[prior[1][0]]))
        self.assertEqual(marks["own_switch"], 1)
        self.assertEqual(marks["own_first_switch"], 1)
        self.assertEqual(marks["opposing"], 0)
        self.assertEqual(x[prior[0][1]][1], 1)
        self.assertEqual(x[self.first.late_bans[1][0]][2], 1)
        before = replace(self.now, teams=TEAMS)
        y = series_columns(before, self.past, FIRST)
        self.assertEqual(y[prior[0][0]][0], 1)
        self.assertFalse(y[prior[0][0]][SERIES.index("own_switch")])

    def test_prior_locked_and_repeat_veto(self):
        old = self.first.opening.bans[0][1]
        repeat = replace(self.now, bans=((old, "N", "M"), ("X", "Y", "Z")))
        locks, bans, released = public_state(repeat, self.past)
        self.assertEqual((len(locks), len(bans), len(released)), (10, 6, 9))
        self.assertNotIn(old, released)
        self.assertFalse(locks & released)
        self.assertEqual(self.view().candidates(repeat, self.past), tuple(sorted(released)))
        broken = replace(repeat, bans=(self.first.picks[0][:3], ("X", "Y", "Z")))
        with self.assertRaisesRegex(ValueError, "Six distinct"):
            public_state(broken, self.past)
        with self.assertRaises(ValueError):
            public_state(self.now, ())

    def test_chronology_and_aliasing(self):
        late = (fake(at=AT + timedelta(days=4), ref="Z", prefix="FUTURE"),)
        same = (fake(at=AT - timedelta(hours=11), ref="Q", prefix="SAME"),)
        old = (fake(at=AT - timedelta(days=7), ref="P", prefix="PAST"),)
        history = History([late, self.series, same, old])
        history.advance(AT)
        view = history.view(self.now)
        self.assertIs(type(view), Snapshot)
        self.assertEqual(
            {f.name for f in fields(view)}, {"reference", "latest", "universe", "columns", "as_of"}
        )
        self.assertEqual(view.latest, old[0].opening.at)
        self.assertEqual(len(view.columns[0]), len(HISTORY))
        self.assertTrue(all(c.startswith("PAST") for c in view.universe))
        first = forecast(view, self.now, self.past, 0, self.model)
        self.assertNotIn("FUTURE", str(first))
        with self.assertRaisesRegex(ValueError, "isolated snapshot"):
            forecast(history, self.now, self.past, 0, self.model)
        history.advance(AT + timedelta(days=60))
        self.assertEqual(forecast(view, self.now, self.past, 0, self.model), first)
        with self.assertRaises(ValueError):
            history.advance(AT)

    def test_target_mutation(self):
        original = make_forecasts(self.model, [], [self.series], {})
        changed = replace(
            self.second,
            picks=(("Secret", *self.second.picks[0][1:]), self.second.picks[1]),
            late_bans=(("SECRET-BAN", "B"), ("C", "D")),
        )
        replay = make_forecasts(self.model, [], [self.past + (changed,)], {})
        self.assertEqual(original, replay)
        self.assertEqual(len(replay["rows"]), 2)
        raw = prediction_bytes(replay)
        self.assertNotIn(b"prior_picks", raw)
        self.assertNotIn(b"SECRET-BAN", raw)
        self.assertNotIn(self.first.picks[1][1].encode(), raw)

    def test_other_event_never_updates_counts(self):
        extra = (fake(at=AT - timedelta(days=2), event=EVENTS[1], prefix="LEAK", ref="X"),)
        got = make_forecasts(self.model, [], [extra, self.series], {})
        self.assertEqual(got, make_forecasts(self.model, [], [self.series], {}))

    def test_empty_pool_and_unsupported_targets(self):
        class NoPool(Snapshot):
            def candidates(self, *_):
                return ()

        view = NoPool(AT, datetime.min, self.now.ref, frozenset(), ((), ()))
        r = forecast(view, self.now, self.past, 0, self.model)
        mark = grade(r, ("a", "b", "c"), ("d", "e", "f"))
        self.assertEqual(mark["missing"], 3)
        self.assertEqual(sum(mark["hits"].values()), 0)

    def test_opponent_cannot_supply_a_hit(self):
        r = forecast(self.view(), self.now, self.past, 0, self.model)
        top = r["warnings"]["series"][0]
        miss = grade(r, ("a", "b", "c"), (top, "d", "f"))
        hit = grade(r, (top, "b", "c"), ("a", "d", "f"))
        self.assertEqual((hit["hits"]["series"], miss["hits"]["series"]), (1, 0))
        self.assertEqual(scores([hit, miss])["hits"]["series"], 1)
        with self.assertRaises(ValueError):
            grade(r, (self.first.picks[0][2], "b", "c"), ("a", "d", "f"))

    def test_shape_and_forecast_file(self):
        rows = make_forecasts(self.model, [], [self.series], {})
        self.model["coefficients"]["series"].pop()
        with self.assertRaisesRegex(ValueError, "coefficients"):
            forecast(self.view(), self.now, self.past, 0, self.model)
        raw = prediction_bytes(rows)
        with TemporaryDirectory() as d:
            f = Path(d) / "out"
            f.write_bytes(raw)
            verify_file(f, checksum(raw), rows)
            with self.assertRaises(ValueError):
                verify_file(f, "0" * 64, rows)
            with self.assertRaises(ValueError):
                verify_file(f, checksum(raw), dict(rows, rows=[]))

    def test_seat_contrast(self):
        records = [
            dict(event="E", seat=0, released=[["X"], ["Y", "Z"]], picks=("Y", "Z", "T")),
            dict(event="E", seat=1, released=[["X"], ["Y", "Z"]], picks=("X", "K", "P")),
            dict(event="E", seat=0, released=[["Y"], ["X"]], picks=("X", "B", "D")),
        ]
        self.assertEqual(rates(opportunities(records))["gap"], 1)
        self.assertEqual(adjusted(records)["matched_strata"], 2)
        self.assertEqual(adjusted(records)["adjusted_gap"], 1)

    def test_paired_gates(self):
        rows = []
        for event in EVENTS:
            for series in range(15):
                for seat in range(2):
                    result = {k: int(k == "series" and seat == 0) for k in METHODS}
                    rows.append(
                        dict(
                            event=event,
                            series=(event, series),
                            seat=seat,
                            hits=result,
                            top3=result,
                            missing=0,
                            warnings={k: [k] for k in METHODS},
                            released=[[], []],
                            picks=(),
                        )
                    )
        totals = {
            "all": scores(rows),
            **{k: scores([r for r in rows if r["event"] == k]) for k in EVENTS},
        }
        support = {k: {"indexed_later": 15} for k in EVENTS}
        ci = intervals(rows, 100)
        self.assertEqual(ci["history"], [0.5, 0.5])
        self.assertTrue(decisions(totals, support, ci)["complexity"])
        self.assertFalse(decisions(totals, support, dict(ci, history=[0, 0.5]))["primary"])
        support[EVENTS[0]]["indexed_later"] = 19
        self.assertFalse(decisions(totals, support, ci)["primary"])
