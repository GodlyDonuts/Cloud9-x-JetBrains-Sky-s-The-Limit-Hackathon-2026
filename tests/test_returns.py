"""Orbit each decision, verify the temporal boundary and catch answer hints."""

import json
import os
from pathlib import Path
import unittest

from metis.returns import SOURCE, api, _archive
from metis.server import api as serve
from tools.release_inputs import project

SOURCES = os.getenv("METIS_RELEASE_SNAPSHOTS")


class ScoutingReplay(unittest.TestCase):
    def test_two_teams_and_masks(self):
        x = serve("/api/returns", {})
        self.assertEqual(
            (x["id"], x["club"], x["other"]), (79, "Karmine Corp", "Cloud9")
        )
        self.assertEqual(x["full"][:3], ["Vi", "Skarner", "Ashe"])
        self.assertEqual(x["history"].index("Vi") + 1, 10)
        self.assertEqual(x["without"].index("Vi") + 1, 17)
        y = api({"id": x["id"], "mask": ["Vi"]})
        self.assertEqual(y["projection"][0], "Skarner")
        self.assertEqual(y["full"], x["full"])
        self.assertEqual(api({})["projection"], x["full"])
        self.assertEqual(
            api({"id": x["id"], "mask": ["Vi", "Skarner"]})["projection"][0], "Ashe"
        )
        self.assertTrue(
            api({"id": x["id"], "choice": "Vi", "mode": "reveal"})["correct"]
        )
        self.assertFalse(
            api({"id": x["id"], "choice": "Kalista", "mode": "reveal"})["correct"]
        )
        y = api({"id": x["partner"]})
        self.assertEqual((y["club"], y["full"][0]), ("FURIA", "Caitlyn"))
        self.assertEqual(y["partner"], x["id"])
        self.assertTrue(
            api({"id": y["id"], "choice": "Ryze", "mode": "reveal"})["correct"]
        )
        self.assertFalse(
            api({"id": y["id"], "choice": "Caitlyn", "mode": "reveal"})["correct"]
        )

    def test_locked_ranks_and_boundary(self):
        rows = api({"mode": "menu"})["rows"]
        a, features, *_ = _archive()
        hidden = {
            "places",
            "correct",
            "example",
            "picks",
            "opposing",
            "hits",
            "top3",
            "missing",
        }
        warnings = set()
        self.assertFalse(hidden.intersection(api({"mode": "audit"})))
        for item, row, cell in zip(rows, a["decisions"], features, strict=True):
            self.assertFalse(hidden.intersection(item))
            self.assertEqual(set(cell), {"ref", "seat", "counts"})
            p = api({"id": item["id"]})
            self.assertFalse(hidden.intersection(p))
            self.assertTrue(set(item.items()).issubset((k, p[k]) for k in item))
            self.assertEqual(set(p["history"]), set(p["full"]))
            unavailable = set(row["prior_picks"] + sum(row["current_bans"], []))
            self.assertFalse(unavailable.intersection(p["full"]))
            self.assertEqual(p["projection"], p["full"])
            off = api({"id": item["id"], "mask": list(p["signals"])})
            self.assertEqual(off["projection"], p["without"])
            for name in row["places"]:
                expected = row["places"][name]
                self.assertEqual(
                    expected,
                    [
                        p[k].index(name) + 1 if name in p[k] else None
                        for k in ("history", "full", "without")
                    ],
                )
            answer = api({"mode": "reveal", "id": item["id"]})
            self.assertIsNone(answer["correct"])
            self.assertEqual(answer["picks"], row["picks"])
            warnings.update([p["history"][0], p["full"][0]])
        gallery = Path(__file__).resolve().parents[1] / "metis/public/riot/gallery.js"
        files = json.loads(
            gallery.read_text(encoding="utf-8").split("export const gallery = ")[1]
        )
        self.assertEqual(len(warnings), 37)
        final_study = {
            "Camille",
            "Gragas",
            "Jax",
            "Naafiri",
            "Ornn",
            "Renekton",
            "Sejuani",
            "Shen",
            "Sion",
            "Twisted Fate",
            "Yorick",
        }
        from metis.lab import DEFAULT
        from metis.wave import load

        closing = set(load(DEFAULT, "sequential").names)
        self.assertEqual(len(closing), 27)
        from metis.catalog import CHAMPIONS

        self.assertLessEqual(warnings | final_study | closing, set(files))
        self.assertEqual(set(files), set(CHAMPIONS))
        for path in files.values():
            self.assertTrue((gallery.parent / path).is_file())

    def test_bad_requests(self):
        for broken in (
            {"id": False},
            {"id": -1},
            {"id": 183},
            {"id": 1.5},
            {"mode": "audit", "choice": "Vi"},
            {"mode": "reveal"},
            {"mode": "reveal", "id": 79, "choice": "Caitlyn"},
            {"mode": "reveal", "id": 79, "choice": []},
            {"mode": "menu", "mask": []},
            {"mask": "Vi"},
            {"mask": ["Vi", "Vi"]},
            {"mask": ["Ashe"]},
            {"mask": [{}]},
            {"mask": ["Nocturne"]},
            {"mode": "fake"},
        ):
            with self.subTest(case=broken), self.assertRaises(ValueError):
                api(broken)

    @unittest.skipUnless(
        SOURCES, "set METIS_RELEASE_SNAPSHOTS to pinned public ChainCC files"
    )
    def test_counts_match_locked_forecasts(self):
        self.assertEqual(
            project(Path(SOURCES)), (SOURCE / "release-inputs.json").read_bytes()
        )
