"""Stress reversing draft order without changing map color or playing history."""

from dataclasses import replace
from unittest import TestCase

from metis.closing_data import opening
from tools.challenge_seats import alternative, identify, reverse

if __package__:
    from .test_challengers import series, game, group
else:
    from test_challengers import series, game, group


class OrderChecks(TestCase):
    def test_blank_and_conflicting_schedule_are_distinct(self):
        g = game("order")
        s = dict(Blue="Beta", Red="Alpha", FirstPick="", FirstSelection="Beta")
        d = dict(
            Team1="Alpha",
            Team2="Beta",
            Team1Pick1="A",
            Team2Pick1="k",
            SwitchedSides="1",
        )
        self.assertEqual(identify(s, d, True, g), "blank")
        self.assertEqual(identify(dict(s, FirstPick="Alpha"), d, True, g), "agree")
        self.assertEqual(identify(dict(s, FirstPick="Beta"), d, True, g), "disputed")
        with self.assertRaises(ValueError):
            identify(s, d, False, g)
        with self.assertRaises(ValueError):
            identify(s, dict(d, Team1Pick1="F"), True, g)
        with self.assertRaises(ValueError):
            identify(dict(s, FirstPick="third"), d, True, g)

    def test_whole_turn_order_reverses_and_prior_bans_follow_club(self):
        a = game("a")
        b = game("b", -1, "FGHIJ", "pqrst", number=2)
        a2 = reverse(a)
        self.assertEqual(reverse(a2), a)
        self.assertEqual(a2.at, a.at)
        self.assertEqual(a2.teams, a.teams[::-1])
        self.assertEqual(a2.players, a.players[::-1])
        self.assertEqual(a2.bans, a.bans[::-1])
        self.assertEqual(a2.picks, a.picks[::-1])
        self.assertEqual(opening(group(a2, b), 1), opening(group(a, b), 1))
        old = opening(group(a, b), 1)
        switched = opening(group(a, reverse(b)), 1)
        self.assertEqual(switched.locked, old.locked)
        self.assertEqual(switched.previous_bans, old.previous_bans[::-1])
        self.assertEqual(switched.first, b.picks[1][:3])
        self.assertEqual(switched.second, b.picks[0][:4])

    def test_worlds_swap_only_specified_maps_or_drop_whole_fixture(self):
        a = game("a")
        b = game("b", -1, "FGHIJ", "pqrst", number=2)
        c = replace(game("c", -72), league="NACL")
        groups = [series(group(a, b)), series(group(c))]
        flags = {"a": "disputed", "b": "agree", "c": "blank"}

        def apply(which):
            return [s.board.maps for s in alternative(groups, flags, which)]

        self.assertEqual(apply("primary"), [(a, b), (c,)])
        self.assertEqual(apply("drop"), [(c,)])
        self.assertEqual(apply("disputed"), [(reverse(a), b), (c,)])
        self.assertEqual(apply("allUnknown"), [(reverse(a), b), (reverse(c),)])
        self.assertEqual(groups[0].board.maps, (a, b))
        with self.assertRaises(ValueError):
            apply("favorable")
