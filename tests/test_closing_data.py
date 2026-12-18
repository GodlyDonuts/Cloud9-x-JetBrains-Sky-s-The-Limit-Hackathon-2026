"""A published role or a hidden pick cannot be part of a live turn-17 input."""

from dataclasses import asdict, replace
from datetime import datetime, timedelta
import os
from pathlib import Path
import unittest

from metis.closing_data import (
    BASE,
    DEVELOPMENT,
    METADATA,
    TARGETS,
    Game,
    FixtureSet,
    match_schedule,
    opening,
    inventory,
    load,
)

START = datetime(2025, 1, 17, 10)
SOURCES = os.environ.get("METIS_CLOSING_SNAPSHOTS")


def game(number):
    def five(label):
        return tuple(f"{label}{number}_{i}" for i in range(5))

    teams = ("a", "b") if number % 2 else ("b", "a")
    return Game(
        f"game{number}",
        START + timedelta(hours=number - 1),
        "LCP",
        "15.01",
        number,
        teams,
        teams,
        (five("first"), five("second")),
        (five("left"), five("right")),
        (five("rolesA"), five("rolesB")),
        (five("peopleA"), five("peopleB")),
    )


class InformationTests(unittest.TestCase):
    def test_hidden_labels_prefix_only(self):
        series = FixtureSet(START, (game(1), game(2), game(3)), 3)
        current = game(2)
        changed = replace(
            current,
            picks=(
                current.picks[0][:3] + ("SECRET", "FIFTH"),
                current.picks[1][:4] + ("CLOSE",),
            ),
            roles=((), ()),
            players=((), ()),
        )
        alternate = replace(
            series, maps=(replace(game(1), roles=((), ()), players=((), ())), changed)
        )
        original = opening(series, 1)
        self.assertEqual(original, opening(alternate, 1))
        self.assertEqual(len(original.taken), 27)
        self.assertEqual(original.previous_bans, game(1).bans[::-1])
        self.assertEqual(original.first, current.picks[0][:3])
        self.assertEqual(original.second, current.picks[1][:4])
        self.assertTrue(
            original.taken.isdisjoint(
                original.previous_bans[0] + original.previous_bans[1]
            )
        )
        for key in [
            "roles",
            "players",
            "ending",
            "winner",
            "result",
            "games",
            "ready",
            "best_of",
            "at",
        ]:
            self.assertNotIn(key, asdict(original))
        with self.assertRaises(IndexError):
            opening(series, -1)
        self.assertEqual(series.ready, START + timedelta(hours=8))
        self.assertFalse(
            opening(replace(series, cutoff=START.replace(year=2024)), 1).locked
        )

    def test_fixture_inventory_has_no_draft_fields(self):
        self.assertFalse(set(TARGETS) & set(BASE + DEVELOPMENT))
        self.assertFalse(
            [
                n
                for n in METADATA
                if n.startswith(
                    ("ban", "pick", "champion", "player", "result", "game_in_match")
                )
            ]
        )
        rows = {
            "abc": [
                dict(
                    league="LCP",
                    date="2025-01-17 10:39:12",
                    game_number="1",
                    side=side,
                    team_name=team,
                    first_pick=first,
                )
                for side, team, first in [
                    ("Red", "Other", "FALSE"),
                    ("Blue", "PSG Talon", "TRUE"),
                ]
            ]
        }
        fixture = dict(
            league="LCP",
            game_number=1,
            game_id="one",
            flags=[],
            series_game_advantage=[0, 0],
            start_has_time=True,
            first_pick_team="TALON (Hong Kong Team)",
            second_pick_team="Other",
            scheduled_series_start_utc="2025-01-17T10:00:00Z",
            series_id="event",
            best_of=3,
        )
        later = dict(fixture, game_id="two", game_number=2)
        matches, missing = match_schedule(rows, [fixture, later])
        self.assertEqual(matches, {"abc": ("event", START, 3)})
        self.assertEqual(missing, [later])
        for bad in [
            [fixture, dict(fixture, game_id="copy")],
            [dict(fixture, flags=["remake"])],
            [fixture, fixture],
            [dict(fixture, scheduled_series_start_utc="2025-01-16T10:00:00Z")],
        ]:
            with self.assertRaises(ValueError):
                match_schedule(rows, bad)


@unittest.skipUnless(SOURCES, "Optional CC BY source tables and CC BY-SA calendar")
class ClosingDataTests(unittest.TestCase):
    def test_calendar(self):
        groups, summary = inventory(Path(SOURCES))
        self.assertEqual(len(groups), 191)
        self.assertEqual(summary["fearless"], {"LCP": 271, "LTA S": 164})
        self.assertEqual(summary["later"], {"LCP": 166, "LTA S": 108})
        self.assertEqual(summary["scheduled"], 468)
        self.assertEqual(summary["matched"], 467)
        self.assertEqual(
            summary["missing"], ["LCP/2025 Season/Season Kickoff_Week 2_4_1"]
        )

    def test_development_draft_columns(self):
        rows, _ = load(Path(SOURCES))
        examples = {g.ref: g for s in rows for g in s.maps}
        self.assertEqual(len(examples), 1835)
        for ref, finish in {
            "LOLTMNT01_252766": ("Wukong", "Miss Fortune", "Rell", "Sylas"),
            "LOLTMNT01_253007": ("Poppy", "Jhin", "Nautilus", "Ambessa"),
            "LOLTMNT01_252771": ("Galio", "K'Sante", "Lee Sin", "Gnar"),
            "11769-11769_game_5": ("Viego", "Volibear", "Aurora", "Bard"),
        }.items():
            f, s = examples[ref].picks
            self.assertEqual((s[3], f[3], f[4], s[4]), finish)
