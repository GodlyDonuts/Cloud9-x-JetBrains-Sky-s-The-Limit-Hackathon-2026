"""Falsify visible-role proposals independently of the app's assignment code."""

from collections import defaultdict
from copy import deepcopy
from itertools import permutations, product
from unittest import TestCase
from unittest.mock import patch

from metis.bridge import minimal_repairs
from metis.catalog import LANES, ROLES
from metis.draft import REPLAYS, history
from metis.lab import context, decision
from metis.players import PLAYERS
from metis.server import api
from metis.visible import (
    POLICIES,
    audit,
    candidate,
    league,
    matched_roles,
    previews,
    series_starts,
)


def reference(state, seat, source):
    """Assign all five slots directly, group by required new permissions."""
    pool = state["pools"][seat]
    prefix = state["games"][-1]
    blocked = set(prefix + state["locked"])
    shown = [prefix[i] for i in ((6, 9, 10) if seat == "F" else (7, 8, 11))]
    by_need = defaultdict(set)
    for roles in permutations(ROLES, 3):
        missing = frozenset((r, c) for r, c in zip(roles, shown) if c not in pool[r])
        if any(r not in source.get(c, ()) for r, c in missing):
            continue
        a, b = (r for r in ROLES if r not in roles)
        for x, y in product(set(pool[a]) - blocked, set(pool[b]) - blocked):
            if x != y:
                by_need[missing].add(tuple(sorted((x, y))))
    k = min(map(len, by_need), default=None)
    minima = {key for key in by_need if len(key) == k}
    permissions = set().union(*minima)
    combined = set().union(*(v for m, v in by_need.items() if m <= permissions))
    common = set.intersection(*(by_need[m] for m in minima)) if minima else set()
    return minima, permissions, combined, common


def allow(config, row):
    cfg = deepcopy(config)
    for seat in "FS":
        for e in row[seat]["permissions"]:
            cfg.setdefault("edits", {}).setdefault(seat, {}).setdefault(e["role"], {})[e["champion"]] = (
                True
            )
    return cfg


