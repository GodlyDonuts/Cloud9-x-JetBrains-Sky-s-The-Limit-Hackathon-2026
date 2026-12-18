"""Public opponents faced by Yeon and CoreJJ, without an outcome filter."""

from collections import Counter
import unittest

from metis.clubs import lane_opponents, window
from metis.relay_view import api


class CrossingTests(unittest.TestCase):
    def test_window(self):
        indexed = lane_opponents()
        self.assertEqual(len(indexed), 108)
        self.assertEqual(len({g["ref"] for g in indexed}), 108)
        by_ref = {g["ref"]: g for g in indexed}
        self.assertEqual(api({})["opponents"], indexed)
        for game in window()["games"]:
            candidates = [
                side
                for side in game["sides"]
                if side["team"] == "Team Liquid"
                and game["league"] in ("LCS", "EWC", "WLDs", "MSI")
                and [name for name, _ in side["roles"][3:]] == ["Yeon", "CoreJJ"]
            ]
            row = by_ref.get(game["ref"])
            self.assertEqual(row is not None, bool(candidates))
            if row:
                self.assertEqual(row["home"], candidates[0])
                self.assertNotEqual(row["home"], row["away"])
                self.assertIn(row["away"], game["sides"])

    def test_nearest_opponent_and_changes_of_seat(self):
        config = dict(
            case="pin",
            goal="react",
            opener="Sejuani",
            third="Ezreal",
            bans=["Annie", "Gragas", "Kennen", "Pantheon"],
        )
        poses = api(config | {"fourth": "Poppy"})["enemies"]["K'Sante"]["seats"]
        self.assertEqual(
            poses, api(config | {"fourth": "K'Sante"})["enemies"]["Poppy"]["seats"]
        )
        (assignment,) = poses
        target = tuple(assignment[r] for r in window()["roles"])
        self.assertEqual(target, ("K'Sante", "Poppy", "Viktor", "Ezreal", "Neeko"))
        games = lane_opponents()

        def agreements(game):
            table = game["away"]["roles"]
            return sum(c == target[i] for i, (_, c) in enumerate(table))

        self.assertEqual(
            Counter(map(agreements, games)), {0: 76, 1: 26, 2: 4, 3: 1, 4: 1}
        )
        one, two, *_ = sorted(games, key=agreements, reverse=True)
        self.assertEqual(one["ref"], "LOLTMNT01_363148")
        self.assertEqual(one["away"]["roles"][2], ["Zinie", "Azir"])
        self.assertEqual(one["away"]["team"], "Shopify Rebellion")
        self.assertEqual(one["patch"], "16.07")
        self.assertTrue(one["home"]["won"])
        self.assertEqual(
            one["home"]["roles"][3:], [["Yeon", "Xayah"], ["CoreJJ", "Rakan"]]
        )
        self.assertEqual(
            (two["day"], two["game"], two["away"]["team"]),
            ("2026-04-05", 3, "FlyQuest"),
        )
