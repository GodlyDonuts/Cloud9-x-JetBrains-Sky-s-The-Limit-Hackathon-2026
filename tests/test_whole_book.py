"""Check the global optimum against an independent literal-ban oracle."""

from itertools import combinations
from random import Random
from unittest import TestCase
from unittest.mock import patch

from metis import hinge, wave, whole_book
from metis.catalog import CHAMPIONS
from metis.draft import REPLAYS, validate
from metis.lab import DEFAULT
from metis.partners import mapped_pair, records


def oracle(model):
    """Check a menu by intersecting route names with each precomputed Wave turn."""
    x = model.x
    cases = []
    for first, row in x.matrix.items():
        replies = [
            tuple(
                frozenset(routes)
                for routes in x.outcomes[model.blocked(first, second)].values()
            )
            for second, gaps in row.items()
            if not gaps
        ]
        cases.append((first, replies))
    cases.sort(key=lambda case: len(case[1]))

    def check(menu):
        routes = {model.cards[i].route for i in menu}
        return {
            first
            for first, replies in cases
            if not any(
                all(not routes.isdisjoint(answers) for answers in second)
                for second in replies
            )
        }

    return check


class WholeBookTests(TestCase):
    def test_frontier_matches_exhaustive_subsets(self):
        rng = Random(153)
        cases = [[], [()], [(0,)], [(1, 2), (2, 4)]]
        cases.extend(
            [
                tuple(rng.randrange(1 << width) for _ in range(rng.randrange(1, 5)))
                for _ in range(rng.randrange(1, 5))
            ]
            for width in range(1, 7)
            for _ in range(15)
        )
        for disjunctions in cases:
            with self.subTest(disjunctions):
                accepted = {
                    menu
                    for menu in range(64)
                    if all(
                        any(menu & clause == clause for clause in first)
                        for first in disjunctions
                    )
                }
                expected = {
                    m
                    for m in accepted
                    if not any(m != n and m & n == n for n in accepted)
                }
                self.assertEqual(set(whole_book.combine(disjunctions)), expected)
                for clauses in disjunctions:
                    winning = {m for m in range(64) if all(m & c for c in clauses)}
                    self.assertEqual(
                        set(whole_book.hitting_sets(clauses)),
                        {
                            m
                            for m in winning
                            if not any(m != n and m & n == n for n in winning)
                        },
                    )

    def test_featured_minima_against_exhaustive_menus(self):
        result = whole_book.api({})
        self.assertEqual((result["incomingCount"], result["effectCount"]), (138, 28))
        self.assertEqual(result["proof"]["baseFrontier"], 427)
        self.assertEqual(
            (result["minimumBook"]["plans"], result["minimumBook"]["newPairs"]), (3, 2)
        )
        self.assertEqual((result["book"]["plans"], result["book"]["newPairs"]), (4, 1))
        self.assertEqual(result["forced"], {"cards": [], "pairs": []})

        model = hinge.cached(DEFAULT, "sequential")
        check = oracle(model)
        cards = range(len(model.cards))
        evidence = records(model.x.s["scouts"]["F"])
        roles = [
            mapped_pair(c.assignment["mapping"], model.x.menu[c.route].pair)
            for c in model.cards
        ]
        familiar = {i for i in cards if roles[i] in evidence}
        novel = set(roles) - evidence.keys()
        self.assertTrue(check(familiar))
        passing_single = {
            n
            for n in novel
            if not check(familiar | {i for i in cards if roles[i] == n})
        }
        self.assertEqual(passing_single, {(("Top", "Gwen"), ("Jungle", "Xin Zhao"))})
        self.assertEqual(len(result["oneNew"]), 1)
        single = result["oneNew"][0]
        self.assertEqual(single["roles"], dict(next(iter(passing_single))))
        self.assertEqual(single["mustLeave"], ["Annie", "Vi", "Wukong"])
        self.assertEqual(single["newRequired"], single["mustLeave"])
        self.assertIn({"first": "Jayce", "choices": ["Xin Zhao"]}, single["canBan"])

        all_passing = [
            choice
            for k in range(1, 4)
            for choice in combinations(cards, k)
            if not check(choice)
        ]
        minimum = min(
            all_passing,
            key=lambda s: (len(s), len({roles[i] for i in s} - evidence.keys()), s),
        )
        self.assertEqual(list(minimum), result["minimumBook"]["ids"])
        self.assertTrue(
            all(len({roles[i] for i in s} - evidence.keys()) >= 2 for s in all_passing)
        )
        self.assertEqual(
            [
                list(s)
                for s in all_passing
                if len({roles[i] for i in s} - evidence.keys()) == 2
            ],
            result["minimumBook"]["ties"],
        )
        four_card_options = [
            choice
            for choice in combinations(
                sorted(familiar | {i for i in cards if roles[i] in passing_single}), 4
            )
            if not check(choice)
        ]
        self.assertEqual(list(min(four_card_options)), result["book"]["ids"])
        self.assertEqual([list(s) for s in four_card_options], result["book"]["ties"])
        self.assertEqual(
            (len(result["book"]["ties"]), len(result["minimumBook"]["ties"])), (6, 6)
        )
        for mask in whole_book.cached("sequential").frontier:
            selected = set(whole_book.ids(mask))
            self.assertFalse(check(selected))
            for card in selected:
                self.assertTrue(check(selected - {card}))

    def test_policy_replays_all_138_literal_bans(self):
        result = whole_book.api({})
        model = hinge.cached(DEFAULT, "sequential")
        x = model.x
        rows = {r["first"]: r for r in result["book"]["policy"]}
        cards = {c["id"]: c for c in result["cards"]}
        self.assertEqual(sum(r["count"] for r in rows.values()), 138)
        self.assertEqual(rows["Annie"]["secondChoices"], ["Gragas"])
        self.assertEqual(rows["Wukong"]["secondChoices"], ["Gragas"])
        self.assertEqual(rows["Jayce"]["secondChoices"], ["Gragas", "Xin Zhao"])
        self.assertEqual(rows["Jayce"]["playedSecondChoices"], ["Xin Zhao"])
        for literal_first in set(CHAMPIONS) - {"Locke"} - x.locked:
            row = rows[model.effect(literal_first)]
            first, second = model.concrete(literal_first, row["second"])
            self.assertNotEqual(first, second)
            blocked = model.blocked(first, second)
            covered = set()
            for assignment in row["assignments"]:
                card = cards[assignment["id"]]
                for fourth in assignment["fourths"]:
                    self.assertNotIn(fourth, covered)
                    covered.add(fourth)
                    route = x.menu[card["route"]]
                    self.assertTrue(
                        any(w["mapping"] == card["mapping"] for w in route.seats)
                    )
                    tails = [
                        (last, enemy)
                        for (a, last), enemy in x.enemy.items()
                        if a == fourth and last not in {first, second, *card["pair"]}
                    ]
                    self.assertTrue(tails)
                    for last, enemy in tails:
                        self.assertFalse(wave.threats(route, enemy, False))
                        draft = x.prefix + [first, second, fourth, *card["pair"], last]
                        validate(x.s["games"][:-1] + [draft])
            self.assertEqual(covered, set(x.outcomes[blocked]))
            self.assertEqual(len(covered), row["fourths"])

    def test_deletion_repairs_and_overrides(self):
        result = whole_book.api({})
        check = oracle(hinge.cached(DEFAULT, "sequential"))
        book = result["book"]
        for removed in book["deletion"]:
            card_id = removed["id"]
            left = set(book["ids"]) - {card_id}
            self.assertEqual(check(left), set(removed["defeats"]))
            possible = [
                c["id"]
                for c in result["cards"]
                if c["id"] not in book["ids"] and not check(left | {c["id"]})
            ]
            self.assertEqual(removed["repairs"], possible)
            self.assertFalse(check(left | set(removed["replacement"])))
        novel = result["oneNew"][0]["pairCards"][0]
        trial = whole_book.api(
            dict(menu=[i for i in book["ids"] if i != novel], exclude=novel)
        )
        self.assertEqual(trial["tested"]["defeats"], ["Annie", "Vi", "Wukong"])
        failures = trial["tested"]["obstructions"]
        self.assertEqual([r["name"] for r in failures], trial["tested"]["defeats"])
        self.assertEqual(sum(r["count"] for r in failures), 3)
        for item in failures:
            self.assertTrue(item["witness"]["gaps"])
            self.assertNotEqual(item["name"], item["witness"]["example"])
        self.assertEqual(trial["book"]["newPairs"], 2)
        pinned = whole_book.api(dict(pin=0))
        self.assertIn(0, pinned["book"]["ids"])
        self.assertIn(0, pinned["forced"]["cards"])
        for bad in [
            {"pin": 0, "exclude": 0},
            {"menu": [True]},
            {"pin": -1},
            {"exclude": [150]},
            {"id": -1},
            {"variant": "unknown"},
        ]:
            with self.subTest(bad), self.assertRaises(ValueError):
                whole_book.api(bad)

    def test_variants_and_forced_ambessa_pair(self):
        expected = {
            "sequential": 427,
            "yunara_clear": 478,
            "gragas_no_start": 427,
            "opponent_two": 214,
            "ambessa_start": 59,
        }
        for variant in wave.VARIANTS:
            with self.subTest(variant):
                response = whole_book.api(dict(variant=variant))
                self.assertEqual(
                    response["proof"]["baseFrontier"], expected.get(variant, 0)
                )
                self.assertEqual(response["viable"], variant in expected)
                if variant not in expected:
                    self.assertTrue(response["impossible"])
                    self.assertIsNone(response["book"])
        ambessa = whole_book.api(dict(variant="ambessa_start"))
        forced = ambessa["forced"]
        self.assertEqual(forced["cards"], [11])
        self.assertEqual(
            forced["pairs"],
            [{"roles": {"Top": "Ambessa", "Jungle": "Xin Zhao"}, "novel": True}],
        )
        self.assertEqual(ambessa["book"]["newPairs"], 2)
        self.assertFalse(
            whole_book.api(dict(variant="ambessa_start", exclude=11))["viable"]
        )
        self.assertIn(
            "Xin Zhao",
            {
                r["name"]
                for r in whole_book.api(dict(variant="player_two"))["impossible"]
            },
        )

    def test_poisoned_suffix_cannot_leak_into_the_global_policy(self):
        original = whole_book.api({})
        with patch.dict(REPLAYS[DEFAULT], actions=original["prefix"] + ["invalid"] * 6):
            with patch.object(
                whole_book, "hinge", lambda i, v: hinge.Hinge(wave.Study(i, v))
            ):
                self.assertEqual(
                    whole_book.WholeBook("sequential").report(0, 0, None), original
                )
