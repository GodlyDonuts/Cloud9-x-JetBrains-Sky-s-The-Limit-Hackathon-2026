from itertools import product
from unittest import TestCase
from unittest.mock import patch

from metis.catalog import ROLES
from metis.draft import validate
from metis.opposing_grant import Audit, RIVER, SIDE, ban_coverage, summarize
from metis.salvage import RULES
from metis.wave import OTHER, Study, freeze


KENNEN = ("Top", "Kennen")
GRAGAS = ("Jungle", "Gragas")
POPPY = ("Jungle", "Poppy")
MALPHITE = ("Jungle", "Malphite")


def orientations(opening, pools, free):
    """Enumerate open-seat assignments without the production completion helpers."""
    for roles in product(
        *(tuple(role for role in ROLES if c in pools[role]) for c in opening)
    ):
        if len(set(roles)) != len(opening):
            continue
        top, bottom = [role for role in ROLES if role not in roles]
        for x, y in product(
            sorted(free & set(pools[top])), sorted(free & set(pools[bottom]))
        ):
            if x != y:
                yield dict(zip((*roles, top, bottom), (*opening, x, y)))


def separate_search(audit, permission, fourth):
    tl = {role: {*names} for role, names in audit.pools.items()}
    if permission:
        role, champion = permission
        tl[role].add(champion)
    tl_lasts = {
        next(iter(set(mapping.values()) - {*audit.tl, fourth})): set(mapping.values())
        for mapping in orientations(audit.tl, tl, audit.free)
        if fourth in mapping.values()
    }
    own_tags, enemy_tags = audit.state["tags"], audit.enemy_tags

    def count(names, tags, job):
        return sum(job in tags[c] for c in names)

    checks = []
    for mapping in orientations(audit.c9, audit.c9_pools, audit.free - {fourth}):
        names = set(mapping.values())
        pair = tuple(sorted(names - set(audit.c9)))
        river = count(names, own_tags, "start") >= 2 and count(names, own_tags, "zone")
        side_fours = [
            names - {solo}
            for solo in (mapping["Top"], mapping["Mid"])
            if "side" in own_tags[solo]
            and count(names - {solo}, own_tags, "clear")
            and count(names - {solo}, own_tags, "move")
        ]
        failures = []
        legal = set(tl_lasts) - names
        if river:
            failed = {
                last
                for last in legal
                if count(names, own_tags, "start")
                <= count(tl_lasts[last], enemy_tags, "reset")
                and count(names, own_tags, "reach")
                <= count(tl_lasts[last], enemy_tags, "anchor")
            }
            failures.append(("river", failed))
        for four in side_fours:
            failed = {
                last
                for last in legal
                if count(four, own_tags, "reset")
                < count(tl_lasts[last], enemy_tags, "start")
            }
            failures.append(("side", failed))
        checks.append((pair, legal, failures))
    winners = {
        (pair, mode)
        for pair, legal, failures in checks
        for mode, failed in failures
        if legal and not failed
    }
    fixed = set(tl_lasts)
    for _, legal, failures in checks:
        fixed.intersection_update(legal, *(failed for _, failed in failures))
    return len({pair for pair, _, _ in checks}), winners, fixed


