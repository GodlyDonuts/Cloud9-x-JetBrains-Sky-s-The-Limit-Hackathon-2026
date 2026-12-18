"""Clip notes are held apart from forecasts, consistent with the public game log."""

import json
from pathlib import Path
import unittest

from metis.draft import PLAYOFFS, picks
from metis.server import api


class PublicFilm(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((Path(__file__).parents[1] / "metis/public/clips.json").read_text())
        cls.match = cls.data["match"]

    def test_lineups_against_draft(self):
        m = self.match
        (g,) = [g for g in PLAYOFFS if g["at"] == m["at"]]
        for key in ("first", "game", "patch"):
            self.assertEqual(g[key], m[key])
        for club, line in m["lineup"].items():
            self.assertEqual(
                {x[1] for x in line}, set(picks(g["actions"], "F" if g["first"] == club else "S"))
            )
        self.assertNotIn(m["video"], json.dumps(api("/api/forecast", {})))
        self.assertNotIn(m["video"], json.dumps(api("/api/solve", {"id": 220})))

    def test_manual_game_and_video_clocks(self):
        teams = self.match["lineup"]
        for scene in self.data["scenes"]:
            frames = scene["frames"]
            self.assertTrue(all(a["time"] < b["time"] for a, b in zip(frames, frames[1:])))
            # Both reviews are from the same continuous broadcast interval.
            self.assertEqual({f["video"] - f["time"] for f in frames}, {359})
            for f in frames:
                for _, abbr, *names in f["groups"]:
                    club = {"TL": "Team Liquid", "C9": "Cloud9"}[abbr]
                    self.assertLessEqual(set(names), {name for _, name in teams[club]})
            killers = {p for line in teams.values() for p, _ in line}
            deaths = []
            self.assertTrue(all(a[0] < b[0] for a, b in zip(scene["events"], scene["events"][1:])))
            for time, player, target, *kind in scene["events"]:
                self.assertTrue(frames[0]["time"] < time <= frames[-1]["time"])
                self.assertIn(player, killers)
                if kind:
                    self.assertEqual((kind, target), (["objective"], "Cloud Drake"))
                else:
                    self.assertIn(target, killers)
                    deaths.append(target)
            self.assertEqual(len(deaths), len(set(deaths)))
            self.assertEqual(frames[-1]["k"][1] - frames[0]["k"][1], len(deaths))
            self.assertTrue(all(c["test"] and c["fail"] for c in scene["calls"]))
        herald, dragon = self.data["scenes"]
        self.assertEqual(herald["events"][-1][0] - herald["events"][0][0], 17)
        self.assertEqual(dragon["events"][-1][0] - dragon["events"][0][0], 57)
