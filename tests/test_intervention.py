import unittest
from copy import deepcopy
from metis.draft import picks, validate
from metis.intervention import ability_test, encode, intervention, summary
from metis.lab import context, decision
from metis.search import solve


class InterventionTests(unittest.TestCase):
    def test_hitting_every_breaker_is_stronger_than_the_historical_ban(self):
        r = intervention(dict(target=3))
        self.assertEqual((r["eligible"], r["pairs"], r["prepared"], r["successes"]), (29, 24, 49, 2))
        self.assertEqual(r["current"], "Jax")
        self.assertEqual(r["previous"]["value"], 2)
        self.assertEqual({x["ban"] for x in r["rows"] if x["qualifying"]}, {"Gragas", "Xin Zhao"})
        self.assertEqual(
            r["mandatory"][0],
            dict(role="Top", champion="Twisted Fate", player="Thanatos", count=1, opened=True),
        )
        for x in r["rows"][:2]:
            self.assertEqual(x["pair"], ("Annie", "Malphite"))
            self.assertEqual(x["weak"], 1)
            g = x["breakers"][0]
            self.assertEqual(g["pair"], ("Gragas", "Xin Zhao"))
            self.assertEqual(g["score"], 2)
            self.assertEqual(g["seen"], 1)
            self.assertEqual(g["lastSeen"][0]["order"], [5, 3])
            self.assertIn("Jax", x["released"]["pair"])
        self.assertEqual(r["wider"]["successful"], ["Xin Zhao"])
        w = r["wider"]["solutions"][0]
        self.assertEqual(w["opposingPairs"], 72)
        self.assertEqual(
            {p["pair"] for p in w["breakers"]}, {("Gragas", "Xin Zhao"), ("K'Sante", "Xin Zhao")}
        )
        self.assertEqual(w["pair"], ("Annie", "Malphite"))

    def test_veto_and_per_team_gates(self):
        self.assertEqual(
            intervention(dict(target=3, edits={"F": {"Top": {"Twisted Fate": False}}}))["successes"], 0
        )
        r = intervention(dict(target=3, opponentMinimum=1))
        self.assertEqual(r["successes"], 1)
        self.assertEqual(r["wider"]["successful"], ["Xin Zhao"])
        self.assertFalse(r["wider"]["enabled"])
        s = context(dict(opponentMinimum=1))
        self.assertIn("K'Sante", s["pools"]["S"]["Top"])
        self.assertEqual(context({})["pools"]["F"], s["pools"]["F"])
        self.assertEqual(intervention(dict(target=4))["successes"], 0)

    def test_wider_pools_can_restore_an_unsupported_comparison(self):
        kept = {"Ambessa", "Naafiri", "Neeko", "Viktor", "Ezreal"}
        denied = {
            role: {c: False for c in champs if c not in kept}
            for role, champs in context({})["pools"]["S"].items()
        }
        study = intervention({"edits": {"S": denied}, "target": 3})
        narrow = {r["ban"]: r for r in study["rows"]}
        broad = {r["ban"]: r for r in study["wider"]["solutions"]}
        for name in ("Ambessa", "Naafiri"):
            self.assertEqual(narrow[name]["opposingPairs"], 0)
            self.assertFalse(narrow[name]["qualifying"])
            self.assertIn(name, broad)
            self.assertGreaterEqual(broad[name]["value"], 3)
            self.assertNotIn(name, study["wider"]["successful"])

    def test_independent_solver_all_bans_and_witnesses(self):
        for config in ({}, {"opponentMinimum": 1}, {"id": 152}):
            s = context(config)
            g = s["games"]
            report = summary(s, 3)
            for row in report["rows"]:
                with self.subTest(ban=row["ban"], config=config):
                    probe = g[:-1] + [g[-1][:15] + [row["ban"]]]
                    r = solve(probe, s["pools"], s["scouts"], s["tags"])
                    self.assertEqual(r["bestFixed"]["value"], row["value"])
                    if not row["value"]:
                        continue
                    self.assertEqual(sum(row["worst"]["checks"]), row["value"])
                    for danger in (row["worst"], row["released"]):
                        if not danger:
                            continue
                        a, b = danger["pair"]
                        complete = probe[-1] + [a, *row["pair"], b]
                        validate(probe[:-1] + [complete])
                        self.assertEqual(set(picks(complete, "S")), set(danger["enemy"].values()))
                        self.assertEqual(set(picks(complete, "F")), set(row["mapping"].values()))

    def test_unobserved_s4_is_irrelevant(self):
        s = context({})
        candidate = deepcopy(s["games"])
        candidate[-1][-1] = "Gragas"
        a = intervention(dict(target=3))
        b = intervention(dict(target=3, games=candidate))
        values = lambda r: {x["ban"]: x["value"] for x in r["rows"]}
        self.assertEqual(values(a), values(b))
        self.assertNotEqual(a["current"], b["current"])
        self.assertEqual(b["previous"]["value"], 3)

    def test_mask_semantics_and_boundaries(self):
        inc, mask = encode([("a", "b"), ("b", "c"), ("d", "e")])
        self.assertEqual(inc["b"], 3)
        self.assertEqual(mask ^ inc["b"], 4)
        for config in (
            dict(target=0),
            dict(target=6),
            dict(target=True),
            dict(target=2, opponentMinimum=0),
            dict(target=2, first="Team Liquid"),
            dict(target=2, games=[[]]),
        ):
            with self.assertRaises(ValueError):
                intervention(config)
        self.assertIn("reason", intervention(dict(target=3, before="2026-01-01")))

    def test_yunara_is_a_real_counterexample_to_the_ban_claim(self):
        probe = dict(champion="Yunara", tag="clear", target=3, opponentMinimum=1)
        r = ability_test(probe)
        self.assertFalse(r["before"])
        self.assertEqual(r["baseline"]["successes"], 1)
        self.assertEqual(r["alternate"]["successes"], 41)
        row = r["alternate"]["row"]
        self.assertEqual(row["value"], 3)
        self.assertEqual(row["holder"], "Yunara")
        self.assertEqual(row["mover"], "Twisted Fate")
        self.assertEqual(row["pair"], ("Gwen", "Malphite"))
        g = r["alternate"]["closest"]
        self.assertEqual((g["vs"], g["game"], len(g["matched"])), ("Sentinels", 3, 3))
        self.assertLess(g["at"], "2026-06-13")
        rev = ability_test(dict(probe, traits={"Yunara": ["clear"]}))
        self.assertEqual(r["baseline"], rev["alternate"])
        self.assertEqual(r["alternate"], rev["baseline"])
        self.assertEqual(ability_test(probe), r)
