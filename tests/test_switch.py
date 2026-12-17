"""Necessary bans and necessary picks with ties, adverse rules and replay proof."""

import unittest
from copy import deepcopy

from metis.draft import REPLAYS
from metis.lab import DEFAULT
from metis.server import api
from metis.switch import study, shared, OBJECTIVES
from metis.wave import VARIANTS
from tools import verify_switch


class SwitchTest(unittest.TestCase):
    def test_exhaustive_public_board(self):
        legal, _, effects, result, whole = verify_switch.calculate()
        self.assertEqual((len(legal), effects), (139, 379))
        for objective in OBJECTIVES:
            d = api("/api/switch", {"objective": objective})
            self.assertEqual(len(d["arms"]), 28)
            other = set(legal) - {g["name"] for g in d["arms"]}
            rows, matched = result[objective]
            for group in d["arms"]:
                self.assertEqual(group["eligible"], 138)
                for name in other if group["name"] == "Other" else [group["name"]]:
                    eligible = sorted(
                        (set(group["groups"]) - {"Other"})
                        | ((other - {name}) if "Other" in group["groups"] else set())
                    )
                    self.assertEqual(
                        (group["score"], eligible, group["forced"]), rows[name]
                    )
                    self.assertEqual(
                        group["sole"], eligible[0] if len(eligible) == 1 else None
                    )
            self.assertEqual(
                {
                    (r["fourth"], r["champion"]): (r["banCount"], r["needCount"])
                    for r in d["reversals"]
                },
                matched,
            )
        self.assertEqual(whole[0], {(("Jungle", "Xin Zhao"), ("Top", "Gwen"))})
        self.assertEqual(whole[1], (2, 3))
        self.assertEqual(whole[2], (1, 4))
        self.assertEqual(len(whole[3][1]), 6)
        self.assertEqual(len(whole[3][2]), 6)

    def test_neutral_multiplicity_and_tie_guard(self):
        r = study()
        groups = {a["name"]: a for a in r["arms"]}
        switch = r["reversals"][0]
        self.assertEqual(len(r["reversals"]), 1)
        self.assertEqual(switch["need"], ["Annie"])
        self.assertEqual([switch["banCount"], switch["needCount"]], [134, 1])
        self.assertEqual(len(switch["ban"]), 23)
        self.assertEqual(groups["Other"]["count"], 112)
        for name in ("K'Sante", "Gragas", "Wukong", "Xin Zhao", "Annie"):
            self.assertNotIn(name, switch["ban"])
        self.assertEqual(groups["Gragas"]["optimal"], 2)
        self.assertIsNone(groups["Gragas"]["sole"])
        self.assertEqual(groups["Jayce"]["sole"], "Xin Zhao")
        self.assertEqual(groups["Annie"]["sole"], "Gragas")
        self.assertEqual(groups["Annie"]["forced"]["Wukong"], ["Xin Zhao"])
        self.assertEqual(shared([]), set())
        self.assertEqual(shared([["a"], []]), set())
        self.assertEqual(study(objective="cover")["reversals"], [])

    def test_sensitivity_and_rejected_configuration(self):
        d = api("/api/switch", {"audit": True})["audit"]
        self.assertEqual(len(d), len(VARIANTS) * len(OBJECTIVES))
        self.assertEqual(
            {r["variant"] for r in d if r["kept"]},
            {"sequential", "yunara_clear", "ambessa_start"},
        )
        self.assertTrue(
            all(r["reversals"] == 0 for r in d if r["objective"] == "cover")
        )
        for body in (
            {"audit": "true"},
            {"id": 111},
            {"objective": "new"},
            {"variant": "other"},
            {"variant": []},
            {"objective": True},
        ):
            with self.assertRaises(ValueError):
                api("/api/switch", body)

    def test_withheld_six_and_result_integrity(self):
        from metis.hinge import cached
        from metis.wave import load

        orig = REPLAYS[DEFAULT]["actions"]
        d = deepcopy(study())
        try:
            REPLAYS[DEFAULT]["actions"] = orig[:14] + ["X"] * 6
            for f in (study, cached, load):
                f.cache_clear()
            self.assertEqual(study(), d)
        finally:
            REPLAYS[DEFAULT]["actions"] = orig
            for f in (study, cached, load):
                f.cache_clear()
