from itertools import combinations
from unittest import TestCase

from metis.draft import validate
from metis.opposing_grant import Audit, ban_coverage
from metis.response_test import (
    KENNEN,
    GRAGAS,
    OPTIONS,
    RULES,
    VETOES,
    ban_sweep,
    report,
)
from metis.server import api


class VisibleResponses(TestCase):
    def test_all_bans_and_shortest_orders(self):
        for permission in (GRAGAS, KENNEN):
            audit = Audit()
            full = ban_sweep(audit, permission)
            slow = ban_coverage(permission)
            self.assertEqual(full["failures"], slow["failures"])
            self.assertEqual(full["forced"], 137)
            self.assertEqual(full["covering"], [])
            # A concrete fourth for each ban forces every role-legal pair.
            # Check even choices unable to execute a single setup.
            for ban, choices in full["visible"].items():
                branch = Audit(second=ban)
                fourth = choices[0]
                partners = {
                    next(k for k in pair if k != fourth): branch.enemy(pair)
                    for pair in branch.ends(permission)
                    if fourth in pair
                }
                for pair in branch.own_ends:
                    if fourth in pair:
                        continue
                    plans = [r for r in branch.routes if r.pair == pair]

                    def loses(plan, foe):
                        if plan.mode == "side":
                            return len(plan.tags["reset"]) < len(foe["start"])
                        return len(plan.tags["start"]) <= len(foe["reset"]) and len(
                            plan.tags["reach"]
                        ) <= len(foe["anchor"])

                    self.assertTrue(
                        any(
                            name not in pair
                            and all(loses(plan, enemy) for plan in plans)
                            for name, enemy in partners.items()
                        ),
                        (ban, fourth, pair),
                    )

    def test_hidden_gragas_survives_every_public_pair_with_or_without_ambessa(self):
        for variant in RULES:
            with self.subTest(variant):
                data = api("/api/wave-counter", dict(variant=variant))
                roles = data["totals"]
                self.assertEqual(len(roles["Top"]["partners"]), 10)
                self.assertEqual(len(roles["Jungle"]["partners"]), 7)
                self.assertEqual(len(roles["Hidden"]["partners"]), 17)
                both = "both" in variant
                self.assertEqual(roles["Top"]["passes"], 3 if both else 2)
                self.assertEqual(roles["Jungle"]["passes"], 1 if both else 3)
                self.assertEqual(roles["Hidden"]["passes"], 0)
                self.assertEqual(roles["Hidden"]["blocked"], 69)
                self.assertEqual(data["tactical"], 25)
                self.assertEqual(data["routes"], 26 if both else 25)
                self.assertEqual(
                    data["menus"], [("K'Sante", "Naafiri"), ("K'Sante", "Skarner")]
                )
                self.assertEqual(data["permission"]["playerStarts"], 0)
                self.assertEqual(data["topGragas"], len(data["priorTop"]))
                self.assertEqual(data["topGragas"], 2)
                self.assertEqual(data["forced"], 137)
                study = Audit(variant)
                names = data["opponents"]
                minimum = []
                for length in (1, 2):
                    for opt in combinations(sorted(names), length):
                        if all(
                            any(
                                k not in p["pair"]
                                and all(k in bad for bad in p["failures"])
                                for k in opt
                            )
                            for p in data["rows"]
                        ):
                            minimum.append(opt)
                self.assertEqual(data["menus"], minimum)
                for row in data["rows"]:
                    role_replies = row["cases"]
                    pair = row["pair"]
                    last = row["reply"]
                    validate(
                        study.state["games"][:-1]
                        + [[*study.prefix, "Annie", "Jax", "Gragas", *pair, last]]
                    )
                    self.assertIn(last, role_replies["Hidden"]["counters"])
                    for role in ("Top", "Jungle"):
                        self.assertTrue(role_replies[role]["lasts"])
                        self.assertEqual(
                            set(role_replies[role]["lasts"]),
                            set(roles[role]["partners"]) - set(pair),
                        )
                    if pair == ("Ambessa", "Wukong") and both:
                        self.assertEqual(len(row["routes"]), 2)
                        self.assertEqual(
                            role_replies["Hidden"]["counters"], ["K'Sante"]
                        )
                    if pair == ("Malphite", "Wukong"):
                        self.assertEqual(last, "K'Sante")
                        self.assertEqual(role_replies["Top"]["passes"], [0])
                    if pair == ("Ambessa", "Xin Zhao"):
                        self.assertEqual(last, "Naafiri")
                        self.assertEqual(role_replies["Jungle"]["passes"], [0])

    def test_no_omniscient_choice_of_last_when_the_same_pair_can_switch(self):
        r = report("both_top_starts", "Gragas", "start")
        flexible = next(p for p in r["rows"] if p["pair"] == ("Ambessa", "Wukong"))
        the_test = flexible["cases"]["Hidden"]
        self.assertEqual(the_test["passes"], [])
        self.assertEqual(the_test["counters"], [])
        self.assertEqual(len(the_test["lasts"]), 15)
        self.assertEqual(
            flexible["routes"][0]["assignment"]["mapping"],
            flexible["routes"][1]["assignment"]["mapping"],
        )
        self.assertEqual(flexible["failures"][0], ["K'Sante"])
        self.assertEqual(
            set(flexible["failures"][1]), {"Naafiri", "Sejuani", "Skarner", "Vi"}
        )
        self.assertEqual(r["totals"]["Hidden"]["passes"], 3)
        self.assertEqual(r["totals"]["Hidden"]["blocked"], 65)

    def test_role_vetoes_only_change_liquid_tools(self):
        for name in OPTIONS:
            base = report("both_top_starts", name, "")
            for veto in VETOES[name]:
                active = report("both_top_starts", name, veto)
                self.assertEqual(active["covering"], ["Jax"])
                self.assertEqual(active["forced"], 136)
                self.assertFalse(active["menus"])
                self.assertEqual(
                    [r["routes"] for r in base["rows"]],
                    [r["routes"] for r in active["rows"]],
                )
                self.assertGreater(active["totals"]["Hidden"]["passes"], 0)

    def test_kennen_visible_threat_and_tiers(self):
        for variant in RULES:
            data = api("/api/wave-counter", dict(variant=variant, name="Kennen"))
            self.assertEqual(
                data["lck"], dict(year=2025, name="Morgan", games=101, picks=0)
            )
            self.assertEqual(data["menus"], [("Kennen",)])
            self.assertEqual(data["totals"]["Hidden"]["blocked"], 69)
            self.assertTrue(all(r["reply"] == "Kennen" for r in data["rows"]))
        study = api("/api/wave-counter", dict(variant="both_top_starts", tiers=True))
        self.assertEqual(study["leagueRoles"]["permissions"], 61)
        self.assertEqual(study["leagueRoles"]["all"]["any"], 6)
        self.assertEqual(study["leagueRoles"]["card"]["any"], 7)
        for bad in (
            {"variant": None},
            {"name": []},
            {"name": "Ivern"},
            {"veto": 1},
            {"name": "Kennen", "veto": "reset"},
        ):
            with self.assertRaises(ValueError):
                api("/api/wave-counter", {"variant": "both_top_starts", **bad})
