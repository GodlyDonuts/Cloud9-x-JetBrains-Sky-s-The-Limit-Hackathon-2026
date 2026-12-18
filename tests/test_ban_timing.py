import unittest

from metis.draft import ARCHIVE, PICKS, SEATS, snapshot, validate
from metis.lab import DEFAULT
from tools.verify_ban_timing import BanTiming, available_at, sweep_quid_mids


class BanTimingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.timing = BanTiming(fifth="Maokai")

    def test_observed_game_and_pick_order(self):
        game = ARCHIVE[DEFAULT]
        self.assertEqual(
            (game["at"][:10], game["game"], game["patch"]), ("2026-06-13", 3, "26.11")
        )
        self.assertEqual((game["first"], game["second"]), ("Cloud9", "Team Liquid"))
        self.assertIn(8, PICKS)
        self.assertEqual(SEATS[8], "S")
        self.assertNotIn(4, PICKS)
        self.assertEqual(SEATS[4], "F")
        self.assertEqual(SEATS[10:], "FSSFSFSFFS")
        self.assertEqual(PICKS[4:], (10, 11, 16, 17, 18, 19))
        self.assertEqual(
            game["actions"],
            [
                "Lucian",
                "Orianna",
                "Karma",
                "Varus",
                "Akali",
                "Cassiopeia",
                "Lulu",
                "Neeko",
                "Viktor",
                "Yunara",
                "Twisted Fate",
                "Ezreal",
                "Gnar",
                "Renekton",
                "Jayce",
                "Jax",
                "Naafiri",
                "Sejuani",
                "Ambessa",
                "Shen",
            ],
        )
        validate([*snapshot(DEFAULT)[:-1], game["actions"]])

    def test_fixed_board_narrows_turn_14_then_turn_16(self):
        timing = self.timing
        self.assertEqual(timing.winning_bans(("Ambessa",)), {"Poppy"})
        self.assertEqual(
            timing.winning_bans(("Ambessa", "Poppy", "Kennen")), {"Xin Zhao"}
        )
        bans = ("Ambessa", "Poppy", "Kennen", "Xin Zhao")
        replay = timing.legal_replay(bans)
        self.assertEqual(
            replay[4:],
            [
                "Maokai",
                "Cassiopeia",
                "Lulu",
                "Neeko",
                "Viktor",
                "Yunara",
                "Taliyah",
                "Ezreal",
                *bans,
            ],
        )
        self.assertEqual(
            timing.two_finishes(bans, "Gragas"),
            {"river": ["Gnar", "Malphite"], "side": ["Gwen", "Zyra"]},
        )

    def test_defense_covers_every_literal_ordered_liquid_ban_pair(self):
        timing = self.timing
        bans_by_liquid = set()
        for bans in timing.defense_histories():
            timing.legal_replay(bans)
            bans_by_liquid.add((bans[0], bans[2]))
        self.assertEqual(
            bans_by_liquid,
            {
                (first, second)
                for first in timing.free
                for second in timing.free
                - {
                    first,
                    "Gragas" if first in {"Poppy", "Xin Zhao", "Zyra"} else "Poppy",
                }
            },
        )
        self.assertEqual(len(bans_by_liquid), 19_320)

    def test_early_ban_universe_retains_the_unchanged_action(self):
        before = available_at({}, 5, 12)
        after = available_at({}, 5, 13)
        self.assertEqual(len(before), 141)
        self.assertEqual(before - after, {"Ambessa"})
        self.assertTrue({"Akali", "Maokai", "Poppy"} <= after)
        self.assertFalse({"Viktor", "Taliyah", "Ezreal", "Yone"} & after)

    def test_quid_can_break_the_fixed_repair_or_take_taliyah(self):
        mids = sweep_quid_mids()
        self.assertEqual(
            {mid for mid, result in mids.items() if result.get("holds")},
            {"Ahri", "Akali", "Aurora", "Sylas", "Syndra", "Viktor"},
        )
        self.assertEqual(
            {
                mid: result["witness"]["liquid_17"]
                for mid, result in mids.items()
                if "witness" in result
            },
            {"Annie": "Ambessa", "Azir": "Poppy", "Galio": "Ambessa"},
        )
        self.assertEqual(mids["Taliyah"], {"denies_taliyah_11": True})
        with self.assertRaises(ValueError):
            BanTiming(fifth="Maokai", ninth="Taliyah")


if __name__ == "__main__":
    unittest.main()
