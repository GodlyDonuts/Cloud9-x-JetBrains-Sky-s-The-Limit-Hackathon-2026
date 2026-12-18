"""Public, cross-club starts. No held-out outcome labels enter the draft."""

from collections import Counter
import hashlib
import os
from pathlib import Path
import unittest

from metis.catalog import CHAMPIONS, ROLES
from metis.clubs import CURRENT, attributed, evidence, pools, seats, window
from tools.roster_window import EXPECTED, extract, serialize


class ClubTests(unittest.TestCase):
    def test_linked_window(self):
        w = window()
        self.assertEqual(hashlib.sha256(serialize(w)).hexdigest(), EXPECTED)
        self.assertEqual(w["rosters"], CURRENT)
        self.assertEqual(w["roles"], list(ROLES))
        self.assertEqual(len(w["games"]), 480)
        self.assertEqual(len({g["ref"] for g in w["games"]}), 480)
        counts = Counter()
        for game in w["games"]:
            self.assertTrue("2026-01-13" <= game["at"][:10] <= "2026-10-31")
            left, right = game["sides"]
            self.assertNotEqual(left["team"], right["team"])
            self.assertNotEqual(left["won"], right["won"])
            champions = [c for s in (left, right) for n, c in s["roles"]]
            self.assertEqual(len(set(champions)), 10)
            self.assertFalse(set(champions) - set(CHAMPIONS))
            people = [n for n, _, _ in seats(game)]
            self.assertGreaterEqual(len(people), 1)
            self.assertEqual(len(set(people)), len(people))
            counts.update(people)
        self.assertEqual(counts, w["starts"])
        self.assertEqual(sum(counts.values()), 985)

    def test_handle_role_club_and_competition_are_all_required(self):
        loki = dict(
            playername="Loki", team_name="Cloud9", league="WLDs", position="mid"
        )
        self.assertTrue(attributed(loki))
        for bad in (
            dict(playername="loki"),
            dict(team_name="Bulldog Esports"),
            dict(league="LCK"),
            dict(position="top"),
        ):
            self.assertFalse(attributed(loki | bad))
        self.assertEqual(
            window()["excluded"],
            [["Loki", "NLC", "Bulldog Esports", "mid", "2026-01-29 18:25:30"]],
        )

    def test_old_seats_are_not_current_team_synergy(self):
        starts = evidence()
        self.assertEqual(
            {k: sum(map(len, v.values())) for k, v in starts.items()},
            window()["starts"],
        )
        records = starts["Loki"]["Taliyah"]
        self.assertEqual([g["league"] for g in records], ["LCK", "LCK", "LCS"])
        self.assertFalse(any(g["won"] for g in records))
        self.assertNotIn("Twisted Fate", starts["Loki"])
        self.assertEqual(len(starts["Frog"]["Twisted Fate"]), 2)
        self.assertNotIn("Twisted Fate", evidence(True)["Frog"])
        self.assertEqual(len(starts["Loki"]["Ryze"]), 6)
        roles = [starts["Yeon"]["Yunara"], starts["CoreJJ"]["Lulu"]]
        duo = set.intersection(*({g["ref"] for g in games} for games in roles))
        self.assertEqual(len(duo), 3)
        self.assertEqual({g["club"] for games in roles for g in games}, {"Team Liquid"})
        self.assertEqual(sum(map(len, evidence(True)["Frog"].values())), 19)

    def test_older_roles_are_a_separate_window(self):
        from metis.clubs import earlier, historical_edits
        from tools import earlier_roles
        import json

        rows = json.loads(earlier_roles.TARGET.read_text(encoding="utf-8"))
        payload = earlier_roles.serialize(rows)
        self.assertEqual(hashlib.sha256(payload).hexdigest(), earlier_roles.EXPECTED)
        self.assertEqual((len(rows), len({r[-1] for r in rows})), (1180, 687))
        old = earlier()
        for player, champion, starts in (
            ("Morgan", "Poppy", 3),
            ("Josedeodo", "Poppy", 5),
            ("Blaber", "Ivern", 3),
            ("Blaber", "Zyra", 3),
            ("Loki", "Twisted Fate", 1),
            ("Loki", "Taliyah", 10),
        ):
            self.assertEqual(len(old[player][champion]), starts)
        self.assertEqual(
            [g["league"] for g in old["Blaber"]["Zyra"]], ["LCS", "LTA", "LTA N"]
        )
        self.assertNotIn("Zyra", evidence()["Blaber"])
        self.assertNotIn("Poppy", evidence()["Morgan"])
        self.assertEqual(len(evidence()["Josedeodo"]["Poppy"]), 1)
        edits = historical_edits({"Twisted Fate", "Zyra", "Poppy"})
        self.assertIn(("F", "Jungle", "Zyra", True), edits)
        self.assertIn(("S", "Jungle", "Poppy", True), edits)
        self.assertIn(("S", "Top", "Poppy", True), edits)
        self.assertNotIn(("F", "Mid", "Twisted Fate", True), edits)

    @unittest.skipUnless(
        os.environ.get("METIS_CLOSING_SNAPSHOTS"), "Optional older public tables"
    )
    def test_rebuild_earlier(self):
        from tools import earlier_roles

        rows = earlier_roles.projection(Path(os.environ["METIS_CLOSING_SNAPSHOTS"]))
        self.assertEqual(
            earlier_roles.serialize(rows), earlier_roles.TARGET.read_bytes()
        )

    def test_threshold_is_symmetric_and_nested(self):
        broad, primary, narrow = (pools(k) for k in (1, 2, 3))
        senior = pools(2, senior=True)
        for seat in ("F", "S"):
            for role in ROLES:
                self.assertLessEqual(set(narrow[seat][role]), set(primary[seat][role]))
                self.assertLessEqual(set(primary[seat][role]), set(broad[seat][role]))
                self.assertLessEqual(set(senior[seat][role]), set(primary[seat][role]))

    @unittest.skipUnless(
        os.environ.get("METIS_RELEASE_SNAPSHOTS"), "Optional public tables"
    )
    def test_rebuild(self):
        data = extract(Path(os.environ["METIS_RELEASE_SNAPSHOTS"]))
        self.assertEqual(data, window())


if __name__ == "__main__":
    unittest.main()
