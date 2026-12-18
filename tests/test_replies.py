"""Regression tests for prior-only S4 opportunities and replay support."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest
from unittest.mock import patch

from metis.catalog import CHAMPIONS
from metis.draft import ARCHIVE, history, snapshot
from metis.replies import (METHOD, PROTOCOL_SHA256, _benchmark_support, _rank, _series_rows,
                           _valid_series, benchmark, rank)


def record(series, at, game, actions, second="Liquid"):
    return dict(series=series, at=at, game=game, first="Cloud9", second=second,
                actions=list(actions), patch="26.11", side="red")


class ReplyTests(unittest.TestCase):
    def test_availability_uses_both_seats_locks_and_resets_bans(self):
        old = CHAMPIONS[:20]
        candidate = old[16]
        own = record("first", "2026-04-22 20:00", 1, old)
        subsequent = record("first", "2026-04-22 21:00", 2, CHAMPIONS[20:40])
        similar = record("other", "2026-05-02 20:00", 1, CHAMPIONS[40:60])

        prefix = subsequent["actions"][:16]
        candidates = [candidate, old[0], old[17]]
        rows = rank([similar, subsequent, own], "Liquid", [prefix], candidates)["rows"]
        data = {row["champion"]: row for row in rows}

        first_s4 = data[candidate]
        self.assertEqual(first_s4["factors"]["clubS4Open"], 2)
        self.assertEqual(first_s4["factors"]["clubS4Picks"], 1)
        self.assertEqual(first_s4["examples"]["support"]["at"], own["at"])
        self.assertEqual(first_s4["examples"]["counterexample"]["at"], similar["at"])
        # Ban appeared only in game one. It does not enter the next game's locks.
        self.assertEqual(data[old[0]]["factors"]["clubS4Open"], 2)
        self.assertEqual(data[old[17]]["factors"]["clubS4Open"], 2)
        with self.assertRaisesRegex(ValueError, "Fearless locks"):
            rank([], "Liquid", [old, prefix], [candidate])
        self.assertEqual(len(rank([], "Liquid", [old, prefix], [old[0]])["rows"]), 1)

    def test_current_draft_only_admits_visible_prefix(self):
        past = []
        games = [CHAMPIONS[:16]]
        candidates = CHAMPIONS[16:20]
        result = rank(past, "Liquid", games, candidates[::-1] + candidates[1:2])
        self.assertEqual([row["champion"] for row in result["rows"]], candidates)
        self.assertEqual(result["priorS4Games"], 0)
        self.assertTrue(all(row["examples"] == dict(support=None, counterexample=None)
                            for row in result["rows"]))
        for malformed in ([CHAMPIONS[:20]], [CHAMPIONS[:15]], [CHAMPIONS[:16]] * 2):
            with self.assertRaisesRegex(ValueError, "visible draft"):
                rank([], "Liquid", malformed, candidates)

    def test_replay_whole_series_and_prior_time_boundary(self):
        base = CHAMPIONS[:20]
        second = CHAMPIONS[20:40]
        archive = [
            record("older", "2026-05-30 21:00", 1, base),
            record("overlap", "2026-05-31 21:00", 1, base),
            record("overlap", "2026-06-01 00:30", 2, second),
            record("early", "2026-06-01 05:45", 1, base),
            record("test", "2026-06-01 06:00", 1, base),
            record("test", "2026-06-01 07:00", 2, second),
            record("later", "2026-06-02 06:00", 1, base),
        ]
        # Pick candidates independently of the hidden four actions.
        seen = []

        def observe(past, team, games, candidates):
            self.assertEqual(len(games[-1]), 16)
            tables, windows = _rank(past, team, games, candidates)
            seen.append(([g["series"] for g in past], len(games), tables))
            return tables, windows

        with patch("metis.replies._rank", side_effect=observe), patch(
                "metis.replies._benchmark_support", return_value=[CHAMPIONS[40]]):
            valid, rejected = _valid_series(archive)
            rows = list(_series_rows(valid))
            changed = deepcopy(archive)
            changed[4]["actions"][16:] = changed[4]["actions"][16:][::-1]
            self.assertEqual(len(list(_series_rows(_valid_series(changed)[0]))), len(rows))
        self.assertFalse(rejected)
        self.assertEqual([r["series"] for r in rows], ["early", "test", "test", "later"])
        self.assertEqual(seen[1][:2], (["older"], 1))
        self.assertEqual(seen[2][:2], (["older"], 2))
        self.assertEqual(seen[3][:2], (["older", "overlap", "overlap", "early", "test", "test"], 1))
        self.assertEqual(seen[1], seen[5])
        self.assertEqual(seen[2], seen[6])

    def test_june_catalog_case_uses_prior_analogues(self):
        idx = next(i for i, row in enumerate(ARCHIVE) if row["at"].startswith("2026-06-13")
                   and row["game"] == 3 and row["second"] == "Team Liquid")
        game = ARCHIVE[idx]
        games = snapshot(idx)
        prior = history(game["at"][:10])
        candidates = _benchmark_support(prior, game, games)
        result = rank(prior, game["second"], games, candidates)
        self.assertEqual(result["method"], METHOD)
        self.assertEqual(result["priorS4Games"], 17)
        self.assertEqual(result["priorS4Series"], 11)
        self.assertEqual(len(result["rows"]), 10)
        ambessa = next(row for row in result["rows"] if row["champion"] == "Ambessa")
        self.assertEqual(ambessa["examples"]["counterexample"]["picked"], "Sejuani")
        self.assertNotEqual(ambessa["examples"]["counterexample"]["series"], game["series"])

    def test_frozen_lcs_replay(self):
        protocol = Path(__file__).resolve().parents[1] / "docs" / "REPLY_PROTOCOL.md"
        self.assertEqual(sha256(protocol.read_bytes()).hexdigest(), PROTOCOL_SHA256)
        report = benchmark()
        primary = report["primary"]
        self.assertEqual((primary["games"], primary["series"], primary["supported"]), (66, 27, 42))
        self.assertEqual(primary["ranking"][METHOD]["top3"], 13)
        self.assertAlmostEqual(primary["ranking"][METHOD]["withinMrr"], .27949095)
        self.assertFalse(report["success"])


if __name__ == "__main__":
    unittest.main()
