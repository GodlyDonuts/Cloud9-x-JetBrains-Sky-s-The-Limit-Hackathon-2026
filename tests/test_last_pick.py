"""Stress the information boundary, opponent opportunities and controlled ban switches."""

import json
from copy import deepcopy
from unittest import TestCase

from metis.catalog import CHAMPIONS
from metis.draft import PICKS, REPLAYS, snapshot, validate
from metis.lab import DEFAULT, context
from metis.last_pick import active_prefix, lost_to, replay, reveal
from metis.server import api
from metis.wave import first_seat


def lookup(result):
    return {r["name"]: r for r in result["candidates"]}


class LastPick(TestCase):
    def test_no_withheld_answer_used_even_for_controls(self):
        # Poison the public game at the last action. No role, label or
        # suggestion in the unrevealed response may depend on turn 20.
        wanted = replay({})
        old = REPLAYS[DEFAULT]["actions"]
        try:
            REPLAYS[DEFAULT]["actions"] = old[:19] + ["Not a champion"]
            self.assertEqual(replay({}), wanted)
            self.assertNotIn("Not a champion", json.dumps(wanted))
            self.assertEqual(reveal(DEFAULT)["last"], "Not a champion")
        finally:
            REPLAYS[DEFAULT]["actions"] = old
        self.assertNotIn("last", wanted)
        self.assertEqual(
            api("/api/last-record", {"id": DEFAULT}), {"id": DEFAULT, "last": "Shen"}
        )

    def test_literal_prior_lines(self):
        case = api("/api/last", {})
        self.assertEqual(case["prefix"], REPLAYS[DEFAULT]["actions"][:19])
        self.assertEqual(case["open"], 0)
        self.assertEqual(case["theirGames"], 45)
        self.assertEqual(case["theirSecond"], 17)
        self.assertEqual({r["turns"]["Naafiri"] for r in case["priorFourth"]}, {10, 12})
        self.assertEqual(len(case["priorFourth"]), 4)
        self.assertEqual(
            {
                r["name"]: (
                    r["blocked"]["game"],
                    r["blocked"]["turn"],
                    r["blocked"]["kind"],
                )
                for r in case["old"]
            },
            {
                "Sion": (1, 18, "lock"),
                "Ornn": (2, 20, "lock"),
                "Renekton": (3, 14, "ban"),
            },
        )
        self.assertEqual(
            [r["turns"].get("Shen") for r in case["prior"]], [None, 13, 14, 13]
        )
        self.assertEqual(
            [r["game"] for r in case["similar"] if r["sameSeat"] and r["samePatch"]],
            [4],
        )
        self.assertEqual(case["similar"][0]["shared"], ["Lulu", "Twisted Fate"])
        rows = lookup(case)
        self.assertEqual(
            set(rows), {"Camille", "Gragas", "K'Sante", "Sylas", "Shen", "Yorick"}
        )
        self.assertTrue(
            all(r["roles"] == ["Top"] and not r["priorTogether"] for r in rows.values())
        )
        self.assertEqual(rows["Shen"]["last"], 2)
        self.assertEqual(
            [r["teammates"]["Jungle"] for r in rows["Shen"]["starts"]],
            ["Lee Sin", "Nocturne"],
        )
        self.assertEqual(
            rows["Shen"]["at20"], dict(seen=17, unreleased=0, open=13, chosen=2, locked=2, earlier=2)
        )
        self.assertEqual(rows["Shen"]["priorBans"], 3)
        self.assertEqual(len(rows["Shen"]["lateBans"]), 3)
        self.assertEqual(set(lookup(replay({"depth": 2}))), {"Shen", "Gragas"})

    def test_every_legal_ban_replacement(self):
        orig = REPLAYS[DEFAULT]["actions"][:19]
        old = deepcopy(snapshot(DEFAULT))
        original = replay({})
        self.assertEqual(len(original["bans"]), 134)
        valid = []
        for name in CHAMPIONS:
            if name == "Locke":
                with self.assertRaises(ValueError):
                    replay({"ban": name})
                continue
            board = old[:-1] + [orig[:15] + [name] + orig[16:]]
            try:
                validate(board)
            except ValueError:
                with self.assertRaises(ValueError):
                    replay({"ban": name})
                continue
            valid.append(name)
            candidate = replay({"ban": name})
            self.assertEqual(candidate["recorded"], name == orig[15])
            self.assertEqual(candidate["prefix"], board[-1])
            self.assertNotIn(name, lookup(candidate))
            for last in lookup(candidate):
                validate(board[:-1] + [board[-1] + [last]])
        self.assertEqual(original["bans"], valid)
        self.assertEqual(snapshot(DEFAULT), old)
        jax = lookup(replay(dict(ban="Shen")))["Jax"]
        self.assertEqual((len(jax["starts"]), jax["last"]), (3, 2))

    def test_all_cutoffs_and_at20_against_independent_game_reconstruction(self):
        from metis.draft import ARCHIVE

        for row in first_seat():
            i = row["id"]
            s = context({"id": i})
            for depth in (1, 2):
                case = replay(dict(id=i, depth=depth))
                json.dumps(case, allow_nan=False)
                for candidate in case["candidates"]:
                    c = candidate["name"]
                    opportunities = 0
                    chosen = 0
                    for g in s["scouts"]["S"]["games"]:
                        if g["seat"] != "S":
                            continue
                        earlier = [
                            x
                            for x in ARCHIVE
                            if x["series"] == g["series"] and x["game"] < g["game"]
                        ]
                        active = next(
                            x["actions"]
                            for x in ARCHIVE
                            if x["series"] == g["series"] and x["game"] == g["game"]
                        )
                        if (
                            (c == "Locke" and g["patch"] < "26.13")
                            or any(c == x["actions"][j] for x in earlier for j in PICKS)
                            or c in active[:19]
                        ):
                            continue
                        opportunities += 1
                        chosen += int(c == active[-1])
                    counts = candidate["at20"]
                    self.assertEqual(counts["open"], opportunities)
                    self.assertEqual(counts["chosen"], chosen)
                    self.assertEqual(
                        counts["open"] + counts["locked"] + counts["earlier"] + counts["unreleased"],
                        counts["seen"],
                    )

    def test_expiring_bans_and_invalid_options(self):
        g = snapshot(DEFAULT)
        g[-1] = REPLAYS[DEFAULT]["actions"][:19]
        s = active_prefix(dict(games=g))
        for name in set(g[0][:6]) - set(g[1] + g[2]):
            self.assertIsNone(lost_to(s, name))
        self.assertEqual(api("/api/last", {"config": {"games": g}})["game"], 3)
        self.assertNotIn("bans", api("/api/last", {"config": {"games": g}}))
        for query in (
            dict(depth=True),
            dict(id=-1),
            dict(id=True),
            dict(ban="NA"),
            dict(ban="Lulu"),
            dict(phase=3),
            dict(depth=0),
            dict(config={}),
            dict(id=next(j for j, r in enumerate(REPLAYS) if r["second"] == "Cloud9")),
        ):
            with self.assertRaises(ValueError):
                api("/api/last", query)
