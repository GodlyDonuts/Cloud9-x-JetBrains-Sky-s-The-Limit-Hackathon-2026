import argparse
import csv
import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from tools.validate_challenge_order import (
    CARGO_SLOTS, CHAINCC_SLOTS, IDENTITY, PINS, cargo_cache, cargo_url,
    compare, field_name, read_chaincc,
)


def dataset():
    game = {"ref": "Origin Map", "public": "Public Map", "number": 1,
            "first": "red-team", "second": "blue-team", "redFirst": True}
    fixture = {"ref": "Public Fixture", "event": "NACL/Synthetic",
               "league": "NACL", "maps": [game]}
    chaincc = {}
    rows = []
    for side, name, team_id, first_pick in (
        ("Blue", "Lotus", "blue-team", "FALSE"),
        ("Red", "Other Club", "red-team", "TRUE"),
    ):
        rows.append({
            "game_id": "Origin Map", "side": side, "team_id": team_id, "team_name": name,
            "league": "NACL", "first_pick": first_pick,
            **{key: f"{side}-{key}" for key in CHAINCC_SLOTS},
        })
    chaincc["Origin Map"] = rows
    cargo = {"GameId": "Public Map", "Team1": "Other Club",
             "Team2": "Lotus (North American Team)", "source": "Synthetic Draft",
             "FirstSelection": "Team1"}
    # Team1 is Red in this public row. Its column number alone says nothing about who drafts first.
    for i, source in ((1, rows[1]), (2, rows[0])):
        for action in ("Pick", "Ban"):
            for n in range(1, 6):
                cargo[f"Team{i}{action}{n}"] = source[f"{action.lower()}{n}"]
    return [fixture], chaincc, {"Public Map": [cargo]}


class DraftOrderComparisonTests(unittest.TestCase):
    def test_maps_actual_colors_and_checks_first_selection_separately(self):
        fixtures, chaincc, cargo = dataset()
        result = compare(fixtures, chaincc, cargo, {"NACL": "FirstPickSide"})
        (row,) = result["maps"]
        self.assertEqual(row["fixture"], "Public Fixture")
        self.assertEqual(row["cargo_lines_by_color"], {"Blue": 2, "Red": 1})
        self.assertEqual(row["direct_colors"]["counts"], {"exact": 20})
        self.assertEqual(row["swapped_lines"]["counts"], {"different": 20})
        self.assertEqual(row["first_selection"]["cargo"], "Red")
        self.assertEqual(row["unresolved"], [])
        cargo["Public Map"][0]["FirstSelection"] = "Blue"
        (row,) = compare(fixtures, chaincc, cargo, {"NACL": "FirstPickSide"})["maps"]
        self.assertIn("first_selection_different", row["unresolved"])
        self.assertEqual(row["direct_colors"]["counts"], {"exact": 20})
        chaincc["Origin Map"][0]["first_pick"] = "TRUE"
        (row,) = compare(fixtures, chaincc, cargo, {"NACL": "FirstPickSide"})["maps"]
        self.assertIn("chaincc_first_selection_differs_from_inventory", row["unresolved"])
        self.assertEqual(row["direct_colors"]["counts"], {"exact": 20})

    def test_swapped_lines_are_diagnostic(self):
        fixtures, chaincc, cargo = dataset()
        row = cargo["Public Map"][0]
        for field in CARGO_SLOTS[:10]:
            other = "Team2" + field[5:]
            row[field], row[other] = row[other], row[field]
        (result,) = compare(fixtures, chaincc, cargo, {})["maps"]
        self.assertEqual(result["first_selection"]["status"], "field_not_projected")
        self.assertEqual(result["swapped_lines"]["counts"], {"exact": 20})
        self.assertIn("only_whole_line_swap_exact", result["unresolved"])
        self.assertIn("pick_content", result["unresolved"])

    def test_orders_and_missing_fields_are_distinct(self):
        fixtures, chaincc, cargo = dataset()
        chaincc["Origin Map"][0]["ban1"] = ""
        del cargo["Public Map"][0]["Team2Ban1"]
        cargo["Public Map"][0]["Team2Ban2"] = "None"
        del chaincc["Origin Map"][1]["ban3"]
        source = cargo["Public Map"][0]
        source["Team1Pick1"], source["Team1Pick2"] = source["Team1Pick2"], source["Team1Pick1"]
        result = compare(fixtures, chaincc, cargo, {"NACL": "FirstPick"})
        (row,) = result["maps"]
        self.assertEqual(row["direct_colors"]["counts"], {
            "different": 2, "exact": 15, "missing_on_both": 1,
            "missing_on_cargo": 1, "missing_on_chaincc": 1,
        })
        self.assertEqual(row["missing_fields"]["chaincc"]["Red"], {"ban3": "field_missing"})
        self.assertEqual(row["missing_fields"]["cargo"][0]["missing"], {
            "Team2Ban1": "field_missing", "Team2Ban2": "blank",
        })
        self.assertEqual(row["unresolved"], ["ban_missing_slots", "pick_order"])
        self.assertEqual(result["overall"]["maps_by_unresolved_type"]["pick_order"], 1)

    def test_repeated_public_id_remains_unresolved(self):
        fixtures, chaincc, cargo = dataset()
        cargo["Public Map"] *= 2
        (row,) = compare(fixtures, chaincc, cargo, {"NACL": "FirstPick"})["maps"]
        self.assertIn("cargo_record_ambiguous", row["unresolved"])
        self.assertIsNone(row["direct_colors"])

    def test_query_scope_and_cached_checksum(self):
        fixtures, _, cargo = dataset()
        params = parse_qs(urlsplit(cargo_url(["NACL/Synthetic"], "FirstPick")).query)
        fields = params["fields"][0].split(",")
        self.assertEqual(len(fields), 25)
        self.assertIn("FirstPick=FirstSelection", fields)
        self.assertTrue(set(CARGO_SLOTS) <= set(fields))
        with self.assertRaises(argparse.ArgumentTypeError):
            field_name("Winner")
        with TemporaryDirectory() as work:
            directory = Path(work)
            payload = {"cargoquery": [{"title": cargo["Public Map"][0]}]}
            with patch("tools.validate_challenge_order.subprocess.check_output",
                       return_value=json.dumps(payload).encode()) as mock:
                cached = cargo_cache(directory, fixtures, fetch=True, first_field="FirstPick", pin=True)
                self.assertEqual(cached, cargo_cache(directory, fixtures, fetch=True))
                mock.assert_called_once()
            self.assertTrue((directory / PINS).is_file())
            with (directory / "challenge-draft-NACL.json").open("a") as stream:
                stream.write(" ")
            with self.assertRaisesRegex(ValueError, "Cache checksum mismatch"):
                cargo_cache(directory, fixtures)

    def test_chaincc_projection_uses_eligible_id_and_keeps_column_missing(self):
        fixtures, chaincc, _ = dataset()
        fields = (*IDENTITY, *CHAINCC_SLOTS[:-1], "result")
        rows = chaincc["Origin Map"]
        with TemporaryDirectory() as work:
            path = Path(work) / "synthetic.csv.gz"
            with gzip.open(path, "wt", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(fields)
                writer.writerows([[row.get(field, "ignored") for field in fields] for row in rows])
                writer.writerow(["Unlisted ID", *["ignored"] * (len(fields) - 1)])
            projected = read_chaincc(path, fixtures)
        self.assertEqual(set(projected), {"Origin Map"})
        self.assertTrue(all("result" not in row and "ban5" not in row for row in projected["Origin Map"]))


if __name__ == "__main__":
    unittest.main()
