"""The champion cap, role exceptions and archive are separate claims."""

from dataclasses import replace
import hashlib
import os
from pathlib import Path
import unittest

from metis.draft import snapshot, validate
from metis.fifth import archive, check_roles, inputs
from metis.lab import DEFAULT
from metis.relay import exercise, fifth_rules
from metis.relay_view import api
from tools.check_reuse import LINES, OPENINGS, follows
from tools.first_contact import EXPECTED, TARGET, rebuild
from tools.verify_fifth import (
    Audit,
    FOURS,
    FOUR,
    LILLIA,
    PATCH,
    REBUILD,
    K,
    X,
    check_floor,
    canonical,
    reuse,
    swaps,
    verify_exceptions,
)


class Five(unittest.TestCase):
    def test_role_products_and_new_denominators(self):
        for bits in range(32):
            study = exercise(fifth_rules(bits))
            a = Audit(bits)
            pairs, orders = check_roles(study)
            self.assertEqual(orders, len(a.ends))
            self.assertEqual(pairs, len(a.top) * len(a.jungle) - 1)
            self.assertEqual(set(study.thirds("Annie")), a.thirds)
            real = {
                (s["mapping"]["Top"], s["mapping"]["Jungle"])
                for r in study.routes["Annie"]
                if r.mode == "river"
                for s in r.seats
            }
            self.assertEqual(real, set(a.cards))
            self.assertTrue(a.protected(PATCH, REBUILD) >= 3)
        for bits in (-1, False, 32, 16.0):
            with self.assertRaises(ValueError):
                fifth_rules(bits)

    def test_four_to_five_and_back(self):
        for bits, expected in ((0, FOUR), (1, set()), (17, LILLIA)):
            a = Audit(bits)
            study = a.candidates()
            self.assertEqual(len(study["valid"]), FOURS.get(bits, 0))
            self.assertEqual(canonical(study["valid"]), canonical(expected))
            self.assertTrue(all(a.protected(b) >= 3 for b in expected))
            if not bits:
                self.assertEqual(
                    [study[k] for k in ("total", "remaining", "live")],
                    [10009125, 123410, 252],
                )

    def test_last_pick_cache_still_requires_one_pair_for_every_last(self):
        audit = Audit(1)
        book = (
            ("Gnar", "Malphite"),
            ("Jax", "Ambessa"),
            (K, "Nidalee"),
            ("Kennen", "Skarner"),
            ("Jayce", "Wukong"),
        )
        self.assertEqual(audit.literal(book), (502320, 5965))
        with self.assertRaises(AssertionError):
            audit.literal(book[:-1])
        for (third, fourth), pool in audit.ends.items():
            answers = audit.responses(book, third, fourth)
            # Test one removal, a fully depleted pool and a denied pair. A last
            # picked by Cloud9 is unavailable, as is a pair hit by a ban.
            for banned in [set(), *({x} for x in pool), pool, {"Jayce", "Wukong"}]:
                cached = {
                    pair
                    for pair, lasts, losing in answers
                    if banned.isdisjoint(pair)
                    and not lasts <= banned
                    and losing <= banned
                }
                direct = set()
                for pair in book:
                    lasts = pool.difference(pair, banned)
                    if (
                        banned.isdisjoint(pair)
                        and lasts
                        and all(audit.win(pair, third, fourth, last) for last in lasts)
                    ):
                        direct.add(pair)
                self.assertEqual(cached, direct, (third, fourth, banned))

    def test_scan_all_singletons_and_unavailable_starter(self):
        verify_exceptions()
        source = inputs()
        game = source["game"]
        self.assertEqual(game["ref"], "LOLTMNT01_382451")
        self.assertTrue(
            {"Josedeodo", "Yeon", "CoreJJ"} <= {p for p, _ in game["sides"][0]["roles"]}
        )
        self.assertEqual(source["ownGame"]["ref"], "LOLTMNT02_479649")
        self.assertFalse(source["ownGame"]["sides"][1]["won"])
        self.assertEqual(len(source["singles"]), 37)
        self.assertNotIn(
            ("S", "Jungle", "Poppy"),
            {(r["seat"], r["role"], r["name"]) for r in source["singles"]},
        )

    def test_swaps_preserve_the_four_and_only_one_repeats_the_exact_five(self):
        audit = Audit(1)
        previous = archive()["pairs"]
        menu = swaps(audit, next(iter(FOUR)))
        self.assertEqual(len(menu), 40)
        for first in FOUR:
            self.assertSetEqual(swaps(audit, first), menu)
        records = {pair: previous.get("|".join(pair), {}) for pair in menu}
        self.assertEqual(sum(bool(x.get("prior")) for x in records.values()), 37)
        seen = {k: v["priorCore"] for k, v in records.items() if v.get("priorCore")}
        self.assertEqual(
            seen,
            {
                ("Jayce", "Wukong"): 2,
                ("Renekton", "Naafiri"): 1,
                ("Vayne", "Wukong"): 1,
                ("Gwen", "Naafiri"): 1,
            },
        )

    def test_reusing_the_top_who_lost_skarner(self):
        a = Audit(1)
        for opening in OPENINGS:
            top = next(t for t, j in opening if j == "Skarner")
            self.assertEqual(
                reuse(a, opening),
                {(top, j) for j in ("Naafiri", "Poppy", "Sejuani", "Vi", "Wukong")},
            )
        self.assertEqual(reuse(Audit(5), OPENINGS[0]), set())
        self.assertEqual(a.literal((*OPENINGS[0], ("Kennen", "Wukong")))[0], 502320)

    def test_one_ban_erases_follow_only_repair_but_not_all_lineups(self):
        a = Audit(1)
        opening = OPENINGS[0]
        extra = reuse(a, opening)
        choices = set(opening) | swaps(a, opening) | extra
        film = follows(a, LINES["film"])
        edit = follows(a, LINES["edit"])
        self.assertEqual((len(film), len(edit)), (13, 13))
        self.assertEqual(choices & film, extra)
        self.assertFalse(choices & edit)
        self.assertIn((K, "Wukong"), edit)
        self.assertEqual(
            [i for i, (x, y) in enumerate(zip(*LINES.values()), 12) if x != y], [15]
        )

    def test_replay_bound_and_direct_hold(self):
        for bits, third, fourth, bans, want in [
            (1, "Gnar", "Skarner", ["Jax", X, K, "Pantheon"], ("Jayce", "Wukong")),
            (1, "Gnar", "Skarner", ["Jax", X, K, "Pantheon"], ("Kennen", "Wukong")),
            (17, "Gnar", "Skarner", ["Jax", X, K, "Pantheon"], ("Kennen", "Lillia")),
            (15, K, X, ["Ambessa", "Pantheon", "Gnar", "Aatrox"], ("Jax", "Vi")),
            (1, K, "Maokai", ["Ambessa", X, "Gnar", "Pantheon"], ("Jax", "Vi")),
        ]:
            r = api(
                dict(
                    case=f"fifth-{bits}",
                    goal="react",
                    third=third,
                    fourth=fourth,
                    bans=bans,
                )
            )
            self.assertEqual(
                (r["opener"], r["third"], r["fourth"]), ("Annie", third, fourth)
            )
            self.assertEqual(r["bans"], bans)
            found = [
                t
                for t in r["trials"]
                if t["mode"] == "river"
                and any(
                    (s["mapping"]["Top"], s["mapping"]["Jungle"]) == want
                    for s in t["seats"]
                )
            ]
            self.assertEqual(len(found), 1)
            case = found[0]
            self.assertEqual(case["lost"], [])
            self.assertEqual(case["lasts"], ["Corki", "Ezreal", "Senna"])
            for end in case["lasts"]:
                validate(
                    snapshot(DEFAULT)[:-1]
                    + [r["prefix"] + ["Annie", third, *bans, fourth, *want, end]]
                )

    def test_falsify_the_opener(self):
        # Rerun the *unrestricted* solver with Annie as follow-up only.
        b = exercise(replace(fifth_rules(1), strip=(("Annie", "start"),)))
        failures = {
            n
            for n in b.thirds("Annie")
            if not b.branch("Annie", n).policy("river").holds()
        }
        self.assertEqual(
            failures,
            {"Corki", "Ezreal", "Gragas", K, "Maokai", "Poppy", "Senna", X},
        )


