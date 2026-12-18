import json
import math
import os
import unittest
from dataclasses import replace
from pathlib import Path

from metis import movement as m

FIXTURE = Path(m.__file__).parents[0] / "public/movement.json"
POSITION = tuple((200.0 + i, 300.0 + i) for i in range(10))
GAME = m.Game(m.EVENTS[0], "a", "b", "c", 2, "2025-06-27 12:00:00", ("Blue", "Red"))


def pin(pid, **kw):
    return {
        **dict(RiotPlatformGameId="id", pid=pid, k=80, game_s=60.0, state="pin", x=14 * pid, y=33),
        **kw,
    }


class MovementStudy(unittest.TestCase):
    def test_anchors_refuse_duplicate_ambiguous_and_unknown(self):
        records = [pin(i) for i in range(1, 11)]
        for bad in (
            pin(3),
            pin(11),
            pin(1, x=math.nan),
            pin(1, y=None),
            pin(1, x=17000),
            pin(1, k=81),
            pin(1, x=28),
            pin(1, game_s=61.1),
        ):
            frames, stats = m.anchors([bad, *records[1:]])
            self.assertFalse(frames)
            self.assertEqual(stats["excludedMinutes"], 1)
        frames, stats = m.anchors(
            [*records, pin(3, game_s=62.5), pin(3, state="det"), pin(1, state="hold")]
        )
        self.assertEqual(stats["offGrid"], 1)
        self.assertEqual(frames[("id", 1)][2], (42, 33))
        self.assertEqual(m.anchors([pin(5, game_s=58.0)])[0][("id", 1)].count(None), 9)

    def test_presence_uses_sharp_bounds(self):
        for known in range(6):
            for absent in range(6 - known):
                team = [(3000, 0)] * known + [(3001, 0)] * (5 - absent - known) + [None] * absent
                bounds = m.presence(team, (0, 0), 3000)
                self.assertEqual(bounds, (known, known + absent))
                verdicts = {int(known + n >= 4) for n in range(absent + 1)}
                self.assertEqual(m.verdict(bounds), verdicts.pop() if len(verdicts) == 1 else None)

    def test_cue_clock_not_kill_clock(self):
        self.assertEqual(m.cue_minute(905), 15)
        self.assertEqual(m.cue_minute(904.99), 14)
        cue = {("a", 14): POSITION}
        s = dict(
            RiotPlatformGameId="a",
            GameId="b",
            event=GAME.event,
            Blue="Blue",
            Red="Red",
            objective="DRAGON",
            idx=2,
            spawn_s="900",
        )
        rows = m.moments({"a": GAME}, [s, {**s, "idx": 1}, {**s, "objective": "ELDER"}], cue)
        self.assertEqual(len(rows), 1)
        self.assertEqual(
            rows, m.moments({"a": GAME}, [{**s, "kill_s": "995", "game_end_s": "1024"}], cue)
        )
        self.assertEqual(len(m.observations(rows, 3000)), 2)
        self.assertEqual(m.observations(rows, 3000, True), [])
        with self.assertRaises(ValueError):
            m.moments({"a": GAME}, [{**s, "Red": "Blue"}], cue)
        with self.assertRaises(ValueError):
            m.moments({"a": GAME}, [s, s], cue)

    def test_future_and_identity_invariance(self):
        a = m.Moment(GAME, "Baron", 1, 1500.0, POSITION, m.MISSING)
        b = replace(a, game=replace(GAME, game="x", teams=("X", "Y")), after=(m.UPPER,) * 10)
        x = m.observations([a, b], 3000)
        self.assertEqual(x[0].x, x[2].x)
        self.assertEqual(x[1].x, x[3].x)
        self.assertEqual([r.y for r in x], [None, None, 1, 1])
        self.assertEqual(list(map(len, x[0].x)), [6, 10, 20, 32])
        self.assertTrue(all(t <= 12000 for t in x[0].x[2][10:]))
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            m.features(m.MISSING, m.LOWER, "Dragon", 985, 2, 0, 3000)
        with self.assertRaisesRegex(ValueError, "strictly precede"):
            m.study([a, replace(b, game=replace(b.game, event=m.EVENTS[1]))], {})

    def test_fit_penalty_and_unpenalized_intercept(self):
        p = m.fit([[1], [1], [1]], [0, 0, 1])
        self.assertAlmostEqual(p([1]), 1 / 3)
        self.assertAlmostEqual(p([-33]), 1 / 3)
        p = m.fit([[-1], [1]], [0, 1])
        self.assertGreater(p([1]), 0.5)
        beta = math.log(p([1]) / (1 - p([1])))
        # First-order condition for penalized summed log loss.
        self.assertAlmostEqual(8 * beta, 2 * (1 - p([1])))
        self.assertAlmostEqual(p([1]) + p([-1]), 1)
        with self.assertRaises(ValueError):
            m.fit([[0], [1]], [0, 0])

    def test_equal_weight_per_series(self):
        rows = [m.Row("", "A", 0, (), 0), m.Row("", "B", 0, (), 1), m.Row("", "B", 1, (), 1)]
        score = m.score(rows, [(0,) * 5] * 3)
        self.assertAlmostEqual(score["seriesLoss"]["count"], 0.5)
        self.assertAlmostEqual(score["pooledLoss"]["count"], 2 / 3)
        self.assertEqual(m.bootstrap([[0.1] * 5] * 2, 25)["count"], [0.0, 0.0])

    def test_public_derived_replay_matches_the_evaluation(self):
        data = json.loads(FIXTURE.read_text(encoding="utf-8"))
        report = data["primary"]
        self.assertEqual(data["revision"], m.REVISION)
        self.assertEqual(data["digests"], m.DIGESTS)
        self.assertFalse(data["historicalCue"])
        self.assertFalse(data["rolesAndShape"])
        self.assertEqual(report["gain"]["count"], -0.004299605)
        self.assertEqual(report["intervals"]["count"], [-0.009082373, 0.000006638])
        self.assertEqual(report["test"], dict(labeled=562, four=94, games=83, series=41, unknown=80))
        self.assertEqual(report["fit"]["labeled"], 579)
        for bins in report["calibration"].values():
            self.assertEqual(sum(b["n"] for b in bins), 562)
            self.assertEqual(sum(b["positive"] for b in bins), 94)
        records = data["replay"]["records"]
        self.assertEqual(len(records), 321)
        self.assertEqual(len({r["key"] for r in records}), 321)
        self.assertEqual(len({r["key"].split("-")[0] for r in records}), 83)
        self.assertEqual(data["pins"]["offGrid"], 6)
        cohort = []
        labeled = positive = 0
        for r in records:
            self.assertNotIn(None, r["cue"])
            self.assertEqual(len(r["estimates"]), 60 // data["replay"]["step"] - 1)
            self.assertTrue(all(f is None or len(f) == 10 for f in r["estimates"]))
            self.assertEqual(len(r["after"]), 10)
            self.assertEqual(len(r["cue"]), 10)
            self.assertEqual(m.cue_minute(r["spawn"]), r["minute"])
            moment = m.Moment(GAME, r["kind"], r["ordinal"], r["spawn"], r["cue"], r["after"])
            self.assertEqual(list(moment.site), r["site"])
            cohort.append(moment)
            for i in (0, 5):
                outcome = m.verdict(m.presence(r["after"][i : i + 5], r["site"], 3000))
                positive += outcome == 1
                labeled += outcome is not None
        self.assertEqual((positive, labeled), (94, 562))
        self.assertEqual(m.pairs(cohort, 3000), data["samples"][1]["pairs"])
        for check in data["variants"]:
            self.assertLess(check["gain"]["count"], 0.005)

    @unittest.skipUnless(os.environ.get("METIS_MOVEMENT_SNAPSHOTS"), "optional Gao et al. snapshot")
    def test_rebuild_from_pinned_source(self):
        from tools.movement import build

        build(Path(os.environ["METIS_MOVEMENT_SNAPSHOTS"]), FIXTURE, True)