class OpposingGrantTests(TestCase):
    def test_baseline_and_permission_tiers(self):
        audit = Audit()
        self.assertEqual(len(audit.baseline), 18)
        self.assertTrue(
            all(b.answers and b.card_lasts == () for b in audit.baseline.values())
        )
        self.assertEqual(audit.evidence(KENNEN)["playerStarts"], 0)
        self.assertEqual(audit.evidence(KENNEN)["leagueStarts"], 3)
        self.assertEqual(audit.evidence(GRAGAS)["leagueStarts"], 0)
        self.assertFalse(audit.evidence(GRAGAS)["newChampion"])
        groups = audit.search()
        for group, expected in {
            "priorStarts": (0, 0, 0, 0),
            "leagueRoles": (61, 7, 6, 1),
            "listedRoles": (66, 5, 5, 0),
            "listedRolesFullPatch": (122, 8, 8, 0),
        }.items():
            summary = summarize(groups[group])
            self.assertEqual(
                (
                    summary["permissions"],
                    summary["card"]["any"],
                    summary["all"]["any"],
                    summary["card"]["onlyNew"],
                ),
                expected,
            )
            self.assertEqual(summary["all"]["onlyNew"], 0)
        with self.assertRaises(ValueError):
            audit.evaluate((KENNEN, POPPY))
        with self.assertRaises(ValueError):
            audit.evaluate(("Top", "Locke"))

    def test_kennen_fixed_last_and_mirror_gragas_flex(self):
        audit = Audit()
        for perm, fourth, pair, last, fixed in (
            (KENNEN, "Wukong", SIDE, "Kennen", ["Kennen"]),
            (GRAGAS, "Gragas", RIVER, "K'Sante", []),
        ):
            with self.subTest(permission=perm):
                witness = audit.witness(perm, fourth)
                self.assertTrue(witness["oldFourth"])
                self.assertTrue(witness["cardFailed"])
                self.assertTrue(witness["allPoliciesFail"])
                self.assertEqual(witness["roleCompletePairs"], 69)
                self.assertEqual(witness["fixedLasts"], fixed)
                self.assertEqual(
                    witness["routesWithCounterLast"], witness["tacticalRoutes"]
                )
                suffix = ["Annie", "Jax", fourth, *pair, last]
                validate([*audit.state["games"][:-1], [*audit.prefix, *suffix]])
                example = next(r for r in witness["replies"] if r["suffix"] == suffix)
                self.assertEqual(
                    example["cloud9Assignment"]["mapping"]["Mid"], "Twisted Fate"
                )
                role, champ = perm
                self.assertTrue(
                    all(m[role] == champ for m in example["liquidAssignments"])
                )
                if perm == KENNEN:
                    self.assertCountEqual(
                        example["liquidTools"]["start"], ["Neeko", "Wukong", "Kennen"]
                    )
                    self.assertCountEqual(
                        example["cloud9Tools"]["reset"], ["Lulu", "Gragas"]
                    )
                else:
                    self.assertCountEqual(
                        example["liquidTools"]["reset"], ["Gragas", "K'Sante"]
                    )
                    self.assertCountEqual(
                        example["liquidTools"]["anchor"], ["Gragas", "K'Sante"]
                    )

    def test_new_fourth_and_surviving_alternatives(self):
        audit = Audit()
        malphite = audit.witness(MALPHITE, "Malphite")
        self.assertFalse(malphite["oldFourth"])
        self.assertTrue(malphite["cardFailed"])
        self.assertIsNone(malphite["cardLasts"])
        self.assertFalse(malphite["allPoliciesFail"])
        self.assertIn((SIDE, "side"), malphite["survivingCards"])
        k_sante = audit.witness(POPPY, "K'Sante")
        self.assertEqual(k_sante["cardLasts"], ("Poppy",))
        self.assertFalse(k_sante["allPoliciesFail"])
        self.assertEqual(len(k_sante["survivingCards"]), 4)

    def test_job_withdrawals(self):
        kennen = Audit(enemy_withdraw=(("Kennen", "start"),)).witness(KENNEN, "Wukong")
        self.assertEqual(kennen["survivingCards"], [(SIDE, "side")])
        for job in ("reset", "anchor"):
            audit = Audit(enemy_withdraw=(("Gragas", job),))
            mirror = audit.witness(GRAGAS, "Gragas")
            self.assertFalse(mirror["cardFailed"])
            self.assertIn((RIVER, "river"), mirror["survivingCards"])
        mirror = Audit(enemy_withdraw=(("Gragas", "start"),)).witness(GRAGAS, "Gragas")
        self.assertTrue(mirror["cardFailed"])
        self.assertFalse(mirror["allPoliciesFail"])
        self.assertTrue(all(mode == "side" for _, mode in mirror["survivingCards"]))

    def test_supported_variants_keep_the_selected_wave_timing(self):
        for variant in RULES:
            with self.subTest(variant=variant):
                audit = Audit(variant)
                witness = audit.witness(KENNEN, "Wukong")
                side = next(
                    r for r in witness["replies"] if tuple(r["suffix"][3:5]) == SIDE
                )
                expected_holder = (
                    "Yunara" if variant.startswith("yunara_") else "Twisted Fate"
                )
                self.assertEqual(side["cloud9Assignment"]["holder"], expected_holder)
                self.assertEqual(side["cloud9Assignment"]["mover"], "Twisted Fate")
                self.assertEqual(witness["fixedLasts"], ["Kennen"])
                self.assertEqual(audit.change(GRAGAS)["allFailOld"], ["Gragas"])

    def test_direct_role_enumeration_agrees(self):
        audit = Audit()
        for perm, fourth in (
            (None, "Wukong"),
            (None, "Gragas"),
            (KENNEN, "Wukong"),
            (GRAGAS, "Gragas"),
            (POPPY, "K'Sante"),
            (MALPHITE, "Malphite"),
        ):
            with self.subTest(permission=perm, fourth=fourth):
                pairs, winners, fixed = separate_search(audit, perm, fourth)
                actual = audit.witness(perm, fourth)
                self.assertEqual(actual["roleCompletePairs"], pairs)
                self.assertEqual(set(actual["survivingCards"]), winners)
                self.assertEqual(set(actual["fixedLasts"]), fixed)

    def test_each_ban_uses_the_same_grant_and_matches_wave(self):
        audit = Audit()
        for perm, covering in ((None, ["Jax"]), (KENNEN, []), (GRAGAS, [])):
            with self.subTest(permission=perm):

                def edited(index, rule):
                    state = freeze(index, rule)
                    state["pools"]["F"]["Jungle"].append("Gragas")
                    if perm:
                        role, champion = perm
                        state["pools"]["S"][role].append(champion)
                    return state

                with patch("metis.wave.freeze", edited):
                    wave = Study(key="both_top_starts")
                result = ban_coverage(perm)
                self.assertEqual(result["testedBans"], 137)
                self.assertEqual(result["coveringBans"], covering)
                for ban in audit.bans:
                    equivalent = ban if ban in wave.codes else OTHER
                    self.assertEqual(
                        result["failures"][ban],
                        sorted(wave.matrix["Annie"][equivalent]),
                    )
        self.assertEqual(
            Audit(second="Kennen").evaluate(KENNEN), Audit(second="Kennen").baseline
        )
