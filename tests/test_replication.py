import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from metis import replication as study
from metis import reserve_forecast as reserve
from metis.role_transfer import Draft, Fixture, Observation, Pick, ROLES, file_sha256


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "metis/public/replication.json"
CUTOFF = study.CUTOFFS[1]


def history_game(index, league, team_a, team_b, picks, *, patch_name="15.06", bans=()):
    date = CUTOFF.replace(month=3, day=index, hour=14)
    id_a, id_b = team_a.lower(), team_b.lower()
    names = tuple(sorted((team_a, team_b)))
    teams = tuple(sorted(((team_a, id_a), (team_b, id_b))))
    fixture = Fixture(f"game-{index}", league, "Spring", date, patch_name, 1, names, teams, True)
    lineups = {team: tuple(f"{team}-{role}" for role in ROLES) for team in (id_a, id_b)}
    draft = Draft(fixture, tuple(Pick(*pick) for pick in picks), frozenset(bans), lineups)
    return Observation((draft,))


class ReplicationTests(unittest.TestCase):
    def test_windows_are_non_overlapping(self):
        self.assertEqual(len(study.CUTOFFS), 4)
        self.assertEqual(study.HORIZON.days, 45)
        for left, right in zip(study.CUTOFFS, study.CUTOFFS[1:]):
            self.assertLessEqual(left + study.HORIZON, right)

    def test_partition_filters_before_touching_label_fields(self):
        records = [
            {"league": "LCK", "date": "2025-04-09T12:00:00", "champion": "prior"},
            {"league": "LCK", "date": "2025-04-10T00:00:00"},
            {"league": "MSI", "date": "2025-04-08T10:00:00"},
        ]
        with patch.object(reserve, "csv_rows", return_value=iter(records)):
            result = list(reserve.scoped_rows(Path("unused"), study.LEAGUES, study.HISTORY_START,
                                              CUTOFF, ("champion",)))
        self.assertEqual(result, [{"champion": "prior"}])

    def test_bad_manifest_stops_before_any_read(self):
        with patch.object(study, "read_window") as reader:
            with self.assertRaisesRegex(ValueError, "locked digest"):
                study.evaluate(Path("unused"), {"blocks": []})
        reader.assert_not_called()

    def test_prior_rebuild_must_match_before_reveal(self):
        manifest = {"blocks": []}
        with patch.object(study, "FROZEN_DIGEST", study.object_sha256(manifest)), \
                patch.object(study, "freeze", return_value={"blocks": ["mismatch"]}), \
                patch.object(study, "read_window") as reader:
            with self.assertRaisesRegex(ValueError, "reconstruction"):
                study.evaluate(Path("unused"), manifest)
        reader.assert_not_called()

    def test_original_rules_match_and_new_controls_have_distinct_eligibility(self):
        history = [
            history_game(1, "LCK", "Alpha", "Beta", [
                ("Lux", "mid", "alpha"), ("Jayce", "top", "alpha"),
                ("Bard", "sup", "alpha"), ("Vex", "mid", "beta"),
            ], patch_name="15.05"),
            history_game(2, "LCK", "Alpha", "Beta", [
                ("Jayce", "mid", "alpha"), ("Vex", "mid", "beta"),
            ], bans=("Lux",)),
            history_game(3, "LPL", "C", "D", [
                ("Bard", "sup", "c"), ("Sion", "top", "d"),
            ], patch_name="15.05"),
            history_game(4, "LEC", "E", "F", [
                ("Bard", "sup", "e"), ("Sion", "top", "f"),
            ], patch_name="15.07"),
            history_game(5, "LTA N", "G", "H", [
                ("Sion", "top", "g"), ("Zoe", "mid", "h"),
            ]),
        ]
        with patch.object(reserve, "TARGET", "LCK"), \
                patch.object(reserve, "RECENT", CUTOFF - study.RECENT):
            original = reserve.ranked_candidates(history)
        actual, _ = study.ranked_candidates(history, "LCK", CUTOFF)
        fields = ("champion", "role", "player", "regional_patches", *reserve.METHODS[:3])
        def projection(team):
            return [tuple(row[field] for field in fields) for row in team["candidates"]]

        self.assertEqual([projection(team) for team in original],
                         [projection(team) for team in actual])
        alpha = {row["champion"]: row for row in actual[0]["candidates"]}
        self.assertNotIn("Jayce", alpha)
        self.assertEqual({champion for champion, row in alpha.items() if "domestic_one_off" in row},
                         {"Bard", "Lux"})
        self.assertLess(alpha["Bard"]["regional_player"], alpha["Sion"]["regional_player"])
        self.assertLess(alpha["Sion"]["foreign_only"], alpha["Bard"]["foreign_only"])

    def test_score_matches_original_and_counts_blank_control_slots(self):
        history = [history_game(1, "LCK", "Alpha", "Beta", [("Lux", "mid", "alpha")])]
        teams, _ = study.ranked_candidates(history, "LCK", CUTOFF)
        maps = reserve.team_maps(history)
        outcome, _ = study.score(teams, maps)
        original, _ = reserve.score(teams, maps)
        for method in reserve.METHODS[:3]:
            for field in original["methods"][method].keys() & outcome[method].keys():
                self.assertEqual(outcome[method][field], original["methods"][method][field])
        self.assertEqual(outcome["domestic_one_off"]["hit"], 1)
        self.assertEqual(outcome["domestic_one_off"]["blank_slots"], 7)

    def test_public_aggregate_regression(self):
        report = json.loads(FIXTURE.read_text(encoding="utf-8"))
        self.assertEqual(report["forecast_sha256"], study.FROZEN_DIGEST)
        self.assertEqual(report["provenance"]["protocol_sha256"], file_sha256(study.PROTOCOL))
        self.assertEqual(len(report["periods"]), len(study.CUTOFFS))
        self.assertEqual(report["pooled"]["registered"], 14838)
        self.assertEqual(report["pooled"]["valid_series"], 394)
        self.assertEqual(report["pooled"]["valid_games"], 984)
        self.assertFalse(report["transport"]["passed"])
        self.assertEqual(report["transport"]["strict_period_wins"], ["2025-02-15", "2025-09-08"])
        self.assertEqual(study.hit_counts(report["pooled"]), {
            "regional_player": 228, "domestic_priority": 226, "one_off_recency": 180,
            "domestic_one_off": 222, "foreign_only": 228,
        })
        for method, counts in report["pooled"]["methods"].items():
            self.assertEqual(counts["queued"], sum(
                counts[key] for key in ("hit", "false_alarm", "queued_unresolved")
            ))
            self.assertEqual(counts["hit"] + counts["miss"], report["pooled"]["positive"])
            self.assertEqual(counts["hit"], sum(period["methods"][method]["hit"]
                                                for period in report["periods"]))

    @unittest.skipUnless(os.environ.get("METIS_REPLICATION_SNAPSHOTS"),
                         "requires pinned local ChainCC snapshots")
    def test_reproduce_from_pinned_snapshots(self):
        directory = Path(os.environ["METIS_REPLICATION_SNAPSHOTS"])
        manifest = study.freeze(directory)
        report = study.evaluate(directory, manifest)
        expected = json.loads(FIXTURE.read_text(encoding="utf-8"))
        self.assertEqual(report, expected)
