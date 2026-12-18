"""Regression cases for the independent post-Annie enumeration."""

from collections import Counter
import unittest

from tools.audit_scripts import Board, VARIANTS, audit, evaluate_ban, winning_scripts


class IndependentScriptAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.audit = {
            variant: audit(variant, include_details=True) for variant in VARIANTS
        }

    def test_exact_and_compressed_ban_coverage(self):
        for name, result in self.audit.items():
            with self.subTest(name=name):
                self.assertEqual(
                    (result["exactBans"], result["compressedBans"]), (137, 27)
                )
                self.assertEqual(result["unbannedC9RoleCompletePairs"], 69)
                self.assertEqual(result["unbannedTLRoleCompletePairs"], 90)
                self.assertTrue(result["sameWinningFourthsForFixedAndAdaptive"])
                full_cover = name in {"split", "jax_start", "both_top_starts"}
                self.assertEqual(
                    result["exactBansWithFixedScript"], 137 if full_cover else 136
                )
                self.assertEqual(
                    result["compressedBansWithFixedScript"], 27 if full_cover else 26
                )
                self.assertEqual(
                    result["minimumScriptCount"], 3 if full_cover else None
                )
                self.assertEqual(
                    result["smallestDistinctCountInMinimumBook"],
                    4 if full_cover else None,
                )

    def test_shareable_book_and_its_history_limit(self):
        book = (("Gragas", "Naafiri"), ("Wukong", "Gragas"), ("Wukong", "Jax"))
        for name in ("split", "jax_start", "both_top_starts"):
            result = self.audit[name]
            self.assertIn(book, result["minimumBooks"])
            self.assertEqual(
                result["historyChecks"]["earlierTLPairGames"][
                    "exactBansWithFixedScript"
                ],
                1,
            )
            for ban, fourth, last in (
                ("Wukong", "Gragas", "Naafiri"),
                ("Other", "Wukong", "Gragas"),
                ("Gragas", "Wukong", "Jax"),
            ):
                row = result["compressed"][ban][fourth]
                self.assertEqual(row["roleCompleteC9Pairs"], 60)
                self.assertEqual(
                    row["macroQualifiedC9Pairs"], 3 if name == "split" else 20
                )
                self.assertTrue(row["lasts"][last]["fixedWin"])
                self.assertEqual(row["lasts"][last]["earlierTLPairGames"], 0)

    def test_role_complete_replies_can_remain_without_a_macro_line(self):
        result = self.audit["split"]
        wukong = result["compressed"]["Pantheon"]["Wukong"]
        self.assertEqual(
            (wukong["roleCompleteC9Pairs"], wukong["macroQualifiedC9Pairs"]), (51, 0)
        )
        self.assertEqual(
            result["requireMacroQualifiedReply"]["exactBansWithFixedScript"], 136
        )
        self.assertIsNone(result["requireMacroQualifiedReply"]["minimumScriptCount"])
        self.assertEqual(
            self.audit["jax_start"]["requireMacroQualifiedReply"]["minimumScriptCount"],
            3,
        )

    def test_gragas_refutes_even_an_adaptive_last_pick_without_jax_credit(self):
        for variant in ("sequential", "ambessa_start"):
            result = self.audit[variant]
            rows = result["compressed"]["Gragas"]
            witnesses = result["adaptiveBanFailureWitnesses"]["Gragas"]
            self.assertEqual(set(witnesses), set(rows))
            self.assertEqual(len(set(witnesses.values())), 2)
            for fourth, witness in witnesses.items():
                self.assertIn(witness, rows[fourth]["adaptiveFailures"])


class CommitmentSemantics(unittest.TestCase):
    def test_macro_unqualified_pairs_can_steal_either_fixed_last(self):
        c9_pairs = {("Alpha", "Green"): [], ("Beta", "Green"): []}
        tl_pairs = {("Alpha", "Start"): [], ("Beta", "Start"): []}
        board = Board([], "", "", (), (), (), c9_pairs, tl_pairs, Counter(), Counter())
        rows = evaluate_ban(
            "Other",
            board,
            {pair: set() for pair in c9_pairs},
            {pair: set() for pair in tl_pairs},
        )
        start = rows["Start"]
        self.assertTrue(start["adaptiveWin"])
        self.assertEqual(start["lasts"]["Alpha"]["steals"], [("Alpha", "Green")])
        self.assertEqual(start["lasts"]["Beta"]["steals"], [("Beta", "Green")])
        self.assertFalse(
            any(fourth == "Start" for fourth, last in winning_scripts(rows))
        )

    def test_exhausted_role_replies_do_not_give_a_vacuous_win(self):
        c9_pairs = {("Alpha", "Green"): []}
        tl_pairs = {("Alpha", "Start"): []}
        board = Board([], "", "", (), (), (), c9_pairs, tl_pairs, Counter(), Counter())
        rows = evaluate_ban(
            "Other", board, {("Alpha", "Green"): set()}, {("Alpha", "Start"): set()}
        )
        self.assertEqual(rows["Alpha"]["roleCompleteC9Pairs"], 0)
        self.assertFalse(rows["Alpha"]["adaptiveWin"])
        self.assertFalse(rows["Alpha"]["lasts"]["Start"]["fixedWin"])
