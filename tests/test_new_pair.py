"""Synthetic tests for the pre-series choice set, clock and rules."""

from dataclasses import replace
from datetime import datetime, timedelta
from math import isfinite
from unittest import TestCase

from metis.closing_data import FixtureSet, Game
from metis.new_pair import FEATURES, FixtureQuery, History, hand_rules, passes
from metis.role_transfer import ROLES


NOW = datetime(2026, 6, 1, 12)
LOOK = FixtureQuery(NOW, "LCKC", "alpha", "beta")


def game(
    ref,
    hours=0,
    ours="ABCDE",
    theirs="klmno",
    *,
    league="LCKC",
    clubs=("alpha", "beta"),
    number=1,
):
    names = tuple(c.title() for c in clubs)
    return Game(
        ref,
        NOW - timedelta(hours=hours),
        league,
        "16.9",
        number,
        clubs,
        names,
        (tuple(ours), tuple(theirs)),
        (tuple("12345"), tuple("67890")),
        (ROLES, ROLES),
        tuple(tuple(t + str(i) for i in range(5)) for t in clubs),
    )


def group(*maps):
    return FixtureSet(maps[0].at, maps, 3)


def past():
    return [
        group(game(f"g{i}", 96 - i * 24, hand))
        for i, hand in enumerate(["ABCDE", "FGHIJ"] * 2)
    ]


class PairChoice(TestCase):
    def test_two_prior_uses_and_no_joint_use(self):
        earlier = past()
        sparse = History(earlier[:-1]).view(LOOK)
        self.assertEqual(sparse.options, [])
        view = History(earlier).view(LOOK)
        self.assertEqual(len(view.options), 25)
        self.assertEqual(view.options[:2], [("A", "F"), ("A", "G")])
        self.assertEqual(view.known(("A", "F")), (100, 0, 0))
        self.assertEqual(passes(view.us, "A", "F"), (2, 2))
        self.assertTrue(
            all(v == view.options[:2] for v in view.forecast([0] * 54).values())
        )
        earlier.append(group(game("g4", 12, "AFXYZ")))
        view = History(earlier).view(LOOK)
        self.assertNotIn(("A", "F"), view.options)
        self.assertNotIn("Y", view.champs)
        self.assertEqual(view.known(("A", "G")), (150, 0, 0))
        self.assertEqual(len(view.options), 24)
        self.assertEqual(
            hand_rules(5, 9, 7), ((5, 9, 7), (7, 9, 5), (2, 5, 7), (50, 7, 5))
        )

    def test_role_gaps_do_not_change_eligibility(self):
        thin = [
            group(replace(f.maps[0], roles=((), ()), players=((), ()))) for f in past()
        ]
        view = History(thin).view(LOOK)
        self.assertEqual(view.options, History(past()).view(LOOK).options)
        self.assertTrue(
            all(
                len(xs) == len(FEATURES) and all(map(isfinite, xs))
                for xs in view.matrix()
            )
        )
        self.assertTrue(
            all(x[FEATURES.index("both have roles")] == 0 for x in view.matrix())
        )

    def test_prior_season_and_foreign_team_ids_do_not_close_a_pair(self):
        earlier = past()
        earlier.extend(
            [
                group(game("ab", 42 * 24, "AFXYZ", league="LCK")),
                group(
                    game(
                        "cd", 56 * 24, "AFXYZ", league="NACL", clubs=("gamma", "delta")
                    )
                ),
                group(
                    game(
                        "ef", 56 * 24 + 1, "AFXYZ", league="LCK", clubs=("eta", "iota")
                    )
                ),
                group(game("gh", 200 * 24, "AFXYZ")),
                group(game("ij", 42 * 24, "AFXYZ", clubs=("e", "f"))),
            ]
        )
        h = History(earlier)
        view = h.view(LOOK)
        self.assertEqual(view.known(("A", "F")), (100, 2, 1))
        self.assertEqual(view.abroad(("A", "F")), 2)
        self.assertEqual(view.us.n, 4)
        self.assertIn(("A", "F"), view.options)
        next_ = h.view(replace(LOOK, at=NOW + timedelta(seconds=1)))
        self.assertEqual(next_.known(("A", "F")), (100, 0, 0))
        self.assertEqual(next_.abroad(("A", "F")), 1)
        with self.assertRaises(ValueError):
            view.forecast([0] * 54)
        with self.assertRaises(ValueError):
            h.view(LOOK)

    def test_locks_and_bans_are_not_evidence_of_a_pass(self):
        locked = group(
            game("a", 96, "ABCDE"), game("b", 95, "FGHIJ", "pqrst", number=2)
        )
        banned = group(replace(game("c", 48), bans=(tuple("F2345"), tuple("67890"))))
        rival = group(game("d", 24, "FGHIJ", "ABCXY"))
        view = History([locked, banned, rival]).view(LOOK)
        self.assertIn(("A", "F"), view.options)
        self.assertEqual(passes(view.us, "A", "F"), (1, 0))

    def test_whole_series_six_hour_embargo(self):
        first = game("x", 8, "AFXYZ")
        last = game("y", 5, "BCDEG", "pqrst", number=2)
        closed = game("z", 6, "FGHIJ")
        clean = History([*past(), group(closed)]).view(LOOK)
        h = History(
            [group(first, last), group(closed), *past(), group(game("next", -2))]
        )
        view = h.view(LOOK)
        self.assertEqual(list(view.matrix()), list(clean.matrix()))
        self.assertEqual(view.us.n, 5)
        self.assertNotIn("x", h.done)
        self.assertNotIn(
            ("A", "F"), h.view(replace(LOOK, at=NOW + timedelta(hours=1))).options
        )
        self.assertEqual(len(h.done), 7)

    def test_time_ordered_release_equals_replay_from_scratch(self):
        f = [
            *past(),
            group(
                game("q", 14 * 24 + 1),
                game("r", 14 * 24 - 1, "FGHIJ", "pqrst", number=2),
            ),
            group(game("s", 14 * 24, "FGHIJ")),
        ]
        h = History(f)
        for days in (-3, 0, 12, 14, 42, 56):
            q = replace(LOOK, at=NOW + timedelta(days=days))
            fresh, growing = History(f).view(q), h.view(q)
            self.assertEqual(list(fresh.matrix()), list(growing.matrix()))
