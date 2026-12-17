import itertools
import json
import unittest

from metis.catalog import ROLES
from metis.series import reserve


def pools(games):
    return {
        side: {role: [f"{side} {role} {game}" for game in range(1, games + 1)]
               for role in ROLES}
        for side in ("ours", "theirs")
    }


def brute_force(sides, locked=(), games=1):
    """Tiny independent oracle that enumerates slot assignments directly."""
    blocked = set(locked)
    choices = [set(sides[side][role]) - blocked
               for _ in range(games) for side in ("ours", "theirs") for role in ROLES]
    return any(len(set(combination)) == len(choices)
               for combination in itertools.product(*choices))


class SeriesTests(unittest.TestCase):
    def assert_certificate(self, result, sides, locked, games, deficit):
        actual_slots = [(slot["game"], slot["side"], slot["role"]) for slot in result["slots"]]
        self.assertEqual(len(actual_slots), len(set(actual_slots)))
        self.assertTrue(all(1 <= game <= games for game, _, _ in actual_slots))
        exact_neighbors = {champion for _, side, role in actual_slots
                           for champion in sides[side][role]} - set(locked)
        self.assertEqual(exact_neighbors, set(result["champions"]))
        self.assertEqual(len(actual_slots) - len(exact_neighbors), deficit)
        self.assertEqual(result["deficit"], deficit)

    def test_complete_five_game_witness_and_loss(self):
        sides = pools(5)
        result = reserve(**sides, locked=[], games=5)
        self.assertTrue(result["feasible"])
        self.assertEqual(result["matched"], 50)
        self.assertIsNone(result["earliest_failure"])
        self.assertIsNone(result["shortfall"])
        allocated = []
        for game, assignment in enumerate(result["assignments"], 1):
            self.assertEqual(assignment["game"], game)
            for side in sides:
                self.assertEqual(set(assignment[side]), set(ROLES))
                for role, champion in assignment[side].items():
                    self.assertIn(champion, sides[side][role])
                    allocated.append(champion)
        self.assertEqual(len(set(allocated)), 50)
        self.assertEqual(len(result["critical"]), 50)
        for failure in result["critical"]:
            self.assertEqual(failure["first_failure"], 5)
            self.assert_certificate(failure["shortfall"], sides, [failure["champion"]], 5, 1)
            self.assertEqual(failure["repairs"]["reduce_to_games"], 4)
        self.assertEqual(json.loads(json.dumps(result)), result)

    def test_each_side_has_a_lineup_but_shared_reserve_fails(self):
        sides = pools(3)
        omitted = ["A", "B", "C", "D", "E", "F"]
        for side in sides:
            sides[side]["Support"] = omitted.copy()
        self.assertTrue(reserve(**sides, locked=[], games=3)["feasible"])
        self.assertTrue(reserve(**sides, locked=["A", "B"], games=2)["feasible"])
        result = reserve(**sides, locked=["A", "B"], games=3)
        self.assertFalse(result["feasible"])
        self.assertEqual(result["earliest_failure"], 3)
        self.assertEqual(result["matched"], 28)
        self.assert_certificate(result["shortfall"], sides, ["A", "B"], 3, 2)
        self.assertEqual(result["shortfall"]["champions"], ["C", "D", "E", "F"])
        self.assertEqual(result["repairs"], {
            "unlock": [], "add_to_pool": [], "new_champion_roles": [], "reduce_to_games": 2,
        })

    def test_one_role_approval_can_use_a_champion_via_reassignment(self):
        sides = pools(1)
        sides["ours"]["Top"] = []
        sides["ours"]["Jungle"] = ["J", "K"]
        sides["ours"]["Mid"] = ["K", "L"]
        sides["theirs"]["Jungle"] = ["Locked"]
        result = reserve(**sides, locked=["Locked"], games=1)
        self.assertEqual(result["matched"], 8)
        self.assertEqual(result["repairs"]["add_to_pool"], [])

        sides["theirs"]["Jungle"].append("Other")
        sides["ours"]["Top"] = ["Locked"]
        result = reserve(**sides, locked=["Locked"], games=1)
        self.assertEqual(result["earliest_failure"], 1)
        self.assertEqual(result["repairs"], {
            "unlock": ["Locked"],
            "add_to_pool": [
                {"side": "ours", "role": "Top", "champion": champion}
                for champion in ("J", "K", "L")
            ],
            "new_champion_roles": [{"side": "ours", "role": "Top"}],
            "reduce_to_games": 0,
        })
        sides["ours"]["Top"].append("J")
        chosen = reserve(**sides, locked=["Locked"], games=1)["assignments"][0]["ours"]
        self.assertEqual([chosen[role] for role in ("Top", "Jungle", "Mid")], ["J", "K", "L"])

    def test_loss_of_a_flex_may_be_safe_even_when_it_was_allocated(self):
        sides = pools(2)
        sides["ours"]["Top"] = ["A", "B", "C"]
        sides["theirs"]["Top"] = ["A", "B", "C", "D", "E"]
        result = reserve(**sides, locked=[], games=2)
        self.assertTrue(result["feasible"])
        lost = {item["champion"] for item in result["critical"]}
        self.assertTrue(lost.isdisjoint("ABCDE"))
        self.assertEqual(len(lost), 16)

    def test_all_two_role_graphs_against_independent_oracle(self):
        champions = ("A", "B", "C")
        subsets = [subset for count in range(4) for subset in itertools.combinations(champions, count)]
        for ours, theirs in itertools.product(subsets, repeat=2):
            sides = pools(1)
            sides["ours"]["Top"], sides["theirs"]["Top"] = ours, theirs
            for locked in ([], ["A"]):
                with self.subTest(ours=ours, theirs=theirs, locked=locked):
                    result = reserve(**sides, locked=iter(locked), games=1)
                    self.assertEqual(result["feasible"], brute_force(sides, locked))
                    if result["feasible"]:
                        known = {champion for side in sides.values() for pool in side.values()
                                 for champion in pool} - set(locked)
                        expected = {champion for champion in known
                                    if not brute_force(sides, [*locked, champion])}
                        self.assertEqual(expected, {item["champion"] for item in result["critical"]})
                        for item in result["critical"]:
                            self.assert_certificate(item["shortfall"], sides,
                                                    [*locked, item["champion"]], 1, 1)
                    else:
                        self.assert_certificate(result["shortfall"], sides, locked, 1,
                                                result["required"] - result["matched"])
                        self.assertEqual(result["repairs"]["unlock"],
                                         [champion for champion in locked if brute_force(sides)])

    def test_outputs_are_deterministic_and_inputs_preserved(self):
        sides = pools(1)
        sides["ours"]["Top"] = ["B", "A", "A"]
        original = json.dumps(sides)
        result = reserve(**sides, locked=[], games=1)
        self.assertEqual(json.dumps(sides), original)
        sides["ours"]["Top"].reverse()
        self.assertEqual(reserve(**sides, locked=[], games=1), result)

    def test_validation(self):
        sides = pools(1)
        for invalid in (0, 6, True, 1.5, "1"):
            with self.subTest(games=invalid), self.assertRaises(ValueError):
                reserve(**sides, locked=[], games=invalid)
        for invalid in ("A", None, [None], [" "], [" A"]):
            with self.subTest(locked=invalid), self.assertRaises(ValueError):
                reserve(**sides, locked=invalid, games=1)
        del sides["ours"]["Top"]
        with self.assertRaises(ValueError):
            reserve(**sides, locked=[], games=1)
