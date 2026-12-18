import unittest

from metis.draft import validate
from tools.verify_relay import Experiment


class RelayOracleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study = Experiment(separate_pairs=True)

    def test_every_supported_third_pick_pair(self):
        checks = 0
        winners = {}
        for opener in self.study.us:
            for reply in self.study.replies(opener):
                checks += 1
                branch = self.study.branch(opener, reply)
                if branch.solve()[0]:
                    winners.setdefault(opener, []).append(reply)

        self.assertEqual(len(self.study.us), 27)
        self.assertEqual(len(self.study.them), 24)
        self.assertEqual(checks, 634)
        self.assertEqual(
            winners,
            {
                "Taliyah": [
                    "Camille",
                    "Jayce",
                    "K'Sante",
                    "Olaf",
                    "Pantheon",
                    "Renekton",
                    "Shen",
                    "Shyvana",
                    "Xin Zhao",
                    "Yorick",
                ]
            },
        )

    def test_compact_ezreal_attack_for_every_cloud9_ban_history(self):
        branch = self.study.branch("Taliyah", "Ezreal")
        free = set(branch.relevant + branch.neutrals)
        first = "Poppy"
        for answer in sorted(free - {first}):
            second = "Xin Zhao" if answer != "Xin Zhao" else branch.neutrals[0]
            for last in sorted(free - {first, answer, second}):
                bans = (first, answer, second, last)
                self.assertIsNotNone(branch.counter_fourth(bans), bans)

        bans = ("Poppy", "Aatrox", "Xin Zhao", "Ahri")
        fourth = branch.counter_fourth(bans)
        self.assertEqual(fourth, "Ambessa")
        validate(
            self.study.games[:-1]
            + [[*self.study.games[-1], "Taliyah", "Ezreal", *bans, fourth]]
        )

    def test_compact_xin_zhao_defense_for_every_liquid_ban_history(self):
        branch = self.study.branch("Taliyah", "Xin Zhao")
        free = set(branch.relevant + branch.neutrals)
        attempts = 0
        for first in sorted(free):
            answer = "K'Sante" if first == "Gragas" else "Gragas"
            for second in sorted(free - {first, answer}):
                used = {first, answer, second}
                if {first, second} == {"Ambessa", "Kennen"}:
                    last = "K'Sante"
                else:
                    last = next(name for name in branch.neutrals if name not in used)
                bans = (first, answer, second, last)
                self.assertEqual(len(set(bans)), 4)
                self.assertTrue(
                    branch.terminal(sum(branch.codes.get(name, 0) for name in bans)),
                    bans,
                )
                attempts += 1
        self.assertEqual(attempts, 19_320)

    def test_open_poppy_roles_make_the_turn_14_menus_disjoint(self):
        def puzzle(*roles):
            study = Experiment(
                separate_pairs=True,
                additions=[
                    ("F", "Jungle", "Zyra"),
                    *(("S", role, "Poppy") for role in roles),
                ],
            )
            return study.branch("Taliyah", "Ezreal")

        def answers(b):
            # With Ambessa off the board, solve turns 14–20 without any
            # bit-parallel ban logic from the main implementation.
            from functools import lru_cache

            def bit(ban):
                return b.codes[ban] if ban in b.codes else b.neutral_codes[0]

            @lru_cache(None)
            def reply(blocked):
                return any(b.terminal(blocked | d) for d in b.choices(blocked))

            @lru_cache(None)
            def holds(blocked):
                return all(reply(blocked | c) for c in b.choices(blocked))

            legal = set(b.relevant + b.neutrals) - {"Ambessa"}
            self.assertEqual(len(legal), 139)
            return {n for n in legal if holds(bit("Ambessa") | bit(n))}

        jungle = answers(puzzle("Jungle"))
        top = answers(puzzle("Top"))
        self.assertEqual(jungle, {"Gragas", "K'Sante"})
        self.assertEqual(top, {"Xin Zhao", "Maokai"})
        self.assertEqual(jungle & top, set())
        self.assertEqual(answers(puzzle()), jungle | top)
        both = puzzle("Jungle", "Top")
        self.assertEqual(answers(both), set())
        # A compact forcing policy against *literal*, distinct Cloud9 bans.
        universe = set(both.relevant + both.neutrals)
        size = 0
        for first in universe - {"Ambessa"}:
            follow = "Kennen" if first != "Kennen" else "Xin Zhao"
            for last in universe - {"Ambessa", first, follow}:
                bans = ("Ambessa", first, follow, last)
                self.assertIsNotNone(both.counter_fourth(bans), bans)
                size += 1
        self.assertEqual(size, 19043)

    def test_grants_and_contested_tag_recomputed(self):
        for permissions, kwargs, expected in (
            ([], dict(xin=True), 9),
            ([], dict(shove=False), 0),
            ([], dict(senior=True), 7),
            ([("F", "Jungle", "Zyra")], {}, 24),
            ([("F", "Jungle", "Zyra"), ("S", "Jungle", "Poppy")], {}, 23),
            ([("F", "Jungle", "Zyra"), ("S", "Top", "Poppy")], {}, 23),
            (
                [
                    ("F", "Jungle", "Zyra"),
                    ("S", "Top", "Poppy"),
                    ("S", "Jungle", "Poppy"),
                ],
                {},
                17,
            ),
        ):
            study = Experiment(separate_pairs=True, additions=permissions, **kwargs)
            good = [
                q
                for q in study.replies("Taliyah")
                if study.branch("Taliyah", q).solve()[0]
            ]
            self.assertEqual(len(good), expected, permissions)

    def test_empty_enemy_board_is_not_a_guarantee(self):
        branch = self.study.branch("Taliyah", "Xin Zhao")
        self.assertFalse(branch.terminal(sum(branch.relevant_codes)))


if __name__ == "__main__":
    unittest.main()
