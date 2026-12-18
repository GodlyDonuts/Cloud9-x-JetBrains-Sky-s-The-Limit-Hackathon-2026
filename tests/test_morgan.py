from collections import Counter, defaultdict
from datetime import datetime
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from metis.catalog import CHAMPIONS
from metis.role_transfer import FILES
from tools import morgan

PROJECTION = Path(__file__).resolve().parents[1] / "metis/open/morgan.json"


class MorganTests(unittest.TestCase):
    def test_bundled_starts_are_scoped_and_sorted(self):
        payload = PROJECTION.read_text(encoding="utf-8")
        report = json.loads(payload)
        self.assertEqual(morgan.encode(report), payload)
        self.assertEqual(
            tuple(report[k] for k in ("name", "team", "role", "league", "year")),
            ("Morgan", "HANJIN BRION", "Top", "LCK", 2025),
        )
        self.assertEqual(report["source"]["license"], "CC BY 4.0")
        for kind, (filename, digest) in FILES.items():
            pinned = report["source"]["files"][kind]
            self.assertEqual((pinned["filename"], pinned["sha256"]), (filename, digest))
        games = report["games"]
        timestamps = [datetime.strptime(row["at"], "%Y-%m-%d %H:%M") for row in games]
        self.assertEqual(timestamps, sorted(timestamps))
        self.assertTrue(all(morgan.START <= at < morgan.END for at in timestamps))
        self.assertEqual(len(games), len({row["reference"] for row in games}))
        series = defaultdict(list)
        for row in games:
            self.assertEqual(
                set(row),
                {"at", "patch", "game", "vs", "series", "reference", "champion"},
            )
            self.assertIn(row["champion"], CHAMPIONS)
            self.assertRegex(row["patch"], r"^15\.\d{2}$")
            self.assertTrue(row["vs"])
            self.assertNotEqual(row["vs"], report["team"])
            series[row["series"]].append(row)
        for key, rows in series.items():
            self.assertEqual(rows[0]["reference"], key)
            self.assertEqual(
                [row["game"] for row in rows], list(range(1, len(rows) + 1))
            )
            self.assertEqual(len({(row["vs"], row["patch"]) for row in rows}), 1)
        counts = Counter(row["champion"] for row in games)
        self.assertEqual(len(counts), 15)
        self.assertEqual((counts["Gwen"], counts["Shen"]), (6, 1))
        self.assertEqual(
            (len(games), len(series), games[0]["reference"], games[-1]["reference"]),
            (101, 38, "LOLTMNT03_183532", "LOLTMNT01_282880"),
        )
        self.assertEqual(
            report["coverage"],
            {
                "indexed_games": 555,
                "valid_games": 555,
                "valid_series": 209,
                "invalid_groups": 0,
                "boundary_groups": 0,
                "invalid_draft_groups": 0,
                "brion_valid_games": 101,
                "brion_valid_series": 38,
                "morgan_source_starts": 101,
                "morgan_excluded_starts": 0,
                "morgan_games": len(games),
                "morgan_series": len(series),
            },
        )

    def test_digest_check_happens_before_join(self):
        with (
            tempfile.TemporaryDirectory() as directory,
            patch.object(morgan, "read_window") as read,
        ):
            bad = Path(directory) / FILES["players"][0]
            bad.write_bytes(b"not the pinned snapshot")
            with self.assertRaisesRegex(ValueError, "Snapshot checksum mismatch"):
                morgan.build(Path(directory))
            read.assert_not_called()

    def test_exact_start_rejects_a_similar_handle(self):
        row = {
            "game_id": "example",
            "year": "2025",
            "playername": "morgan",
            "position": "top",
            "team_name": "HANJIN BRION",
            "champion": "Gwen",
        }
        with patch.object(morgan, "scoped_rows", return_value=iter([row])):
            with self.assertRaisesRegex(ValueError, "Unexpected identity"):
                morgan.exact_starts(Path("unused"))

    @unittest.skipUnless(
        os.environ.get("METIS_REPLICATION_SNAPSHOTS"),
        "requires pinned local ChainCC snapshots",
    )
    def test_rebuild_matches_bundled_json(self):
        directory = Path(os.environ["METIS_REPLICATION_SNAPSHOTS"])
        self.assertEqual(
            morgan.encode(morgan.build(directory)),
            PROJECTION.read_text(encoding="utf-8"),
        )
