from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools.challenge_calendar import (
    EXCLUDED_EVENT, canonical_name, complete_fixture, join, pinned,
)


def fake_match(event="North American Challengers League/2026 Season/Spring Season"):
    published = {}
    observed = {}
    for number, hour in ((1, 19), (2, 20)):
        public = f"Public {number}"
        sides = {"Blue": "lotus", "Red": "blotter"}
        published[public] = {
            "row": {"series": "Fixture", "event": event, "bo": "3"},
            "league": "NACL",
            "teams": frozenset(sides.values()),
            "sides": sides,
            "number": number,
            "at": datetime(2026, 4, 11, 20),
        }
        observed[f"Observed {number}"] = [
            {
                "league": "NACL", "year": "2026", "date": f"2026-04-11 {hour}:50:00",
                "game_number": str(number), "split": "" if event == EXCLUDED_EVENT else "Spring",
                "playoffs": "FALSE", "side": side, "team_name": team,
                "opponent_team_name": opponent, "team_id": team_id, "first_pick": seat,
            }
            for side, team, opponent, team_id, seat in (
                ("Blue", "Lotus", "BL Otter", "12", "FALSE"),
                ("Red", "BL Otter", "Lotus", "29", "TRUE"),
            )
        ]
    return published, observed


class ChallengeCalendarTests(unittest.TestCase):
    def test_unique_join_uses_first_selection_and_earlier_cutoff(self):
        schedule, observed = fake_match()
        (fixture,) = join(schedule, dict(reversed(tuple(observed.items()))))
        self.assertEqual(fixture["cutoff"], "2026-04-11T19:50:00")
        self.assertEqual(fixture["scheduled"], "2026-04-11T20:00:00")
        self.assertEqual(fixture["maps"][0], {
            "ref": "Observed 1", "public": "Public 1", "number": 1, "first": "29",
            "second": "12", "redFirst": True, "at": "2026-04-11T19:50:00",
        })
        self.assertEqual(fixture["maps"][1]["number"], 2)
        self.assertEqual(canonical_name("Lotus (North American Team)"), "lotus")

    def test_rejects_absent_ambiguous_or_misaligned_metadata(self):
        schedule, observed = fake_match()
        with self.assertRaisesRegex(ValueError, "1 schedule maps lack"):
            join(schedule, {"Observed 1": observed["Observed 1"]})
        with self.assertRaisesRegex(ValueError, "No unique unused"):
            join({**schedule, "Duplicate": schedule["Public 1"]}, observed)
        for row in observed["Observed 1"]:
            row["split"] = "Summer"
        with self.assertRaisesRegex(ValueError, "Stage disagreement"):
            join(schedule, observed)
        for row in observed["Observed 1"]:
            row["split"] = "Spring"
        observed["Observed 2"][1]["first_pick"] = "FALSE"
        with self.assertRaisesRegex(ValueError, "Invalid team metadata"):
            join(schedule, observed)

    def test_rejects_incomplete_fixture_and_changing_team_ids(self):
        schedule, observed = fake_match()
        (fixture,) = join(schedule, observed)
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            complete_fixture({**fixture, "maps": fixture["maps"][:1]})
        observed["Observed 2"][0]["team_id"] = "600"
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            join(schedule, observed)

    def test_excluded_promotion_is_joined_but_absent_from_inventory(self):
        schedule, observed = fake_match(EXCLUDED_EVENT)
        observed["Observed 1"][1]["team_id"] = ""
        self.assertEqual(join(schedule, observed), [])
        with self.assertRaisesRegex(ValueError, "1 schedule maps lack"):
            join(schedule, {"Observed 1": observed["Observed 1"]})

    def test_pin_rejects_replacement_snapshot(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "schedule.json"
            path.write_bytes(b"[]")
            with self.assertRaisesRegex(ValueError, "Snapshot checksum mismatch"):
                pinned(path, "0" * 64)


if __name__ == "__main__":
    unittest.main()
