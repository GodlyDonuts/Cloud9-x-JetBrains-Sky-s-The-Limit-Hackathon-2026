"""Check the registered comparisons and independently replay every policy leaf."""

from collections import defaultdict
from itertools import product
import unittest

from metis.catalog import CHAMPIONS
from metis.draft import completions, picks, validate
from metis.exit_test import audit, JUNE, opening, passes, RULES, WITNESS_POOLS, witnesses
from metis.search import evaluate, features


class ExitAuditTests(unittest.TestCase):
    def test_contracts_distinguish_jobs_from_opposed_checks(self):
        checks = (True, True, True, False, False)
        self.assertEqual(
            [passes(rule, "side", checks, 3) for rule in RULES],
            [True, True, False, False, False, False],
        )
        self.assertEqual(
            [passes(rule, "river", checks, 3) for rule in RULES],
            [True, True, True, True, False, False],
        )
        self.assertTrue(passes("duel", "side", (*checks[:4], True), 3))
        self.assertTrue(passes("exit", "side", (*checks[:3], True, False), 3))
        self.assertFalse(passes("exit", "side", (False, False, False, True, True), 3))
        self.assertTrue(passes("jobs", "river", (False,) * 5, 3))

    def test_registered_book_comparison_and_june_repairs(self):
        rows = audit()
        self.assertEqual(len(rows), 9)
        for pool, counts in (
            ("original", [(9, 9), (9, 9), (6, 6), (5, 6), (6, 8), (0, 1)]),
            ("wider", [(2, 7), (2, 6), (1, 5), (0, 3), (0, 4), (0, 0)]),
        ):
            tested = [r[pool] for r in rows if "reason" not in r[pool]]
            actual = [
                tuple(sum(r[rule][key] for r in tested) for key in ("force", "inventory"))
                for rule in RULES
            ]
            self.assertEqual(actual, counts)
        self.assertEqual([r["id"] for r in rows if "reason" in r["wider"]], [151, 217])
        june = next(r for r in rows if r["id"] == JUNE)
        self.assertEqual(june["wider"]["baseline"]["fixes"], ["Xin Zhao"])
        self.assertEqual(june["wider"]["baseline"]["losses"], 844)
        self.assertEqual(
            june["bothWiderExit"], dict(ourPairs=173, theirPairs=110, admitted=20, force=False)
        )
        for pool in ("repairsOriginal", "repairsWider"):
            repair = june[pool]
            self.assertEqual(repair["reserved"], dict(baseline=True, exit=False))
            self.assertEqual(repair["swapped"]["baseline"]["losses"], 0)
            self.assertFalse(repair["swapped"]["exit"]["force"])
        self.assertEqual([r["score"] for r in june["replays"].values()], [2, 3, 3])
        side = june["replays"]["swapped"]["answers"][-1]
        self.assertEqual(side["last"], "Vi")
        self.assertEqual(side["counters"][0]["tests"], (True, True, True, False, False))

    def test_all_adversarial_policies(self):
        for scope, policy in witnesses().items():
            with self.subTest(scope=scope):
                self.replay(policy, opening(JUNE, *WITNESS_POOLS[scope]))

    def replay(self, policy, state):
        games = state["games"]
        prior = games[:-1]
        prefix = games[-1]
        locked = validate(games)
        tags = state["tags"]
        taken = locked.union(prefix)
        our_open = picks(prefix, "F")
        their_open = picks(prefix, "S")
        ours = completions(our_open, state["pools"]["F"], taken)
        theirs = completions(their_open, state["pools"]["S"], taken)

        # Join independently generated role completions and enumerate the concrete jobs.
        inventory = defaultdict(set)
        for pair, mappings in ours.items():
            stats = features(our_open + list(pair), tags)
            for mapping in mappings:
                roles = tuple(sorted(mapping.items()))
                if stats["start"] >= 2 and stats["zone"] >= 1:
                    inventory[pair, "river"].add((roles, None, None, None))
                for role in ("Top", "Mid"):
                    solo = mapping[role]
                    if "side" not in tags[solo]:
                        continue
                    for mover, holder in product(mapping.values(), repeat=2):
                        if len({solo, mover, holder}) == 3 and (
                            "move" in tags[mover] and "clear" in tags[holder]
                        ):
                            inventory[pair, "side"].add((roles, solo, mover, holder))
        cards = {(tuple(row["pair"]), row["mode"]): row["assignments"] for row in policy["inventory"]}
        self.assertEqual(
            {
                key: {
                    (tuple(sorted(a["roles"].items())), a["solo"], a["mover"], a["holder"]) for a in rows
                }
                for key, rows in cards.items()
            },
            dict(inventory),
        )

        # All names outside this union are absent from any role completion.
        # Replacing the neutral representative with any distinct neutral leaves every check unchanged.
        material = set().union(*ours, *theirs)
        neutral = sorted(set(CHAMPIONS) - {"Locke"} - material - taken)
        self.assertEqual(policy["material"], sorted(material))
        self.assertEqual(policy["neutrals"], neutral)
        self.assertEqual(policy["prefix"], prefix)
        self.assertEqual(policy["locked"], sorted(locked))

        def legal_choices(used):
            available = (material | {next(c for c in neutral if c not in used)}) - set(used)
            return {c for c in available if any(set(pair).isdisjoint([*used, c]) for pair in theirs)}

        first = policy["first"]
        self.assertEqual(first, "Annie")
        self.assertIn(first, legal_choices([]))
        self.assertEqual(set(policy["replies"]), legal_choices([first]))
        for second, row in policy["replies"].items():
            third = row["third"]
            self.assertIn(third, legal_choices([first, second]))
            self.assertEqual(set(row["replies"]), legal_choices([first, second, third]))
            for fourth_ban, leaf in row["replies"].items():
                bans = [first, second, third, fourth_ban]
                call = leaf["fourth"]
                denied = set(bans) | {call}
                validate([*prior, prefix + bans + [call]])
                last_options = {
                    last for last in material - denied if tuple(sorted((call, last))) in theirs
                }
                self.assertIn(leaf["supportedLast"], last_options)

                surviving = {key for key in cards if set(key[0]).isdisjoint(denied)}
                answers = {(tuple(a["pair"]), a["mode"]): a["last"] for a in leaf["answers"]}
                self.assertEqual(set(answers), surviving)
                for (pair, mode), lasts in answers.items():
                    self.assertEqual(len(lasts), len(cards[pair, mode]))
                    available = last_options - set(pair)
                    for card, last in zip(cards[pair, mode], lasts):
                        if not available:
                            self.assertIsNone(last)
                            continue
                        self.assertIn(last, available)
                        validate([*prior, prefix + bans + [call, *pair, last]])
                        stats = features(list(card["roles"].values()), tags)
                        if mode == "side":
                            stats["reset"] -= int("reset" in tags[card["solo"]])
                            stats["move"] = 1
                        for reply in theirs[tuple(sorted((call, last)))]:
                            their_stats = features(list(reply.values()), tags)
                            checks = evaluate(mode, stats, their_stats)
                            self.assertTrue(sum(checks) < 3 or mode == "side" and not checks[3])
