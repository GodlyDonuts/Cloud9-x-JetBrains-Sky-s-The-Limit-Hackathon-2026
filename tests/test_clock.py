"""The decision clock. Histories count different draft orders, never win odds."""

from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import unittest

from metis.clubs import last_seats, window
from metis.draft import picks, validate
from metis.relay import CLOCK_RULES, VARIANTS, exercise
from metis.relay_view import api
from tools.last_seats import TARGET, EXPECTED, encode, extract
from tools.verify_clock import (
    OPENERS,
    BANS,
    KS,
    R,
    S,
    RS,
    Audit,
    chosen,
    read,
    menus,
    universal_predicates,
    permanent_kill,
)


def study(variant="pin", ban="Pantheon", fourth="Xin Zhao"):
    return api(
        dict(
            case=variant,
            goal="react",
            opener=OPENERS[0],
            third=OPENERS[1],
            bans=[*BANS, ban],
            fourth=fourth,
        )
    )


class LastSeatTests(unittest.TestCase):
    def test_complete_second_selection_order(self):
        rows = last_seats()
        games = {g["ref"]: g for g in window()["games"]}
        self.assertEqual(
            Counter(g["team"] for g in rows), {"Team Liquid": 49, "Cloud9": 45}
        )
        self.assertEqual(len({g["ref"] for g in rows}), 94)
        for r in rows:
            acts = r["actions"]
            validate([acts])
            for side, t in zip("FS", games[r["ref"]]["sides"]):
                self.assertEqual(
                    set(picks(acts, side)), {n for player, n in t["roles"]}
                )
        self.assertEqual(hashlib.sha256(TARGET.read_bytes()).hexdigest(), EXPECTED)
        self.assertEqual(encode(json.loads(TARGET.read_bytes())), TARGET.read_bytes())
        records = [r for r in rows if r["team"] == "Team Liquid"]
        self.assertEqual(
            Counter(r["roles"][1] for r in records),
            dict(Top=26, Support=10, Mid=8, Bot=3, Jungle=2),
        )
        jg = [r for r in records if r["roles"][1] == "Jungle"]
        self.assertEqual([r["actions"][19] for r in jg], ["Trundle", "Poppy"])
        self.assertEqual(jg[1]["actions"][16:], ["Rumble", "Vi", "Ambessa", "Poppy"])
        self.assertEqual(
            [
                r["actions"][14]
                for r in records
                if r["day"] == "2026-06-28"
                and r["league"] == "MSI"
                and r["vs"] == "T1"
                and r["game"] == 1
            ],
            ["Poppy"],
        )
        pairs = Counter(tuple(r["roles"]) for r in records)
        self.assertEqual((pairs["Jungle", "Top"], pairs["Top", "Jungle"]), (8, 1))
        self.assertFalse(pairs["Bot", "Jungle"] or pairs["Jungle", "Bot"])

    @unittest.skipUnless(
        os.environ.get("METIS_RELEASE_SNAPSHOTS"), "Optional public snapshots"
    )
    def test_seat_projection(self):
        self.assertEqual(
            encode(extract(Path(os.environ["METIS_RELEASE_SNAPSHOTS"]))),
            TARGET.read_bytes(),
        )


class CommitmentTests(unittest.TestCase):
    def test_both_clocks_and_spell_changes_against_literal_checker(self):
        for key in ("pin", "signal", *CLOCK_RULES):
            with self.subTest(key=key):
                independent = Audit(VARIANTS[key])
                before, after = menus(independent)
                branch = exercise(VARIANTS[key]).branch(*OPENERS)
                self.assertEqual(before, branch.policy("either").options(BANS))
                self.assertEqual(after, branch.policy("react").options(BANS))
                d = study(key)
                self.assertEqual(d["clock"]["early"], before)
                self.assertEqual(d["path"][-1]["holds"], after)
                self.assertEqual(
                    "Pantheon" in after, all(v["react"] for v in d["fourths"].values())
                )
                if key == "pin":
                    self.assertEqual(before, [KS])
                    self.assertEqual(
                        set(branch.free) - set(BANS) - set(after), {"Taliyah"}
                    )
                    self.assertEqual(len(after), 136)

    def test_one_cue_exhaustive_over_both_orders(self):
        audit = Audit()
        _, winners = audit.proof("Pantheon")
        self.assertFalse(set.intersection(*(set(v) for v in winners.values())))
        self.assertEqual(universal_predicates(winners), [(KS, "either", S)])
        covered = audit.validate_policy("Pantheon", chosen, read)
        self.assertEqual(Counter(covered.values()), {R: 49, S: 6, RS: 113})
        self.assertEqual(len(covered), 168)
        self.assertEqual(
            Counter(audit.validate_policy(KS, chosen, read).values()), {R: 49, RS: 122}
        )
        self.assertTrue(permanent_kill(audit, (*BANS, "Taliyah"), KS, "Poppy"))
        d = study()
        self.assertEqual(
            [n for n, g in d["fourths"].items() if not g["either"]],
            ["Maokai", "Poppy", "Xin Zhao"],
        )
        self.assertEqual(len(d["clock"]["edges"]), 88)
        self.assertEqual(len({(f, n) for f, n, _ in d["clock"]["edges"] if f < n}), 88)
        by_pair = {(f, n): t for f, n, t in d["clock"]["edges"]}
        for f in d["fourths"]:
            line = study(fourth=f)
            for n, enemy in line["enemies"].items():
                self.assertEqual(by_pair[tuple(sorted((f, n)))], enemy["tools"])
            expected = [
                t
                for t in line["trials"]
                if any(
                    a["mapping"]["Top"] == chosen(f)[0]
                    and a["mapping"]["Mid"] == "Taliyah"
                    for a in t["seats"]
                )
            ]
            for t in expected:
                mode = R if t["mode"] == "river" else S
                self.assertEqual(
                    {n for n in t["lasts"] if not covered[f, n] & mode}, set(t["lost"])
                )

    def test_hidden_cost_of_another_top_permission(self):
        expected = {
            "pin-ksante": (1, 1),
            "pin-init": (137, 137),
            "pin-top": (0, 1),
            "pin-both": (0, 0),
            "pin-shove": (1, 1),
            "pin-split": (1, 1),
            "pin-zone": (1, 1),
        }
        for case, counts in expected.items():
            d = study(case)
            self.assertEqual(
                (len(d["clock"]["early"]), len(d["path"][-1]["holds"])), counts
            )
        self.assertEqual(study("pin-top")["path"][-1]["holds"], ["Poppy"])
        both = Audit(VARIANTS["pin-both"])
        for f, n in (
            (KS, "Maokai"),
            ("Maokai", "Poppy"),
            (KS, "Poppy"),
            ("Gragas", "Xin Zhao"),
        ):
            self.assertTrue(permanent_kill(both, ("Annie", "Kennen"), f, n))


if __name__ == "__main__":
    unittest.main()
