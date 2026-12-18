import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from metis import reserve_forecast as reserve
from metis.role_transfer import Draft, Fixture, Observation, Pick, ROLES, object_sha256


ROOT = Path(__file__).resolve().parents[1]
FROZEN_DIGEST = "b88179d554add90c96d419186151cfe5cd7112b99f3f506ffeb6f717b2ac2f15"
LINEUP = ("bot-player", "jungle-player", "mid-player", "support-player", "top-player")
RIVAL = tuple(f"rival-{role}" for role in ROLES)


def draft(series, number, picks=(), *, bans=(), lineup=LINEUP, league="LCS"):
    date = reserve.CUTOFF.replace(day=series, hour=number)
    fixture = Fixture(
        f"{league}-{series}-{number}", league, "Summer", date, "16.17", number,
        ("Alpha", "Beta"), (("Alpha", "a"), ("Beta", "b")), True,
    )
    return Draft(fixture, picks, frozenset(bans), {"a": lineup, "b": RIVAL})


class ReserveForecastTests(unittest.TestCase):
    def test_rows_outside_window_never_enter_forecast_projection(self):
        with patch.object(reserve, "csv_rows", return_value=iter([
            {"league": "LCS", "date": "2026-08-31T09:00:00", "safe": "prior"},
            # The absent projected field would fail if this row crossed the boundary.
            {"league": "LCS", "date": "2026-09-01T00:00:00"},
            {"league": "MSI", "date": "2026-07-01T00:00:00"},
        ])):
            rows = list(reserve.scoped_rows(
                Path("unused"), {"LCS"}, reserve.HISTORY_START, reserve.CUTOFF, ("safe",)
            ))
        self.assertEqual(rows, [{"safe": "prior"}])

    def test_manifest_mismatch_rejects_before_reading_any_drafts(self):
        with patch.object(reserve, "read_window") as reader:
            with self.assertRaisesRegex(ValueError, "locked digest"):
                reserve.evaluate(Path("unused"), {"teams": []})
        reader.assert_not_called()

    def test_two_team_games_and_one_exact_player_role_make_normal_pool(self):
        def prior(series, picks, league="LCS"):
            fixture = draft(series, 1, picks, league=league)
            early = fixture.fixture
            early = Fixture(
                early.game_id, early.league, early.split, early.date.replace(month=8), early.patch,
                early.number, early.pair, early.teams, early.valid,
            )
            return Observation((Draft(early, picks, fixture.bans, fixture.lineups),))

        results = reserve.ranked_candidates([
            prior(1, (Pick("Jayce", "top", "a"), Pick("Lux", "mid", "a"))),
            prior(2, (Pick("Jayce", "mid", "a"),)),
            prior(3, (Pick("Lux", "mid", "b"), Pick("Blitzcrank", "sup", "b")), league="LCK"),
        ])
        team = next(row for row in results if row["team"] == "Alpha")
        keys = {(row["champion"], row["role"]): row for row in team["candidates"]}
        self.assertNotIn(("Jayce", "top"), keys)
        self.assertNotIn(("Jayce", "mid"), keys)
        self.assertEqual(keys["Lux", "mid"]["player_role_games"], 1)
        self.assertIn(("Blitzcrank", "sup"), keys)

    def test_opportunities_exclude_bans_prior_picks_and_player_change(self):
        pick = Pick("Jayce", "top", "a")
        rival_pick = Pick("Jayce", "mid", "b")
        holdout = [
            Observation((draft(1, 1, (rival_pick,)), draft(1, 2))),
            Observation((draft(2, 1, bans=("Jayce",)), draft(2, 2, (pick,)))),
            Observation((draft(3, 1, lineup=(*LINEUP[:-1], "substitute")),)),
        ]
        candidate = {
            "champion": "Jayce", "role": "top", "player": "top-player",
            "regional_patches": ["16.17"],
        }
        maps = reserve.team_maps(holdout)["a"]
        result, picked = reserve.candidate_outcome(candidate, maps, LINEUP)
        self.assertEqual(result["opportunity_maps"], 2)
        self.assertEqual(result["opportunity_series"], 2)
        self.assertEqual(result["same_patch_opportunity_series"], 2)
        self.assertEqual(result["excluded_maps"], {
            "banned": 1, "fearless_lock": 1, "player_role_mismatch": 1,
        })
        self.assertEqual(len(picked), 1)
        self.assertEqual(reserve.status(True, result), "hit")
        self.assertEqual(reserve.status(False, result), "miss")
        first_only, _ = reserve.candidate_outcome(candidate, maps, LINEUP, first_only=True)
        self.assertEqual(first_only["opportunity_series"], 1)
        self.assertEqual(reserve.status(True, first_only), "unresolved")

    def test_public_aggregate_regression(self):
        report = json.loads((ROOT / "metis/public/reserves.json").read_text(encoding="utf-8"))
        self.assertEqual(report["forecast_sha256"], FROZEN_DIGEST)
        self.assertEqual(reserve.FROZEN_DIGEST, FROZEN_DIGEST)
        self.assertEqual(report["provenance"]["protocol_sha256"],
                         reserve.file_sha256(ROOT / "docs/RESERVE_PROTOCOL.md"))
        self.assertEqual(report["registered_candidates"], 1479)
        self.assertEqual(report["holdout_coverage"]["LCS"]["valid_games"], 47)
        self.assertEqual(report["holdout_coverage"]["LCS"]["valid_series"], 14)
        self.assertTrue(report["promotion"]["promoted"])
        for method, expectations in zip(reserve.METHODS, [
            (32, 13, 11, 8, 74), (32, 10, 14, 8, 77),
            (32, 10, 16, 6, 77), (0, 0, 0, 0, 87),
        ]):
            counts = report["primary"]["methods"][method]
            self.assertEqual(tuple(counts[name] for name in
                                   ("queued", "hit", "false_alarm", "queued_unresolved", "miss")),
                             expectations)
        cloud9 = next(card for card in report["scout_cards"] if card["team"] == "Cloud9")
        self.assertEqual([row["before"]["champion"] for row in cloud9["queue"]],
                         ["Jayce", "Naafiri", "Milio", "Ahri"])
        self.assertEqual([row["reveal"]["status"] for row in cloud9["queue"]],
                         ["hit", "hit", "false_alarm", "false_alarm"])

    @unittest.skipUnless(os.environ.get("METIS_RESERVE_SNAPSHOTS"),
                         "requires pinned local ChainCC snapshots")
    def test_reproduce_using_pinned_snapshots(self):
        directory = Path(os.environ["METIS_RESERVE_SNAPSHOTS"])
        manifest = reserve.freeze(directory)
        self.assertEqual(object_sha256(manifest), FROZEN_DIGEST)
        report = reserve.evaluate(directory, manifest)
        expected = json.loads((ROOT / "metis/public/reserves.json").read_text(encoding="utf-8"))
        self.assertEqual(report, expected)
