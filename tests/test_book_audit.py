import json
import unittest
from unittest.mock import patch

from metis.book_audit import DESTINATION, audit_case, summarize
from metis.catalog import CHAMPIONS
from metis.draft import REPLAYS, cases, holdout_cases, snapshot, validate
from metis.lab import DEFAULT


class BookAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = json.loads(DESTINATION.read_text(encoding="utf-8"))
        cls.rows = {r["id"]: r for r in cls.report["cases"]}

    def test_every_eligible_game_is_counted_once(self):
        archive = cases()
        playoffs = [c for c in holdout_cases() if c["first"] == "Cloud9"]
        self.assertEqual(list(self.rows), [c["id"] for c in archive + playoffs])
        self.assertEqual(len(self.rows), len(self.report["cases"]))
        self.assertEqual(
            self.report["summary"], self.normalized(summarize(list(self.rows.values())))
        )
        for cohort in ("archive", "playoffs"):
            rows = [r for r in self.rows.values() if r["cohort"] == cohort]
            self.assertEqual(
                self.report["cohorts"][cohort], self.normalized(summarize(rows))
            )
        self.assertEqual(
            self.report["summary"]["offeredBook"], {"count": 9, "total": 43}
        )
        self.assertEqual(
            self.report["summary"]["wide"]["originalSurvives"], {"count": 2, "total": 7}
        )

    def test_turns_after_12_cannot_select_the_book_or_change_its_proof(self):
        case = next(c for c in cases() if c["id"] == DEFAULT)
        actual = audit_case(case, "archive")
        self.assertEqual(self.normalized(actual), self.rows[DEFAULT])

        games = snapshot(DEFAULT)
        denied = validate(games) | set(games[-1][:12])
        suffix = sorted(set(CHAMPIONS) - denied)[:8]
        altered = REPLAYS.copy()
        altered[DEFAULT] = dict(altered[DEFAULT], actions=games[-1][:12] + suffix)
        with patch("metis.book_audit.REPLAYS", altered):
            alternate = audit_case(case, "archive")
        self.assertNotEqual(actual.pop("observed"), alternate.pop("observed"))
        self.assertEqual(actual, alternate)

    def test_observed_legal_ban_can_leave_the_role_tree(self):
        row = self.rows[131]
        self.assertEqual(row["status"], "no-guarantee")
        self.assertEqual(row["observed"]["tree"]["active"], [True, True, True, False])
        self.assertFalse(row["observed"]["opponentFourthSupported"])

    def test_widening_can_recover_an_observed_pair_and_destroy_a_book(self):
        row = self.rows[77]
        self.assertTrue(row["controls"]["react"])
        self.assertFalse(row["wide"]["react"])
        observed = row["observed"]
        self.assertEqual(
            observed["opponentPairGate"]["excluded"],
            [dict(champion="Yorick", teamPicks=1, roles=["Top"])],
        )
        self.assertTrue(observed["widerOpponentPairGate"]["allowed"])

    @staticmethod
    def normalized(value):
        return json.loads(json.dumps(value))


if __name__ == "__main__":
    unittest.main()
