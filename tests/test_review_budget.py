from collections import Counter
from datetime import datetime, timedelta
import unittest
from unittest.mock import patch

from metis.draft import completions
from metis.review_budget import (
    History, Map, Prefix, ROLES, SeatScore, approve, audit_league, intervals, lab_pool,
    primary_summary, summarize,
)
from metis.role_transfer import Draft, Fixture, Pick


def suggestions():
    baseline = dict(bot={"a"}, jng={"b"}, mid={"c"}, sup=set(), top={"top-existing"})
    full = {role: set(champs) for role, champs in baseline.items()}
    full["sup"].update({"supp-new1", "supp-new2", "supp-new3", "supp-blocked"})
    full["top"].add("top-new")
    full["mid"].add("mid-new")
    date = datetime(2026, 1, 1)
    meta = {(champion, role): i for i, (champion, role) in enumerate(
        [("supp-new2", "sup"), ("supp-new3", "sup"), ("supp-new1", "sup"),
         ("top-new", "top"), ("supp-blocked", "sup"), ("mid-new", "mid")])}
    latest = dict.fromkeys(meta, date)
    return baseline, full, meta, latest


def make_map(game_id, date, first, second, number=1):
    fixture = Fixture(game_id, "LCS", "", date, "patch", number, ("A", "B"),
                      (("A", "a"), ("B", "b")), True)
    picks = tuple(Pick(champion, role, team) for team, champs in (("a", first), ("b", second))
                  for champion, role in zip(champs, ROLES))
    lineups = {team: tuple(team + role for role in ROLES) for team in ("a", "b")}
    rows = tuple(dict(team_id=team, side=side, **{f"pick{i}": c for i, c in enumerate(champs, 1)},
                      **{f"ban{i}": f"{team}-ban{i}" for i in range(1, 6)})
                 for team, side, champs in (("a", "Blue", first), ("b", "Red", second)))
    return Map(Draft(fixture, picks, frozenset(), lineups), rows)


class ReviewBudgetTests(unittest.TestCase):
    def test_review_changes_availability_and_respects_denials_and_budget(self):
        baseline, full, meta, latest = suggestions()
        prefix = Prefix(("a", "b", "c"), frozenset({"a", "b", "c", "supp-blocked"}))
        reviewed, entries = approve(prefix, baseline, full, latest, meta, "role_availability")
        self.assertEqual(entries, [("supp-new1", "sup"), ("top-new", "top"), ("supp-new3", "sup")])
        self.assertEqual(baseline["sup"], set())
        self.assertEqual(len(completions(prefix.opened, lab_pool(reviewed), prefix.denied)), 4)
        self.assertEqual(len(completions(prefix.opened, lab_pool(full), prefix.denied)), 6)

    def test_unassignable_opener_never_gets_a_shortlist(self):
        baseline, full, meta, latest = suggestions()
        prefix = Prefix(("a", "b", "unknown"), frozenset({"a", "b", "unknown"}))
        for method in ("role_availability", "recent_start", "domestic_meta"):
            reviewed, entries = approve(prefix, baseline, full, latest, meta, method)
            self.assertEqual(reviewed, baseline)
            self.assertEqual(entries, [])

    def test_current_series_only_supplies_locks_and_later_bans_are_hidden(self):
        cutoff = datetime(2026, 9, 1)
        earlier = make_map("earlier", cutoff - timedelta(days=10), "ABCDE", "FGHIJ")
        current = make_map("current", cutoff, "KLMNO", "PQRST")
        next_map = make_map("next", cutoff + timedelta(hours=1), "UVWXY", "12345", 2)
        with patch("metis.review_budget.score_seat", return_value=None) as mock:
            audit_league([[earlier], [current, next_map]], Counter())
        for call in mock.call_args_list:
            history, _, _, prefix, freeze = call.args
            self.assertNotIn("a-ban4", prefix.denied)
            self.assertNotIn("b-ban5", prefix.denied)
            self.assertEqual(history.team_starts["a", "K"], 0)
            self.assertEqual(history.team_starts["a", "A"], 1)
            self.assertEqual(freeze, cutoff)
        later_prefix = mock.call_args_list[-1].args[3]
        self.assertTrue(set("KLMNOPQRST") <= later_prefix.denied)

    def test_public_pick_bypasses_only_team_threshold(self):
        history = History()
        earlier = make_map("earlier", datetime(2026, 8, 1), "ABCDE", "FGHIJ")
        history.add([earlier])
        lineup = earlier.draft.lineups["a"]
        baseline, full, _ = history.pools("a", lineup, ("A", "F"))
        self.assertEqual(baseline["bot"], {"A"})
        self.assertEqual(baseline["top"], set())
        self.assertEqual(full["top"], {"E"})
        self.assertNotIn("F", set.union(*full.values()))

    def test_rescue_and_cost_use_full_expansion_denominators(self):
        example = SeatScore("blue", "ok", False, True, (2, 4, 3, 4, 8),
                            (False, True, True, False, True), (3, 3, 3))
        missing = SeatScore("red", "stale", False, False, (), (), ())
        games = [[example, missing] for _ in range(20)]
        summary = summarize(games)
        self.assertEqual(summary["seats"], 40)
        self.assertEqual(summary["roster_evaluable"], 20)
        proposal = summary["methods"]["role_availability"]
        self.assertEqual(proposal["rescue_fraction"], 1.0)
        self.assertEqual(proposal["added_pairs_fraction"], 1 / 3)
        primary = primary_summary(summary, {"LCS": games})
        self.assertEqual(primary["status"], "fail")
        self.assertEqual(primary["dominated_by"], ["domestic_meta"])
        self.assertEqual(intervals({"LCS": games}, 100)["rescue_fraction"],
                         {"replicates": 100, "lower95": 1.0, "upper95": 1.0})


if __name__ == "__main__":
    unittest.main()
