import json
from math import isclose
import os
from pathlib import Path
import unittest

from metis import resources
from metis.role_transfer import Fixture, Series, file_sha256


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "metis" / "public" / "resources.json"


def row(series, champion, value, player="player", league="LCS", team="team"):
    return resources.Resource(series, "2026-05-01", league, team, team, "16.9", "top", player,
                              champion, (float(value),) * 6, None)


def player_stats(first, increment):
    return dict(zip(resources.FIELDS10 + resources.FIELDS15 + ("earnedgold",),
                    (first,) * 3 + (first + increment,) * 3 + (first * 2,)))


class ResourceTests(unittest.TestCase):
    def test_shares_use_teammate_totals_and_five_minute_increment(self):
        players = [player_stats(20, 5)] * 4 + [player_stats(60, 20)]
        vectors = resources.team_shares(players)
        early, final = vectors[-1]
        self.assertTrue(all(isclose(value, 300 / 7) for value in early[:3]))
        self.assertEqual(early[3:], (50, 50, 50))
        self.assertTrue(isclose(final, 300 / 7))
        for coordinate in zip(*(vector for vector, _ in vectors)):
            self.assertTrue(isclose(sum(coordinate), 100))

    def test_incomplete_or_invalid_early_vector_excludes_map(self):
        self.assertIsNone(resources.team_shares([player_stats(20, 5)] * 4))
        self.assertIsNone(resources.team_shares([player_stats(20, 5)] * 4 + [player_stats(20, -1)]))
        self.assertIsNone(resources.team_shares([player_stats(20, 0)] * 5))
        self.assertIsNone(resources.team_shares([{}] * 5))

    def test_missing_earned_gold_leaves_early_resources_usable(self):
        missing = player_stats(20, 5)
        del missing["earnedgold"]
        vectors = resources.team_shares([player_stats(20, 5)] * 4 + [missing])
        self.assertTrue(all(final is None for _, final in vectors))

    def test_player_baseline_excludes_entire_series_and_focal_champion(self):
        target = row("s1", "A", 30)
        fit = resources.ResourceFit((
            target, row("s1", "B", 100), row("s2", "A", 99), row("s3", "B", 50),
            row("s3", "A", 50, player="elsewhere"),
        ))
        role = (99 + 50) / 2
        self.assertTrue(isclose(fit.player(target, leave_series=True)[0], (6 * role + 50) / 7))
        self.assertNotEqual(fit.player(target), fit.player(target, leave_series=True))

    def test_series_weighting_and_distinct_organization_gate(self):
        observations = [row("s1", "A", 30)] * 8 + [row("s2", "A", 20)]
        fit = resources.ResourceFit(observations)
        self.assertEqual(fit.role(("LCS", "top"))[0], 25)
        self.assertEqual(fit.profiles["top", "A"]["series"], 2)
        self.assertFalse(fit.supported(("top", "A")))
        observations = [row(f"s{i}", "B", 20, team=f"team{i % 4}") for i in range(12)]
        fit = resources.ResourceFit(observations)
        self.assertTrue(fit.supported(("top", "B")))

    def test_window_leaves_entire_boundary_series_out(self):
        date = resources.DATES[0]
        game1 = Fixture("one", "LCS", "2", date.replace(day=12, hour=22), "16.11",
                        1, ("A", "B"), (("A", "1"), ("B", "2")), True)
        game2 = Fixture("two", "LCS", "2", date.replace(hour=1), "16.11",
                        2, ("A", "B"), (("A", "1"), ("B", "2")), True)
        crossing = resources.ResourceSeries(Series((game1, game2)), (), 2)
        self.assertFalse(resources.rows_in_window([crossing], resources.START, date))
        self.assertFalse(resources.rows_in_window([crossing], date, resources.DATES[1]))

    def test_pair_gate_checks_coordinate_and_cloud9_stability_independently(self):
        gap = {"centered": (0,) * 6, "controlled": (0, 0, 0, 0, 0, 1.51)}
        self.assertFalse(resources.close(gap))
        observations = []
        for i in range(12):
            observations.append(row(f"s{i}", "A", 20, team=f"team{i % 4}"))
            observations.append(row(f"s{i}", "B", 20, team=f"team{i % 4}"))
        fit = resources.ResourceFit(observations)
        result = resources.card(fit, fit, "Cloud9", "top", "player", ("A", "B"))
        self.assertEqual(result["status"], "observed-close")
        self.assertFalse(result["playerComparisonVerified"])
        self.assertEqual(result["samples"]["A"]["playerTeam"]["series"], 0)

    def test_fixture_records_frozen_protocol_and_independent_evaluation(self):
        fixture = json.loads(FIXTURE.read_text())
        self.assertEqual(fixture["provenance"]["protocol_sha256"], file_sha256(resources.PROTOCOL))
        self.assertEqual(set(fixture["snapshots"]), {"2026-06-13", "2026-09-01"})
        for snapshot in fixture["snapshots"].values():
            for item in snapshot["validation"].values():
                all_roles = item["all"]
                self.assertLessEqual(all_roles["series"], snapshot["coverage"]["holdout"]["series"])
                self.assertEqual(all_roles["series"],
                                 all_roles["seriesWins"] + all_roles["seriesLosses"] + all_roles["seriesTies"])
        self.assertEqual(fixture["snapshots"]["2026-06-13"]["cards"]["twisted-fate-mid"]["player"], "apa")

    @unittest.skipUnless(os.getenv("METIS_RESOURCE_SNAPSHOTS"), "Pinned public files required for replay")
    def test_replay_matches_checked_in_fixture(self):
        directory = Path(os.environ["METIS_RESOURCE_SNAPSHOTS"])
        self.assertEqual(resources.build(directory), json.loads(FIXTURE.read_text()))


if __name__ == "__main__":
    unittest.main()
