import json
import math
from pathlib import Path
import unittest
from datetime import date

from metis import tactics


BLUE = ("Ornn", "Vi", "Orianna", "Varus", "Rell")
RED = ("Gwen", "Graves", "Kassadin", "Jinx", "Janna")


def game(day, blue="A", red="B", number=1, outcome=1, score=1):
    return tactics.Game("LEC", date.fromisoformat(day), blue, red, "", number,
                        outcome, None, score, None)


def series(*games):
    return tactics.Series("LEC", games)


class TacticsTests(unittest.TestCase):
    def test_score_is_symmetric_and_invariant_to_pick_order(self):
        gap = tactics.river_difference(BLUE, RED)
        self.assertGreater(gap, 0)
        self.assertEqual(gap, -tactics.river_difference(RED, BLUE))
        self.assertEqual(gap, tactics.river_difference(BLUE[::-1], RED[::-1]))

    def test_team_rows_count_each_objective_once_without_imputation(self):
        blue = dict(game_id="1", league="LEC", date="2026-06-14", side="Blue", team_name="A",
                    firstdragon="TRUE", dragons="2", game_number="1",
                    **{f"pick{i}": name for i, name in enumerate(BLUE, 1)})
        red = dict(blue, side="Red", team_name="B", firstdragon="FALSE", dragons="1",
                   **{f"pick{i}": name for i, name in enumerate(RED, 1)})
        columns = tactics.column_names(list(blue))
        match = tactics.paired([red, blue], columns)
        self.assertEqual(match.outcome, 1)
        self.assertEqual(match.score, tactics.river_difference(BLUE, RED))
        self.assertIsNone(tactics.paired([dict(blue, firstdragon=""), red], columns).outcome)
        self.assertIsNone(tactics.paired([blue, dict(red, firstdragon="TRUE")], columns).outcome)
        self.assertIsNone(tactics.paired([dict(blue, dragons="0"), red], columns).outcome)
        unknown = tactics.paired([dict(blue, pick5="Unknown"), red], columns)
        self.assertEqual(unknown.outcome, 1)
        self.assertEqual(unknown.draft_issue, "unknownChampion")
        with self.assertRaisesRegex(ValueError, "invalidRowsOrSides"):
            tactics.paired([red, blue, blue], columns)

    def test_adjacent_side_swap_groups_whole_series_at_cutoff(self):
        before = game("2026-06-30")
        after = game("2026-07-01", blue="B", red="A", number=2)
        groups = list(tactics.series_groups([after, before], explicit=False, numbered=True))
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0][1], "crossesBoundary")
        self.assertEqual(list(tactics.series_groups([after], False, True))[0][1], "invalidSeriesGameNumbers")

    def test_history_uses_prior_series_and_remains_frozen_after_cutoff(self):
        stages = tactics.build_rows([
            series(game("2026-02-12", score=None)),
            series(game("2026-03-10"), game("2026-03-10", blue="B", red="A", number=2, outcome=0)),
            series(game("2026-03-11", outcome=0)),
            series(game("2026-06-30", outcome=0)),
            series(game("2026-07-04", outcome=0)),
            series(game("2026-07-08", outcome=0)),
        ])
        one, two, next_day, _ = stages["fit"]
        self.assertAlmostEqual(one.prior, 1/11)
        self.assertAlmostEqual(two.prior, -1/11)
        self.assertAlmostEqual(next_day.prior, 1/11)
        first, later = stages["holdout"]
        self.assertAlmostEqual(first.prior, 2/14)
        self.assertEqual(first.prior, later.prior)

    def test_logistic_fit_learns_direction_and_produces_finite_extreme_losses(self):
        rows = [tactics.Row(str(i), "LEC", date(2026, 6, 1), 0, (-1)**i, int(i % 2 == 0))
                for i in range(20)]
        fitted = tactics.fit(rows, checks=True)
        self.assertAlmostEqual(fitted[0], 0)
        self.assertGreater(fitted[2], 0)
        self.assertTrue(math.isfinite(tactics.log_loss(10**6, 1)))
        self.assertTrue(math.isfinite(tactics.log_loss(-10**6, 1)))

    def test_series_bootstrap_keeps_paired_games_in_one_cluster(self):
        day = date(2026, 7, 1)
        rows = [tactics.Row(str(i//2), "LEC", day, 0, 1, 1) for i in range(4)]
        interval, units = tactics.bootstrap(rows, [1, -1, 2, -2], draws=100)
        self.assertEqual((interval, units), ([0, 0], 2))

    def test_checked_in_aggregate_keeps_counts_and_margin_consistent(self):
        path = Path(__file__).resolve().parents[1] / "metis/public/tactics.json"
        result = json.loads(path.read_text(encoding="utf-8"))
        heldout = result["sample"]["holdout"]
        self.assertEqual(result["status"], "evaluated")
        self.assertEqual(sum(result["observed"].values()), heldout["games"])
        self.assertEqual(heldout["blue"] + heldout["red"], heldout["games"])
        self.assertEqual(result["primary"]["margin"], tactics.MARGIN)
        self.assertEqual(result["decision"], "below_useful_margin")
        self.assertLess(result["primary"]["interval"][1], tactics.MARGIN)
