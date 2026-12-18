"""Synthetic freeze, score and quarantine exercises for both clocks."""

from copy import deepcopy
from dataclasses import replace
import json
from unittest import TestCase
from unittest.mock import patch

from metis.challenge_score import score, reserve_slot
from metis.closing_trial import coefficients
from metis.role_transfer import object_sha256
from tools.challenge_data import Series, issues, _game
from tools.challengers import check_sources, freeze, pair_weights

if __package__:
    from .test_new_pair import game, group, past
else:
    from test_new_pair import game, group, past


def series(g):
    slots = tuple(
        dict(
            ref=m.ref,
            public=f"cal/{m.ref}",
            number=m.number,
            first=m.teams[0],
            second=m.teams[1],
            redFirst=i % 2 == 0,
            at=m.at.isoformat(),
        )
        for i, m in enumerate(g.maps)
    )
    return Series(g.maps[0].ref, "Synthetic", g, slots, *issues(g.maps))


def run(groups):
    data = freeze(groups, [], pair_weights(), coefficients()["versions"][-1])
    return json.loads(json.dumps(data, sort_keys=True))


def scenarios(*games):
    return [series(x) for x in past()] + [series(group(*games))]


class Boundaries(TestCase):
    def test_first_selection_independent_of_color(self):
        g = game("now")
        slot = series(group(g)).schedule[0]
        teams = []
        for i, c in enumerate(g.teams):
            teams.append(
                dict(
                    team_id=c,
                    team_name=g.names[i],
                    opponent_team_name=g.names[1 - i],
                    date=g.at.isoformat(),
                    year="2026",
                    league=g.league,
                    side=["Red", "Blue"][i],
                    split="Summer",
                    game_number="1",
                    patch=g.patch,
                    first_pick=["TRUE", "FALSE"][i],
                    **{f"pick{j + 1}": x for j, x in enumerate(g.picks[i])},
                    **{f"ban{j + 1}": x for j, x in enumerate(g.bans[i])},
                )
            )
        decoded = _game(slot, teams[::-1], [])
        self.assertEqual(decoded, replace(g, roles=((), ()), players=((), ())))
        with self.assertRaises(ValueError):
            _game(dict(slot, redFirst=False), teams, [])

    def test_no_target_roles_or_last_three_turns(self):
        g = game("now", ours="XYZAQ", theirs="rstuv")
        alt = replace(
            g, picks=(tuple("XYZJH"), tuple("rstuF")), roles=((), ()), players=((), ())
        )
        left = run(scenarios(g))
        right = run(scenarios(alt))
        self.assertEqual(left, right)
        s = left["fixtures"][-1]
        self.assertEqual(s["earlier"], {"drafts": 4, "pairs": 4})
        self.assertEqual(s["pairs"][0]["candidates"], 25)
        self.assertEqual(s["drafts"][0]["history"], 4)
        self.assertNotIn("A", s["drafts"][0]["state"]["first"])
        self.assertNotEqual(
            score(left, scenarios(g), draws=5), score(right, scenarios(alt), draws=5)
        )

    def test_no_current_patch_seat_length_or_later_knowledge_for_pairs(self):
        g = game("now", ours="XYZQR", theirs="rstuv")
        before = run(scenarios(g))["fixtures"][-1]["pairs"]
        x = replace(
            g, picks=g.picks[::-1], teams=g.teams[::-1], names=g.names[::-1], patch="X"
        )
        after = run(scenarios(x, game("more", -1, number=2)))
        self.assertEqual(before, after["fixtures"][-1]["pairs"])
        lock = after["fixtures"][-1]["drafts"][1]["state"]["locked"]
        self.assertEqual(lock, sorted("XYZQRrstuv"))
        self.assertEqual(
            run(scenarios(g) + [series(group(game("future", -50)))])["fixtures"][-2][
                "pairs"
            ],
            before,
        )

    def test_separate_games_do_not_make_a_hit(self):
        data = scenarios(game("x"), game("y", -1, "FGHIJ", "pqrst", number=2))
        calls = run(data)
        one = calls["fixtures"][-1]["pairs"][0]
        self.assertEqual(one["candidates"], 25)
        out = score(calls, data, draws=40)
        self.assertEqual(out["labels"][-1]["pairs"][0]["hits"], [])
        self.assertEqual(out["summary"]["pairs"]["pooled"]["n"], 10)
        self.assertEqual(out["summary"]["drafts"]["pooled"]["n"], 6)
        self.assertEqual(out["diagnostics"]["pairs"]["blank"], 9)
        self.assertEqual(out["diagnostics"]["pairs"]["spots"]["model"]["false"], 2)

    def test_exact_same_five_only_and_no_reranking(self):
        predictions = run(scenarios(game("x")))
        abc = predictions["fixtures"][-1]["pairs"][0]
        a, b = abc["tips"]["model"][0]
        games = scenarios(game("x", ours=a + b + "PQR"))
        calls = run(games)
        self.assertEqual(abc, calls["fixtures"][-1]["pairs"][0])
        with (
            patch("metis.new_pair.Candidates.forecast", side_effect=AssertionError),
            patch("metis.closing.Board.forecast", side_effect=AssertionError),
        ):
            result = score(calls, games, draws=5)
        self.assertIn("model", result["labels"][-1]["pairs"][0]["hits"])
        self.assertEqual(result["diagnostics"]["pairs"]["spots"]["model"]["fielded"], 1)

    def test_no_erasing_maps_for_invalid_turns(self):
        x = game("x")
        miss = replace(x, bans=(tuple(["", "2", "3", "4", "5"]), x.bans[1]))
        y = game("y", -1, "FGHIJ", "pqrst", number=2)
        groups = scenarios(miss, y) + [series(group(game("z", -50)))]
        result = run(groups)
        t, future = result["fixtures"][-2:]
        self.assertTrue(all("state" not in c for c in t["drafts"]))
        self.assertEqual(future["earlier"], dict(pairs=5, drafts=4))
        self.assertGreater(future["pairs"][0]["candidates"], 0)
        report = score(result, groups, draws=5)
        self.assertEqual(
            report["diagnostics"]["quality"]["quarantinedMaps"], {"missing ban": 2}
        )
        self.assertEqual(report["summary"]["drafts"]["pooled"]["n"], 7)
        self.assertEqual(report["labels"][-2]["drafts"][1]["hits"], [])
        earlier_lock = replace(y, bans=(tuple("A2345"), y.bans[1]))
        self.assertEqual(issues([x, earlier_lock]), ("", "ban of earlier lock"))

    def test_broken_picks_block_future_non_use_certificate(self):
        x = game("x")
        y = game("y", -1, "AFGHI", "pqrst", number=2)
        groups = scenarios(x, y) + [series(group(game("z", -40)))]
        calls = run(groups)
        before, after = calls["fixtures"][-2:]
        self.assertTrue(before["pairs"][0]["candidates"])
        self.assertTrue(
            all(c["blocked"] and not c["candidates"] for c in after["pairs"])
        )
        out = score(calls, groups, draws=5)
        self.assertEqual(out["diagnostics"]["pairs"]["blocked"], 2)
        self.assertEqual(out["diagnostics"]["quality"]["incompleteFixtures"], 1)
        self.assertEqual(out["labels"][-2]["pairs"][0]["hits"], [])

    def test_tamper_rejected(self):
        groups = scenarios(game("now"))
        ledger = run(groups)
        digest = object_sha256(ledger)
        check_sources(ledger, digest)
        corrupt = deepcopy(ledger)
        corrupt["fixtures"][-1]["drafts"][0]["state"]["first"][0] = "NEVER"
        with self.assertRaises(ValueError):
            check_sources(corrupt, digest)
        with self.assertRaises(ValueError):
            score(corrupt, groups, draws=5)
        corrupt = deepcopy(ledger)
        corrupt["fixtures"][-1]["pairs"][0]["tips"]["model"][0] = ["A", "B"]
        with self.assertRaises(ValueError):
            score(corrupt, groups, draws=5)
        ledger["fixtures"][-1]["pairs"][0]["evidence"][0]["picks"][0] += 1
        with self.assertRaises(ValueError):
            score(ledger, groups, draws=5)

    def test_third_name_costs_each_time_and_needs_a_denial(self):
        draft = dict(state=dict(tips=dict(model=["A", "B"])), reserves=dict(model="C"))
        for sequence, denied, allowed, added in (
            ("AXC", True, True, True),
            ("XYC", False, False, False),
            ("ACD", True, False, False),
            ("BXA", True, True, False),
        ):
            result = reserve_slot(draft, {"end": list(sequence)}, "model")
            self.assertEqual(
                result,
                dict(prepared=True, denied=denied, callable=allowed, added=added),
            )
