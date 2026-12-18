from dataclasses import replace
from datetime import timedelta
import os
from pathlib import Path
import unittest

from metis.closing_data import FixtureSet, opening
from tools.audit_challenge_drafts import (
    ControlHistory,
    METHODS,
    draft_issue,
    grade,
    ready_history,
    run,
)
from tools.audit_closing import _project
from test_audit_closing import _NOW, game, singleton


class ChallengersDraftAuditTests(unittest.TestCase):
    def test_embargo_applies_to_last_map_and_includes_boundary(self):
        first = game("past", _NOW - timedelta(hours=7))
        last = game("boundary", _NOW - timedelta(hours=6), 2)
        admitted = FixtureSet(first.at, (first, last))
        late = replace(
            admitted, maps=(first, replace(last, at=last.at + timedelta(seconds=1)))
        )
        self.assertEqual(ready_history([late, admitted], _NOW), [admitted])

    def test_quarantine_catches_earlier_pick_reused_as_a_ban(self):
        first = game("first", _NOW)
        second = game("second", _NOW + timedelta(hours=1), 2)
        bad = replace(
            second, bans=(second.bans[0], (*second.bans[1][:4], first.picks[0][0]))
        )
        self.assertEqual(draft_issue(FixtureSet(_NOW, (first, second))), "")
        self.assertEqual(
            draft_issue(FixtureSet(_NOW, (first, bad))), "ban of earlier lock"
        )

    def test_shortlists_keep_expired_bans_and_ignore_hidden_actions_and_roles(self):
        earlier = game("earlier", _NOW)
        game_two = game(
            "two",
            _NOW + timedelta(hours=1),
            number=2,
            swap=True,
            first=("First", "Second", "Third", "Known hidden", "Unknown hidden"),
            second=("B", "J", "M", "S", "Other unknown"),
        )
        fixture = FixtureSet(_NOW, (earlier, game_two))
        expired = earlier.bans[1][0]
        retained = earlier.picks[0][0]
        now_banned = game_two.bans[0][0]
        past = [
            singleton(
                game(
                    "history",
                    _NOW - timedelta(days=42),
                    first=("B", "J", "M", "S", "Known hidden"),
                    second=("First", "Second", "Third", "Spare", expired),
                )
            ),
            singleton(
                game(
                    "older",
                    _NOW - timedelta(days=43),
                    first=("B", "J", "M", "S", now_banned),
                    second=("First", "Second", "Third", "Spare", retained),
                )
            ),
        ]
        op = _project(fixture, 1)
        self.assertEqual(op, opening(fixture, 1))
        self.assertEqual(op.previous_bans, (earlier.bans[1], earlier.bans[0]))
        counts = ControlHistory(past, _NOW, op.teams)
        pool, controls = counts.rankings(op)
        self.assertEqual(pool, sorted(["Known hidden", "Spare", expired]))
        self.assertEqual(controls["field"], ["Spare", "Known hidden", expired])
        self.assertEqual(controls["role"], ["Known hidden", expired, "Spare"])
        changed = replace(
            game_two,
            roles=None,
            players=None,
            picks=((*game_two.picks[0][:3], "X", "Y"), (*game_two.picks[1][:4], "Z")),
        )
        changed_fixture = FixtureSet(_NOW, (earlier, changed, None))
        self.assertEqual(_project(changed_fixture, 1), op)
        self.assertEqual(opening(changed_fixture, 1), op)
        self.assertEqual(
            counts.rankings(_project(changed_fixture, 1)), (pool, controls)
        )

    def test_denial_and_extra_slot_do_not_refill_primary(self):
        self.assertEqual(
            grade(["A", "B"], "C", ["A", "B", "C"]),
            dict(
                hit=0,
                first=0,
                taken=2,
                prepared=1,
                denied=1,
                callable=1,
                added=1,
            ),
        )
        self.assertEqual(
            grade(["A", "B"], "C", ["A", "C", "B"]),
            dict(
                hit=1,
                first=0,
                taken=1,
                prepared=1,
                denied=1,
                callable=0,
                added=0,
            ),
        )
        self.assertEqual(grade(["A", "B"], None, ["A", "C", "B"])["prepared"], 0)

    def test_optional_full_public_replay(self):
        env = (
            "METIS_CHALLENGE_CALENDAR",
            "METIS_CHALLENGE_SNAPSHOTS",
            "METIS_CHALLENGE_EARLIER",
            "METIS_CHALLENGE_RESULTS",
        )
        if not all(os.environ.get(var) for var in env):
            self.skipTest(
                "Set "
                + ", ".join(env)
                + " to the pinned public inputs and local reveal."
            )
        calendar, snapshots, earlier, results = (Path(os.environ[var]) for var in env)
        ledger = (
            Path(__file__).resolve().parents[1] / "metis/open/challenge-forecasts.json"
        )
        report = run(calendar, snapshots, earlier, ledger, results)
        self.assertEqual((report["fixtures"], report["maps"]), (279, 745))
        self.assertEqual(report["map_history"], [4493, 7381])
        self.assertEqual(report["quality"]["missing ban"], 16)
        self.assertEqual(report["quality"]["repeated action"], 4)
        self.assertEqual(
            [report["methods"][m]["hit"] for m in METHODS], [253, 42, 55, 167, 183]
        )
        self.assertEqual(
            [report["methods"][m]["added"] for m in METHODS], [27, 6, 10, 29, 12]
        )
