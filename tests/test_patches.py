"""Version boundaries for the public LCS draft archive."""

import unittest

from metis.draft import REPLAYS, scout
from metis.lab import DEFAULT, context
from metis.patches import EARLY, LATE, roster
from tools.verify_rosters import digest


class PatchTests(unittest.TestCase):
    def test_frozen_public_manifests(self):
        self.assertEqual({r["patch"] for r in REPLAYS}, EARLY | LATE)
        for patch in EARLY | LATE:
            current = roster(patch)
            early = patch in EARLY
            self.assertEqual(len(current), 172 if early else 173)
            self.assertEqual(
                digest(current),
                "ec8a81d773f4ac17d79050ec6057cc35e06717b58f19a94ea8b949e1e6bb1282"
                if early
                else "9d824b841ec66988f8a7459ac592b03c5ce8abfc76b79f28e1ebcfb2b4a2a94f",
            )
        with self.assertRaises(ValueError):
            roster("27.08")

    def test_every_recorded_draft_fits_its_patch(self):
        for game in REPLAYS:
            self.assertFalse(set(game["actions"]) - roster(game["patch"]))

    def test_draft_editor_rejects_future_champions(self):
        self.assertEqual(context({"id": DEFAULT})["unreleased"], ["Locke"])
        for change in (
            dict(games=[["Locke"]]),
            dict(edits={"F": {"Mid": {"Locke": True}}}),
        ):
            with self.assertRaisesRegex(ValueError, "unavailable"):
                context({"id": DEFAULT, **change})
        current = context({"prospective": True, "games": [["Locke"]]})
        self.assertEqual(current["unreleased"], [])
        self.assertEqual(current["games"], [["Locke"]])

    def test_fourth_pick_denominator_starts_on_release(self):
        matches = [g for g in REPLAYS if g["second"] == "Team Liquid"]
        games = [g for g in matches if g["patch"] in EARLY]
        self.assertTrue(games)
        self.assertEqual(scout("Team Liquid", games)["opportunities"]["Locke"], 0)
        self.assertGreater(scout("Team Liquid", REPLAYS)["opportunities"]["Locke"], 0)