class ArchiveTests(unittest.TestCase):
    def test_carry_and_starter_contrast(self):
        self.assertEqual(hashlib.sha256(TARGET.read_bytes()).hexdigest(), EXPECTED)
        d = archive()
        self.assertEqual((d["scope"]["games"], d["scope"]["priorBoard"]), (9501, 261))
        self.assertEqual(d["scope"]["unknown"], {})
        self.assertEqual(d["inclusive"]["scope"]["games"], 9962)
        examples = [
            g
            for g in d["games"] + d["inclusive"]["games"]
            if [v[1] for v in g["roles"]]
            == ["Jayce", "Wukong", "Annie", "Yunara", "Lulu"]
        ]
        self.assertEqual(len(examples), 2)
        self.assertEqual([g["other"][2] for g in examples], ["Viktor", "Viktor"])
        self.assertEqual([g["won"] for g in examples], [True, False])
        self.assertEqual(
            [
                (sum(g["gold"][1]), sum(g["gold"][1][1:3]), g["gold"][1][3])
                for g in examples
            ],
            [(3455, 1545, 1196), (1935, -1137, 2257)],
        )
        self.assertEqual(d["pairs"]["Jayce|Wukong"]["withCore"], 2)
        self.assertEqual(d["pairs"]["Jayce|Wukong"]["all"], 67)
        self.assertEqual(d["pairs"].get("Kennen|Lillia"), None)

    def test_club_ids_change_the_number_and_preserve_the_pivot(self):
        d = archive()
        for table, floor in ((d, 26), (d["inclusive"], 27)):
            for bits in (1, 15, 16):
                check_floor(Audit(bits), table, floor)
            self.assertEqual(len(table["examples"]["Jax|Vi"]), floor)
            for k, rows in table["examples"].items():
                self.assertEqual(
                    sum(r[6] == "16.11" for r in rows), table["pairs"][k]["priorBoard"]
                )
                self.assertTrue(all(r[0] < "2026-06-13" for r in rows))

        def diff(v):
            return {r[5] for r in v["examples"]["Jax|Vi"]}

        self.assertEqual(diff(d["inclusive"]) - diff(d), {"LOLTMNT06_167142"})

    @unittest.skipUnless(
        os.getenv("METIS_RELEASE_SNAPSHOTS"), "optional 2026 public files"
    )
    def test_archive_rebuild(self):
        rebuild(Path(os.environ["METIS_RELEASE_SNAPSHOTS"]))
