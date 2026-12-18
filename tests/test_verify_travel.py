import unittest

from tools.verify_travel import GWEN_XIN, calculate, foreign_series


def card(top, jungle, mid, job):
    return (
        (
            ("Bot", "Yunara"),
            ("Jungle", jungle),
            ("Mid", mid),
            ("Support", "Lulu"),
            ("Top", top),
        ),
        job,
    )


def side(top, jungle, mover="Twisted Fate"):
    return card(top, jungle, "Twisted Fate", ("side", top, "Twisted Fate", mover))


def river(jungle):
    return card("Twisted Fate", jungle, "Annie", ("river", None, None, None))


class TravelVerificationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prior = calculate()
        cls.gwen = calculate(("Gwen",))

    def test_timing_recovers_all_and_only_the_original_minima(self):
        late = calculate(("Gwen",), gwen_last=True)
        for objective in (
            "novel_first",
            "novel_ties",
            "size_first",
            "size_ties",
            "one_new_failures",
        ):
            with self.subTest(objective=objective):
                self.assertEqual(late[objective], self.prior[objective])

    def test_prior_replays_all_bans_and_preserves_exact_ties(self):
        result = self.prior
        self.assertEqual(result["ordered_bans"], 138 * 137)
        self.assertEqual(result["effects"], 28)
        self.assertNotIn("Locke", result["legal"])
        self.assertEqual(result["novel_first"], (1, 4))
        self.assertEqual(result["size_first"], (2, 3))
        common_replacements = (
            side("K'Sante", "Ambessa"),
            side("K'Sante", "Nidalee"),
            side("K'Sante", "Pantheon"),
            side("K'Sante", "Pantheon", "Pantheon"),
        )
        shared = {side("Gwen", "Xin Zhao")}
        self.assertEqual(
            result["novel_ties"],
            {
                frozenset(shared | {river("Wukong"), river("Vi"), extra})
                for extra in (
                    *common_replacements,
                    side("Gwen", "Malphite"),
                    side("Ambessa", "Malphite"),
                )
            },
        )
        self.assertEqual(
            result["size_ties"],
            {
                frozenset(shared | {river("Malphite"), extra})
                for extra in (
                    *common_replacements,
                    side("K'Sante", "Vi"),
                    side("K'Sante", "Wukong"),
                )
            },
        )
        self.assertEqual(set(result["one_new"]), {GWEN_XIN})
        for first in ("Annie", "Vi", "Wukong"):
            self.assertEqual(result["prior_replies"][first], ())
            self.assertEqual(result["one_new"][GWEN_XIN][first], ("Gragas",))
        for first, seconds in result["one_new"][GWEN_XIN].items():
            self.assertNotIn(first, seconds)
            self.assertTrue(seconds)

    def test_gwen_reopens_a_draft_collision_and_requires_two_signatures(self):
        result = self.gwen
        self.assertEqual(result["one_new"], {})
        self.assertEqual(result["one_new_failures"][GWEN_XIN], ("Annie",))
        self.assertEqual(result["forcing"], ())
        self.assertEqual(result["novel_first"], (2, 4))
        self.assertEqual(len(result["novel_ties"]), 24)
        self.assertEqual(result["size_first"], (3, 3))
        self.assertEqual(len(result["size_ties"]), 3)

        signature_card = side("Gwen", "Xin Zhao")
        prior_wukong = self.prior["reference"]["Wukong"]["gwen_xin"][signature_card]
        self.assertEqual(set(prior_wukong.values()), {"passes"})
        now_wukong = result["reference"]["Wukong"]["gwen_xin"][signature_card]
        self.assertEqual(now_wukong, {**prior_wukong, "Gwen": "reuse"})
        self.assertIn(signature_card, result["reference"]["Wukong"]["cards"])
        gwen_first = result["reference"]["Gwen"]["gwen_xin"][signature_card]
        self.assertEqual(set(gwen_first.values()), {"reuse"})

        for menu in result["novel_ties"] | result["size_ties"]:
            for fourth, row in result["reference"].items():
                with self.subTest(fourth=fourth):
                    self.assertTrue(menu & row["cards"])
                    for chosen in menu & row["cards"]:
                        legal_lasts = [
                            status
                            for status in row["replay"][chosen].values()
                            if status != "reuse"
                        ]
                        self.assertTrue(legal_lasts)
                        self.assertEqual(set(legal_lasts), {"passes"})

    def test_foreign_permissions_preserve_exact_gwen_optima(self):
        evidence = foreign_series()
        self.assertEqual(
            evidence, {"Aatrox": 3, "Aurora": 5, "Cho'Gath": 2, "Fiora": 1, "Gwen": 6}
        )
        repeated = [name for name, series in evidence.items() if series > 1]
        for additions in (evidence, repeated):
            with self.subTest(additions=additions):
                result = calculate(additions)
                self.assertEqual(result["novel_first"], self.gwen["novel_first"])
                self.assertEqual(result["novel_ties"], self.gwen["novel_ties"])
                self.assertEqual(result["size_first"], self.gwen["size_first"])
                self.assertEqual(result["size_ties"], self.gwen["size_ties"])
                self.assertEqual(result["one_new"], {})

    def test_stricter_team_evidence_allows_another_signature(self):
        result = calculate(opponent_minimum=2)
        self.assertEqual(
            set(result["one_new"]),
            {
                GWEN_XIN,
                (("Jungle", "Xin Zhao"), ("Top", "K'Sante")),
            },
        )
        self.assertEqual(result["novel_first"], (1, 4))
        self.assertEqual(len(result["novel_ties"]), 16)
        self.assertEqual(result["size_first"], (2, 3))
        self.assertEqual(len(result["size_ties"]), 18)

    def test_shen_or_camille_gains_engage_only_with_wukong_in_either_order(self):
        signature_card = side("Gwen", "Xin Zhao")
        for champion in ("Shen", "Camille"):
            with self.subTest(champion=champion):
                result = calculate(engage=champion)
                self.assertEqual(result["forcing"], ("Annie",))
                self.assertEqual(
                    result["obstructions"]["Annie"], (1, "Aatrox", ("Wukong",))
                )
                self.assertIsNone(result["novel_first"])
                self.assertIsNone(result["size_first"])
                self.assertFalse(result["reference"]["Wukong"]["cards"])
                for fourth, row in result["reference"].items():
                    original = self.prior["reference"][fourth]["gwen_xin"][
                        signature_card
                    ]
                    expected = {
                        last: "loses"
                        if {fourth, last} == {"Wukong", champion}
                        else verdict
                        for last, verdict in original.items()
                    }
                    self.assertEqual(row["gwen_xin"][signature_card], expected)


if __name__ == "__main__":
    unittest.main()
