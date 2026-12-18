from collections import Counter
from dataclasses import replace
from datetime import datetime, timedelta
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from metis.closing_data import FixtureSet, Game, opening
from metis.role_transfer import ROLES
from tools.audit_closing import _missing_role, _project, controls, verify


_NOW = datetime(2025, 5, 15, 13)
_TYPES = ("model", "field", "team", "role", "comfort")


def game(ref, at, number=1, *, first=None, second=None, swap=False):
    teams = ("opponent", "ally") if swap else ("ally", "opponent")
    return Game(
        ref, at, "LCK", "15.9", number, teams, teams,
        (
            first or tuple(f"{ref}-1-{i}" for i in range(5)),
            second or tuple(f"{ref}-2-{i}" for i in range(5)),
        ),
        (
            tuple(f"{ref}-ban-1-{i}" for i in range(5)),
            tuple(f"{ref}-ban-2-{i}" for i in range(5)),
        ),
        (ROLES, ROLES),
        (("irrelevant",) * 5, ("irrelevant",) * 5),
    )


def singleton(value):
    return FixtureSet(value.at, (value,))


def current():
    return singleton(game(
        "current", _NOW,
        first=("F0", "F1", "F2", "Hidden first", "Also hidden"),
        second=("B", "J", "M", "S", "Hidden second"),
    ))


class ClosingAuditTests(unittest.TestCase):
    def test_controls_use_distinct_policy_and_exact_window(self):
        history = []
        for days in (5, 15, 42):
            top = "Boundary top" if days == 42 else "Role top"
            history.append(singleton(game(
                f"recent{days}", _NOW - timedelta(days=days),
                first=("B", "J", "Field bruiser", "S", top),
                second=(f"Z{days}B", f"Z{days}J", "M", f"Z{days}S", "F1"),
            )))
        for days in (60, 61, 62):
            history.append(singleton(game(
                f"old{days}", _NOW - timedelta(days=days),
                second=(f"oldbot{days}", "Team carry", "M", f"oldsup{days}",
                        "F0" if days == 62 else "Team top"),
            )))
        op = opening(current(), 0)
        expected = {
            "field": ["Field bruiser", "Role top"],
            "team": ["Team carry", "Team top"],
            "role": ["Role top", "Boundary top"],
            "comfort": ["Team top", "Role top"],
        }
        self.assertEqual(controls(history, op), expected)
        renamed = [
            replace(fixture, maps=tuple(replace(g, players=None) for g in fixture.maps))
            for fixture in history
        ]
        self.assertEqual(controls(renamed, op), expected)
        missing = [replace(f, maps=(replace(f.maps[0], roles=((), ())),)) for f in history]
        without_roles = controls(missing, op)
        self.assertEqual(without_roles["field"], expected["field"])
        self.assertEqual(without_roles["team"], expected["team"])
        self.assertEqual(without_roles["role"], expected["field"])
        self.assertEqual(without_roles["comfort"], expected["field"])

    def test_role_marginal_ties_and_older_observations(self):
        picks = ("A", "B", "C", "D")
        self.assertEqual(_missing_role(picks, Counter(), Counter()), "bot")
        older = Counter({(name, role): 7 for name, role in zip(picks, ROLES)})
        self.assertEqual(_missing_role(picks, Counter(), older), "top")

    def test_prior_boundary_duplication_and_own_fixture(self):
        op = opening(current(), 0)
        historical = singleton(game("usable", _NOW - timedelta(hours=6)))
        self.assertTrue(controls([historical], op)["field"])
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            controls([historical, historical], op)
        not_ready = singleton(game("late", historical.cutoff + timedelta(microseconds=1)))
        with self.assertRaisesRegex(ValueError, "not ready"):
            controls([not_ready], op)
        with self.assertRaisesRegex(ValueError, "belongs"):
            controls([current()], op)

    def test_projection_with_swapped_seats_ignores_later_actions_and_players(self):
        start = game("start", _NOW)
        middle = game("middle", _NOW + timedelta(hours=1), number=2, swap=True)
        end = game("end", _NOW + timedelta(hours=2), number=3)
        fixture = FixtureSet(_NOW, (start, middle, end), best_of=3)
        op = _project(fixture, 1)
        self.assertEqual(op, opening(fixture, 1))
        self.assertEqual(op.previous_bans, (start.bans[1], start.bans[0]))
        self.assertEqual(op.locked, frozenset(start.picks[0] + start.picks[1]))
        self.assertTrue(op.locked.isdisjoint(op.previous_bans[0]))
        altered_middle = replace(
            middle,
            roles=None,
            players=None,
            picks=(middle.picks[0][:3] + ("a", "b"), middle.picks[1][:4] + ("c",)),
        )
        altered = replace(
            fixture,
            maps=(replace(start, players=None, roles=None), altered_middle, None),
            best_of=None,
        )
        self.assertEqual(_project(altered, 1), op)
        self.assertEqual(opening(altered, 1), op)

    def test_earlier_bans_expire_and_later_picks_stay_eligible(self):
        before = game("before", _NOW)
        now = replace(current().maps[0], number=2)
        op = _project(FixtureSet(_NOW, (before, now), best_of=3), 1)
        prior_map = game(
            "historical", _NOW - timedelta(days=2),
            first=("B", "J", "M", "S", before.picks[0][0]),
            second=("F0", "F1", "F2", before.bans[0][0], now.picks[0][3]),
        )
        expected = sorted([before.bans[0][0], now.picks[0][3]])
        shortlists = controls([singleton(prior_map)], op)
        for names in shortlists.values():
            self.assertEqual(set(names), set(expected))

    def test_verifier_checks_all_legality_and_only_samples_controls(self):
        later = singleton(game("later", _NOW + timedelta(hours=1)))
        fixtures = [current(), later]
        rows = [{"ref": f.maps[0].ref, "tips": {key: [] for key in _TYPES}} for f in fixtures]
        with TemporaryDirectory() as tmp, patch(
            "tools.audit_closing.closing_data.load",
            side_effect=lambda directory, year, *, targets: (
                fixtures if year == 2025 else [], {}
            ),
        ) as loader:
            path = Path(tmp) / "forecasts.json"

            def run():
                path.write_text(json.dumps({"rows": rows}), encoding="utf8")
                return verify(Path(tmp), path, cohort="development", stride=2)

            self.assertEqual(
                run(), {"cohort": "development", "legal_rows": 2, "control_rows": 1},
            )
            self.assertEqual(
                [(call.args[1], call.kwargs["targets"]) for call in loader.call_args_list],
                [(2024, False), (2025, False)],
            )
            unlocked_but_unseen = current().maps[0].picks[0][3]
            rows[1]["tips"]["model"] = [unlocked_but_unseen]
            with self.assertRaisesRegex(ValueError, "later model has an invalid shortlist"):
                run()
            rows[1]["tips"]["model"] = []
            rows.reverse()
            with self.assertRaisesRegex(ValueError, "chronological order"):
                run()


if __name__ == "__main__":
    unittest.main()
