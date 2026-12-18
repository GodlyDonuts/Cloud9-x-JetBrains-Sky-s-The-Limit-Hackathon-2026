"""Equivalence between the compact practice table and full enumerations."""

import json
import unittest
from dataclasses import replace
from itertools import product

from metis.catalog import ROLES
from metis.relay import MODES, VARIANTS, exercise
from metis.relay_book import BANS, coverage, ledger, menus


def unpack(sheet, omitted=(), separate=False):
    """Literal decoder for tests. UI runs its own portfolio optimizer."""
    cells = tuple(product(sheet["fourths"], MODES))
    cover = {}
    for row in sheet["entries"]:
        key = tuple(row["mapping"][r] for r in ROLES)
        if separate and row["mode"] == "side" and row["mover"] == row["holder"]:
            continue
        supply = len(set(row["credits"]) - set(omitted))
        for tier, bits in row["tiers"].items():
            if supply < int(tier):
                continue
            for i, f in enumerate(sheet["fourths"]):
                if int(bits, 16) & (1 << i):
                    cover[key] = cover.get(key, 0) | (
                        1 << cells.index((f, row["mode"]))
                    )
    return cells, dict(sorted(cover.items()))


class TestPractice(unittest.TestCase):
    def test_roundtrip(self):
        for key, opener, third in (
            ("early", "Taliyah", "Ezreal"),
            ("full", "Twisted Fate", "Camille"),
            ("fresh", "Taliyah", "Vi"),
            ("archive", "Taliyah", "Ezreal"),
            ("zyra-shove", "Taliyah", "Ezreal"),
            ("senior", "Taliyah", "Ezreal"),
        ):
            with self.subTest(key=key):
                branch = exercise(VARIANTS[key]).branch(opener, third)
                sheet = ledger(branch, branch.mask_of(BANS))
                self.assertEqual(
                    unpack(json.loads(json.dumps(sheet))), coverage(branch, BANS)
                )

    def test_credits_and_assignments_are_joint_requirements(self):
        base = VARIANTS["early"]
        branch = exercise(base).branch("Taliyah", "Ezreal")
        sheet = ledger(branch, branch.mask_of(BANS))
        for split, shove, roots, leap, follow in product([False, True], repeat=5):
            stripped = (("Zyra", "reset"),) if roots else ()
            if follow:
                stripped += (("Zyra", "start"),)
            rules = replace(
                base,
                sequential=not split,
                shove=not shove,
                strip=stripped,
                jax=not leap,
            )
            # Jax can still initiate for Liquid. Exercise a one-sided
            # intervention without weakening the adversary by accident.
            altered = exercise(rules).branch("Taliyah", "Ezreal")
            if leap:
                from copy import copy

                fixture = copy(altered.study)
                fixture.enemy = branch.study.enemy
                altered = fixture.branch("Taliyah", "Ezreal")
            # A missing credit only affects its corresponding call. Zyra can
            # still initiate when we withhold a defensive root.
            rows = []
            for row in sheet["entries"]:
                ignore = {"Jax"} if leap and row["mode"] == "river" else set()
                if row["mode"] == "river" and follow:
                    ignore.add("Zyra")
                if row["mode"] == "side":
                    if shove:
                        ignore.add("Taliyah")
                    if roots:
                        ignore.add("Zyra")
                rows.append({**row, "credits": tuple(set(row["credits"]) - ignore)})
            found = unpack(dict(sheet, entries=rows), separate=split)
            self.assertEqual(
                found, coverage(altered, BANS), (split, shove, roots, leap, follow)
            )

    def test_hold_one_lineup_across_all_lasts(self):
        branch = exercise(VARIANTS["early"]).branch("Taliyah", "Ezreal")
        sheet = ledger(branch, branch.mask_of(BANS))
        for split in [True, False]:
            cells, cover = unpack(sheet, separate=split)
            self.assertEqual(menus(cells, cover, 1)["covered"], 34)
            self.assertEqual(menus(cells, cover, 3)["covered"], 36)

    def test_shove_has_a_larger_cost_than_a_third_lineup(self):
        base = VARIANTS["early"]
        b = exercise(replace(base, shove=False)).branch("Taliyah", "Ezreal")
        cells, cover = coverage(b, BANS)
        results = [menus(cells, cover, i, "river") for i in (1, 2, 3)]
        self.assertEqual([r["covered"] for r in results], [26, 27, 27])
        self.assertEqual(
            results[1]["remaining"],
            [
                (name, "side")
                for name in (
                    "Gnar",
                    "Gragas",
                    "Jax",
                    "Kled",
                    "Naafiri",
                    "Qiyana",
                    "Sejuani",
                    "Vi",
                    "Wukong",
                )
            ],
        )
        self.assertEqual(results[2]["remaining"], results[1]["remaining"])
        possible = 0
        for mask in cover.values():
            possible |= mask
        self.assertEqual(possible.bit_count(), 27)

    def test_empty_pools(self):
        branch = exercise(VARIANTS["three"]).branch("Taliyah", "Xin Zhao")
        blocked = branch.mask_of(["Ezreal", "Gnar", "Corki", "Gwen"])
        self.assertEqual(ledger(branch, blocked), {"fourths": [], "entries": []})