class VisibleTests(TestCase):
    def test_every_family_and_fixed_line_against_independent_assignments(self):
        secure = 0
        for record in audit()["rows"]:
            cfg = {"id": record["id"]}
            state = context(cfg)
            for policy in POLICIES:
                with self.subTest(window=cfg["id"], policy=policy):
                    allowed = {"strict": {}, "catalog": LANES, "league": league(state["before"], None)}[
                        policy
                    ]
                    row, pairs = candidate(state, cfg, policy)
                    for seat in "FS":
                        m = row[seat]
                        minima, permissions, joint, common = reference(state, seat, allowed)
                        edges = [(e["role"], e["champion"]) for e in m["permissions"]]
                        self.assertEqual(set(edges), permissions)
                        self.assertEqual(
                            {frozenset(edges[j] for j in opt["edges"]) for opt in m["options"]}, minima
                        )
                        self.assertEqual((m["menu"], m["common"]), (len(joint), len(common)))
                        self.assertEqual(m["fourths"], len(set().union(*joint)))
                        if seat == "S":
                            self.assertEqual(pairs, joint)
                    proposed = allow(cfg, row)
                    result = decision(proposed)["result"]
                    self.assertEqual(row["supported"], "plans" in result)
                    self.assertEqual(row["floor"], result.get("floor"))
                    self.assertEqual(set(row["names"]), {x["name"] for x in result.get("responses", ())})
                    if row["best"] and row["best"]["value"]:
                        best = row["best"]
                        checked = api("/api/fixed-rehearsal", proposed)["row"]
                        self.assertEqual(
                            (checked["mode"], checked["pair"], checked["value"]),
                            (best["mode"], best["pair"], best["value"]),
                        )
                        self.assertEqual(checked["worst"]["score"], best["value"])
                        self.assertIn(checked["worst"]["pair"], pairs)
                        secure += 1
        self.assertGreater(secure, 0)

    def test_counts_and_failures_match_protocol(self):
        data = api("/api/visible-audit", {})
        for k, expected in {
            "strict": (12, 10, 182, 229, 11, 7, 0, 0, 0, 0, 0, 0),
            "catalog": (27, 16, 379, 421, 22, 11, 38, 27, 4, 3, 1, 5),
            "league": (26, 15, 373, 406, 21, 11, 31, 23, 5, 3, 2, 53),
        }.items():
            row = data["totals"]["all"][k]
            self.assertEqual(
                (row["windows"], row["series"], row["retreats"], row["combinedOnly"]), (43, 23, 0, 0)
            )
            self.assertEqual(
                tuple(
                    row[key]
                    for key in (
                        "supported",
                        "supportedSeries",
                        "candidates",
                        "allCandidates",
                        "fourthHits",
                        "pairHits",
                        "approvals",
                        "correct",
                        "unlabeled",
                        "ties",
                        "opponentTies",
                        "variablePairs",
                    )
                ),
                expected,
            )
            playoff = data["totals"]["playoffs"][k]
            self.assertEqual(playoff["unlabeled"], playoff["approvals"])
            self.assertEqual(
                (playoff["supported"], playoff["fourthHits"], playoff["pairHits"]),
                (2, 1, 1) if k == "strict" else (6, 3, 2),
            )
        cases = {r["id"]: r for r in data["rows"]}
        for policy in POLICIES:
            self.assertFalse(cases[26]["results"][policy]["fourthHit"])
            self.assertFalse(cases[92]["results"][policy]["fourthHit"])
            self.assertFalse(cases[209]["results"][policy]["pairHit"])
        self.assertTrue(cases[59]["results"]["catalog"]["fourthHit"])
        self.assertFalse(cases[59]["results"]["catalog"]["pairHit"])

    def test_no_current_series_or_later_picks(self):
        cfg = {"id": 209}
        actual = api("/api/solve", cfg)
        self.assertNotIn("roles", actual)
        self.assertNotIn("actual", actual["visible"])
        self.assertNotIn("roles", actual["visible"])
        game = REPLAYS[209]
        with (
            patch.dict(
                PLAYERS,
                {
                    f"{g['series']}/{g['game']}": {"Cloud9": {"Top": ["invalid"]}}
                    for g in REPLAYS
                    if g["series"] == game["series"]
                },
            ),
            patch.dict(game, actions=game["actions"][:16] + ["withheld"] * 4),
        ):
            league.cache_clear()
            self.assertEqual(api("/api/solve", cfg), actual)
        observed = api("/api/reveal", cfg)
        self.assertEqual(observed["roles"]["Shopify Rebellion"]["Top"], ["Fudge", "Ornn"])
        self.assertEqual(observed["actions"], ["Azir", "Sylas", "Wukong", "Poppy"])
        with self.assertRaises(ValueError):
            api("/api/reveal", {"id": 209, "opponent": "FlyQuest"})
        self.assertFalse(api("/api/solve", {"id": 220}).get("visible"))
        self.assertNotIn("visible", api("/api/solve", {}))
        with self.assertRaises(ValueError):
            previews({"id": 220})

    def test_split_and_legal_denial(self):
        cfg = {"id": 209}
        opened = previews(cfg)
        flex = opened["split"]
        top, jungle = flex["branches"]
        self.assertEqual((top["pairs"], jungle["pairs"], len(flex["common"])), (20, 28, 7))
        self.assertEqual((top["permission"]["support"], jungle["permission"]["support"]), (15, 2))
        self.assertEqual({e["actor"] for e in jungle["history"]}, {"Inspired"})
        self.assertEqual(top["denials"], ["Ambessa"])
        self.assertEqual(top["best"]["pair"], ("Ambessa", "Sylas"))
        self.assertEqual(top["floor"], 3)
        self.assertNotIn("Ambessa", top["lasts"])
        self.assertEqual(len(jungle["lasts"]["Ambessa"]), 7)
        self.assertEqual(opened["methods"]["league"]["S"]["common"], 0)
        changed = allow(cfg, opened["methods"]["league"])
        row = api("/api/fixed-rehearsal", {**changed, "focusFourth": "Ambessa"})["row"]
        self.assertEqual(
            (row["value"], row["opposingPairs"], row["pair"]), (2, 48, ("Sejuani", "Sylas"))
        )
        self.assertEqual(row["challenge"]["pair"], ("Ambessa", "Mel"))
        self.assertEqual(row["challenge"]["enemy"]["Jungle"], "Ornn")
        with self.assertRaises(ValueError):
            api("/api/fixed-rehearsal", {**changed, "focusFourth": "Ornn"})
        with self.assertRaises(ValueError):
            api("/api/fixed-rehearsal", cfg)

    def test_veto_cutoff_and_missing_data(self):
        veto = previews({"id": 209, "edits": {"S": {"Jungle": {"Ornn": False}}}})
        self.assertIsNone(veto["split"])
        self.assertEqual(veto["methods"]["league"]["S"]["menu"], 20)
        self.assertEqual(league("2026-05-01", None)["Ornn"]["Jungle"], 1)
        self.assertFalse(previews({"id": 209, "patchOnly": True})["split"])
        earlier = history("2026-08-30")
        self.assertEqual(series_starts(earlier), series_starts(earlier * 2))
        self.assertEqual(series_starts(earlier, {}), {})
        current = REPLAYS[209]
        self.assertIsNone(matched_roles(current, "Cloud9", {}))
        with self.assertRaises(ValueError):
            matched_roles(current, "Cloud9", {f"{current['series']}/3": {"Cloud9": {}}})
        blocked = {"Ornn", "Kalista", "Nautilus"}
        pool = {
            "Top": [],
            "Jungle": ["Poppy"],
            "Mid": ["Poppy"],
            "Bot": ["Kalista"],
            "Support": ["Nautilus"],
        }
        self.assertEqual(minimal_repairs(sorted(blocked), pool, blocked, {}, LANES), ())
