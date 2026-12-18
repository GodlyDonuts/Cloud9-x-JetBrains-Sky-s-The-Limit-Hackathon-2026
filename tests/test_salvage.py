from unittest import TestCase
from unittest.mock import patch

from metis.draft import validate
from metis.salvage import Audit, FIRST
from metis.wave import OTHER, Study, freeze


GRAGAS = ("Jungle", "Gragas")
JAX = ("Top", "Jax")


class SalvageTests(TestCase):
    def test_exhaustive_bounds_and_wider_existing_pool(self):
        audit = Audit()
        self.assertEqual(len(audit.bans), 137)
        self.assertEqual(len(audit.base.matrix[FIRST]), 27)
        self.assertEqual(audit.wins(audit.baseline), [])
        self.assertNotIn("Locke", audit.bans)

        report = audit.search(limit=6)
        for group, counts in {
            "prior_starts": (12, 0, 0),
            "league_roles": (76, 4, 294),
            "catalog_roles": (80, 5, 385),
            "all_roles": (382, 13, 4875),
        }.items():
            row = report[group]
            self.assertEqual((row["permissions"], row["singles"], row["pairs"]), counts)
            self.assertEqual(row["irreduciblePairs"], 0)
        self.assertEqual(report["catalog_roles"]["wideningPairs"], 1)
        for group in ("prior_starts", "catalog_team_1", "catalog_team_2"):
            self.assertEqual(report[group]["allGranted"]["covering"], 0)

    def test_mask_union_matches_wave_solver_with_rebuilt_pools(self):
        for key in ("jax_start", "both_top_starts"):
            audit = Audit(key)
            masks = audit.gains()
            for extra in ((), (JAX,), (GRAGAS,), (JAX, GRAGAS), (("Top", "Kennen"),)):
                with self.subTest(key=key, extra=extra):

                    def edited_freeze(index, variant):
                        state = freeze(index, variant)
                        for role, name in extra:
                            state["pools"]["F"][role].append(name)
                        return state

                    with patch("metis.wave.freeze", edited_freeze):
                        truth = Study(key=key)
                    predicted = audit.baseline | masks.get(extra, 0)
                    for permission in extra:
                        predicted |= masks.get((permission,), 0)
                    expected = [
                        ban
                        for ban in audit.bans
                        if not truth.matrix[FIRST][ban if ban in truth.codes else OTHER]
                    ]
                    self.assertEqual(audit.wins(predicted), expected)
                    self.assertEqual(audit.wins(audit.direct(extra)), expected)

    def test_jax_and_gragas_change_the_legal_branch(self):
        audit = Audit()
        self.assertEqual(audit.wins(audit.direct((JAX,))), [])
        self.assertEqual(audit.wins(audit.direct((GRAGAS,))), ["Jax"])
        self.assertEqual(audit.wins(audit.direct((JAX, GRAGAS))), ["Ambessa", "Jax"])
        self.assertEqual(audit.evidence(GRAGAS)["starts"], 0)
        self.assertEqual(audit.evidence(GRAGAS)["leagueStarts"], 0)
        witness = audit.witness("Jax", (GRAGAS,))
        self.assertEqual(len(witness), 18)
        row = witness["Wukong"]
        self.assertEqual(row["assignment"]["mapping"]["Jungle"], "Gragas")
        self.assertEqual(row["assignment"]["mode"], "side")
        self.assertEqual(row["tools"]["reset"], ("Gragas", "Lulu"))
        self.assertEqual(row["pair"], ("Ambessa", "Gragas"))
        self.assertEqual(
            row["lasts"], ["Camille", "Jayce", "K'Sante", "Shen", "Sylas", "Yorick"]
        )
        for last in row["lasts"]:
            suffix = ["Annie", "Jax", "Wukong", *row["pair"], last]
            validate(audit.state["games"][:-1] + [audit.base.prefix + suffix])

    def test_gragas_repair_depends_on_own_reset_and_keeps_enemy_fixed(self):
        audit = Audit()
        withdrawn = Audit(withdraw=(("Gragas", "reset"),))
        self.assertEqual(withdrawn.wins(withdrawn.direct((GRAGAS,))), [])
        self.assertIn("Gragas", withdrawn.enemy["Wukong", "Gragas"]["reset"])
        self.assertEqual(audit.wins(audit.direct((GRAGAS,))), ["Jax"])
        before = audit.responses("Jax", (GRAGAS,))
        after = withdrawn.responses("Jax", (GRAGAS,))
        self.assertEqual(
            [name for name in after if not after[name]["answers"]], ["Wukong"]
        )
        self.assertEqual(before["Wukong"], {"answers": 1, "side": 1, "river": 0})

        rows = withdrawn.line("Jax", "Wukong", (GRAGAS,))
        forced = [row for row in rows if row["pair"] == ("Ambessa", "Gragas")]
        self.assertEqual(len(forced), 1)
        route = forced[0]
        self.assertEqual(route["tools"]["reset"], ("Lulu",))
        self.assertEqual(len(route["trials"]), 6)
        for trial in route["trials"]:
            self.assertEqual(trial["reasons"], ["exit"])
            self.assertEqual(trial["tools"]["start"], ("Neeko", "Wukong"))

    def test_both_side_gragas_engage_veto_changes_need_for_permission(self):
        veto = Audit(
            withdraw=(("Gragas", "start"),), enemy_withdraw=(("Gragas", "start"),)
        )
        self.assertEqual(veto.wins(veto.baseline), ["Jax"])
        self.assertEqual(veto.wins(veto.direct((GRAGAS,))), ["Jax"])
        witness = veto.witness("Jax")["Wukong"]
        self.assertEqual(witness["pair"], ("Ambessa", "Xin Zhao"))
        self.assertIn("Gragas", witness["lasts"])
        self.assertEqual(
            witness["opposingTools"]["Gragas"]["start"], ("Neeko", "Wukong")
        )

    def test_live_screen_matches_exact_trials(self):
        from itertools import product
        from metis.salvage import api, RULES
        from metis.server import api as route

        for variant in RULES:
            for permit, reset, start in product((True, False), repeat=3):
                result = route(
                    "/api/wave-salvage",
                    dict(variant=variant, permit=permit, reset=reset, start=start),
                )
                with self.subTest(
                    variant=variant, permit=permit, reset=reset, start=start
                ):
                    self.assertEqual(result["covered"], (permit and reset) or not start)
                    self.assertEqual(
                        result["allowed"]["bans"], ["Jax"] if result["covered"] else []
                    )
                    self.assertEqual(
                        len(result["drills"]), result["responses"]["Wukong"]["answers"]
                    )
                    self.assertEqual(
                        len(result["witnesses"]), 18 if result["covered"] else 0
                    )
                    for drill in result["drills"]:
                        a, b = drill["play"], drill["alternative"]
                        self.assertEqual(a["trials"], b["trials"])
                        self.assertEqual(
                            [t["last"] for t in a["trials"]],
                            sorted(t["last"] for t in b["trials"]),
                        )
                        self.assertTrue(all(not t["reasons"] for t in a["trials"]))
                        self.assertEqual(
                            {
                                a["assignments"][0]["holder"],
                                b["assignments"][0]["holder"],
                            },
                            {"Yunara", "Twisted Fate"},
                        )
                        self.assertEqual(
                            a["assignments"][0]["mapping"],
                            b["assignments"][0]["mapping"],
                        )
        for body in (
            {},
            {"variant": "unknown"},
            {"variant": "jax_start", "permit": 1},
            {"variant": "jax_start", "reset": "off"},
        ):
            with self.assertRaises(ValueError):
                api(body)
