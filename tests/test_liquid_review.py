from copy import deepcopy
import hashlib
import os
from pathlib import Path
from unittest import TestCase, skipUnless

from metis.liquid_review import FILE, pool, observe, report, screen
from metis.maokai import BANS, position
from metis.server import api
from tools.liquid_window import EXPECTED, FILES, context, extract, window, csv_rows


class ReviewTests(TestCase):
    def test_complete_scope(self):
        r = api("/api/liquid-review", {})
        self.assertEqual(hashlib.sha256(FILE.read_bytes()).hexdigest(), EXPECTED)
        self.assertEqual(r["eligible"], 388)
        self.assertEqual(r["earlier"], 45)
        self.assertEqual(
            {(p["top"], p["jungle"]) for p in r["pairs"]},
            {(t, j) for t in BANS for j in ("Poppy", "Maokai")},
        )
        self.assertEqual(sum(p["earlier"] for p in r["pairs"]), 0)
        for menu in r["menus"]:
            self.assertEqual(len(menu["roles"]), 16)
            self.assertEqual(menu["pairs"], 362)
            self.assertEqual(
                [v["champion"] for v in menu["roles"] if v["takes"]],
                ["Malphite", "Qiyana"],
            )
        self.assertEqual(
            [(v["games"], v["matches"], v["roles"]) for v in r["leagues"].values()],
            [(29, 1, 5), (12, 0, 3)],
        )
        self.assertEqual(r["total"]["games"], 41)
        self.assertEqual(r["total"]["changed"], 0)
        self.assertEqual(r["total"]["roles"], 8)
        self.assertEqual(sum(bool(x) for x in r["total"]["byJungle"].values()), 5)
        self.assertEqual(r["total"]["byJungle"]["Qiyana"], 3)
        (game,) = [g for g in r["games"] if g["match"]]
        self.assertEqual(
            (game["days"], game["game"], game["foe"], game["won"]),
            (113, 3, "LYON", False),
        )
        self.assertEqual((game["side"], game["first"]), ("Blue", False))
        self.assertEqual(game["order"], ["Maokai", "Varus", "Yone", "Rell", "Gragas"])
        self.assertEqual(
            [
                g["top"]
                for g in r["games"]
                if g["jungle"] == "Qiyana" and g["foe"] == "Cloud9"
            ],
            ["Rumble"],
        )
        for g in r["games"]:
            self.assertEqual(set(g["order"]), {r[1] for r in g["lineup"].values()})
        with self.assertRaises(ValueError):
            api("/api/liquid-review", {"ban": "Gragas"})

    def test_player_sensitive_and_independent_of_result(self):
        pre = pool()
        game = deepcopy(next(g for g in report()["games"] if g["match"]))
        for k in ("top", "jungle", "changed", "match", "role", "days"):
            del game[k]
        game["won"] = not game["won"]
        self.assertTrue(observe(pre, [game])["games"][0]["match"])
        game["lineup"]["Jungle"][0] = "Alternate"
        replacement = observe(pre, [game])["games"][0]
        self.assertFalse(replacement["match"] or replacement["role"])
        self.assertEqual(replacement["changed"], ["Jungle"])
        for rows in (
            [game, game],
            [dict(game, league="Other")],
            [dict(game, at=pre["before"])],
        ):
            with self.assertRaises(ValueError):
                observe(pre, rows)
        with self.assertRaises(ValueError):
            screen(position("Gragas", "neeko"))

    def test_reject_corrupt_record(self):
        sample = [
            dict(
                league="MSI",
                date="2026-06-28 03:57:16",
                team_name="Team Liquid",
                game_id="a",
                patch="16.13",
                opponent_team_name="A",
                result="TRUE",
                side="Blue",
                position=role,
                playername="p" + role,
                champion="c" + role,
            )
            for role in ("top", "jng", "mid", "bot", "sup")
        ]
        self.assertEqual(len(window(sample)), 1)
        for rows in (
            sample[1:],
            [*sample, sample[0]],
            [*sample[:4], dict(sample[-1], result="FALSE")],
            [*sample[:4], dict(sample[-1], playername="ptop")],
        ):
            with self.assertRaises(ValueError):
                window(rows)

    @skipUnless(
        os.environ.get("METIS_RESERVE_SNAPSHOTS"), "Needs optional public 2026 records"
    )
    def test_snapshot(self):
        root = Path(os.environ["METIS_RESERVE_SNAPSHOTS"])
        data = list(
            context(
                extract(root / FILES["players"][0]), csv_rows(root / FILES["teams"][0])
            )
        )
        self.assertEqual(observe(pool(), data), report())
