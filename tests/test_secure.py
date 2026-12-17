"""Rules-of-the-game checks with a separate rational-arithmetic oracle."""

from fractions import Fraction as F
from itertools import product
from unittest import TestCase

from metis.secure import (
    SAMPLES,
    TIERS,
    api,
    calibrate,
    minimum_last,
    order_bands,
    Trial,
)


class TestSecure(TestCase):
    def test_two_drakes_and_soul(self):
        d = api({})
        self.assertEqual(d["basis"], 2316)
        self.assertEqual(d["baseline"]["left"], 0)
        self.assertEqual(F(d["soul"]["left"], d["units"]), F(3474, 7))
        self.assertEqual(d["soul"]["target"], 2948)
        self.assertEqual(d["soul"]["short"], 632)
        self.assertEqual(d["soul"]["paths"][0]["reply"], "Smite")
        self.assertFalse(d["baseline"]["clear"])
        self.assertIsNone(d["minimumLast"])
        self.assertGreater(api({"damage": 2947})["soul"]["left"], 0)
        calibrated = api({"damage": 2948})
        self.assertEqual(calibrated["soul"]["left"], 0)
        self.assertEqual(calibrated["soul"]["surplus"], 4)
        self.assertFalse(calibrated["soul"]["clear"])
        self.assertTrue(api({"damage": 2948, "access": False})["soul"]["clear"])

    def test_order_and_missing_carry(self):
        d = api({"damage": 2948, "rend": 1783})
        self.assertEqual(d["minimumLast"], 1783)
        a, b = d["soul"]["paths"]
        self.assertEqual(a["reply"], "Rend")
        self.assertIsNone(b["reply"])
        self.assertEqual(b["state"], "clear")
        self.assertEqual(b["steps"][1]["units"], 19609)
        self.assertFalse(api({"damage": 2948, "rend": 1782})["soul"]["clear"])
        gone = api({"damage": 2948, "rend": 1783, "lost": True})
        self.assertIsNone(gone["minimumLast"])
        self.assertEqual(gone["available"], 1165)
        self.assertEqual(gone["soul"]["short"], 1783)
        self.assertEqual(gone["soul"]["paths"][0]["order"], ["Smite"])
        self.assertEqual(gone["nextDamage"], 4731)
        later = api({"frame": 1})
        self.assertEqual(later["basis"], 402)
        self.assertIsNone(later["minimumLast"])
        self.assertEqual(later["soul"]["target"], 512)

    def test_extra_early_damage_makes_the_tighter_finish_worse(self):
        at = api({"damage": 2948, "rend": 1783})
        proof = at["precision"]
        zone = next(b for b in proof["bands"] if b["order"] == ["Smite", "Rend"])
        self.assertEqual((zone["low"], zone["high"], zone["radius"]), (3716, 3716, 0))
        lo, mid, hi = proof["probes"][0]["cases"]
        self.assertEqual(
            (lo["state"], mid["state"], hi["state"]), ("open", "clear", "short")
        )
        self.assertEqual(lo["steps"][1]["units"], 19595)
        self.assertEqual(hi["steps"][-1]["units"], 10)
        extra = api({"damage": 2948, "rend": 1783, "fixed": 1})
        self.assertFalse(extra["soul"]["clear"])
        self.assertEqual(extra["soul"]["paths"][1]["steps"], lo["steps"])
        self.assertEqual(extra["minimumLast"], 1784)
        self.assertFalse(api({"damage": 2948})["precision"]["bands"])
        self.assertFalse(api({"frame": 1, "damage": 512})["precision"]["bands"])

    def test_fixed_order_envelopes_against_independent_replay(self):
        for enemy, smite, active, available, access in product(
            TIERS, TIERS, (0, 991, 1783, 2080), (True, False), (True, False)
        ):
            t = Trial(
                smite=smite,
                enemy=enemy,
                access=access,
                lost=not available,
                damage=2948,
                rend=active,
                fixed=37,
            )
            bands = list(order_bands(t))
            boundaries = {1, 3716, 8000}
            for band in bands:
                for name in ("low", "high"):
                    boundaries.update(band[name] + i for i in [-1, 0, 1])
            for start in boundaries:
                if start < 1:
                    continue
                entered = start - 37 - F(11, 14) * (2948 - active)
                hits = {"Smite": smite, "Rend": F(11, 14) * active if available else 0}
                actual = set()
                for order in [("Rend", "Smite"), ("Smite", "Rend")]:
                    sequence = []
                    health = entered
                    for name in order:
                        if health <= 0 or access and health <= enemy:
                            break
                        if not hits[name]:
                            continue
                        sequence.append(name)
                        health -= hits[name]
                        if health <= 0:
                            actual.add(tuple(sequence))
                allowed = {
                    tuple(b["order"]) for b in bands if b["low"] <= start <= b["high"]
                }
                self.assertEqual(allowed, actual, (t, start))

    def test_calibration_is_tight_at_both_ends(self):
        for smite, enemy, extra, radius in product(
            TIERS[1:], TIERS[1:], (0, 414, 916, 1212), (0, 1, 10, 50, 100)
        ):
            t = Trial(smite=smite, enemy=enemy, fixed=extra)
            needed = calibrate(t, radius)
            if 3716 - radius - extra <= smite + enemy:
                self.assertIsNone(needed)
                continue
            amount, rend = needed["damage"], needed["rend"]

            def last(start, total, last_rend):
                return start - extra - smite - F(55, 70) * (total - last_rend)

            low, high = 3716 - radius, 3716 + radius
            self.assertGreater(last(low, amount, rend), enemy)
            self.assertLessEqual(last(low, amount, rend - 1), enemy)
            self.assertLessEqual(last(high, amount, 0), 0)
            self.assertGreater(last(high, amount - 1, 0), 0)
            if not radius:
                self.assertEqual(
                    rend,
                    minimum_last(
                        Trial(smite=smite, enemy=enemy, fixed=extra, damage=amount)
                    ),
                )

    def test_exact_tie_is_exposed(self):
        # Exactly 1,400 HP is already lethal to the rival.
        self.assertEqual(api({})["baseline"]["paths"][0]["reply"], "Setup")
        d = api({"fixed": 2316})
        self.assertEqual(d["settings"]["damage"], 0)
        self.assertEqual(d["soul"]["left"], 0)
        self.assertEqual(d["soul"]["paths"][0]["state"], "open")
        for hp in [3716, 3851, 10000]:
            self.assertEqual(
                api({"damage": hp})["baseline"]["paths"][0]["state"], "before"
            )
        self.assertIsNone(api({"access": False})["minimumLast"])
        self.assertTrue(api({"damage": 2948, "enemy": 1000})["soul"]["clear"])
        self.assertEqual(api({"smite": 0})["soul"]["paths"][0]["order"], [])

    def test_repair_after_the_largest_permitted_loss(self):
        for lost in (1, 1400, 20000):
            short = api({"damage": lost, "rend": lost, "lost": True})
            self.assertEqual(short["available"], 0)
            recovered = api({**short["settings"], "damage": short["nextDamage"]})
            self.assertEqual(recovered["available"], 2948)
            self.assertFalse(recovered["soul"]["short"])

    def test_bad_inputs(self):
        for payload in (
            None,
            [],
            0,
            {"frame": 2},
            {"enemy": 1200},
            {"smite": 1500},
            {"fixed": 3717},
            {"damage": True},
            {"damage": 3.0},
            {"damage": -1},
            {"damage": 20001},
            {"damage": 20001, "rend": 20001, "lost": True},
            {"damage": 22001, "rend": 2000, "lost": True},
            {"rend": "100"},
            {"access": 1},
            {"lost": 0},
            {"fixed": -1},
            {"damage": 32, "rend": 33},
            {"rend": 1, "frame": 1},
            {"xyz": 1},
        ):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                api(payload)

    def test_prerequisite_against_all_splits(self):
        for smite, enemy, fixed in product(TIERS[1:], TIERS[1:], (0, 100, 916, 1111)):
            threshold = int((3716 - smite - fixed) / 0.55 * 0.7)
            for damage in (threshold - 1, threshold, threshold + 1, threshold + 321):
                setting = Trial(smite=smite, enemy=enemy, fixed=fixed, damage=damage)
                result = minimum_last(setting)
                # Staying strictly outside the enemy range through our penultimate action
                # and having a lethal last hit are both necessary.
                after = F(3716 - fixed - smite) - F(damage * 55, 70)
                if after > 0:
                    self.assertIsNone(result)
                    continue
                reference = next(
                    (
                        n
                        for n in range(1, damage + 1)
                        if 70 * (3716 - fixed - smite - enemy) > 55 * (damage - n)
                    ),
                    None,
                )
                self.assertEqual(result, reference)

    def test_independent_replay(self):
        # Work in exact HP. Insert an adversary at every boundary in both orders.
        for frame, side, foe, armed, lost in product(
            range(2), TIERS, TIERS, (True, False), (True, False)
        ):
            hp = SAMPLES[frame][1]
            for amount, true in [
                (0, 0),
                (hp - side, 0),
                (920, 330),
                (1304, 100),
                (1884, 0),
                (2948, 0),
                (3100, 100),
                (7000, 250),
            ]:
                r = 0 if frame else amount // 2
                d = api(
                    dict(
                        frame=frame,
                        smite=side,
                        enemy=foe,
                        fixed=true,
                        damage=amount,
                        rend=r,
                        access=armed,
                        lost=lost,
                    )
                )
                for label, ratio in (("baseline", F(1)), ("soul", F(55, 70))):
                    branch = d[label]
                    expected = max(
                        0, hp - true - side - (amount - (r if lost else 0)) * ratio
                    )
                    self.assertEqual(F(branch["left"], d["units"]), expected)
                    for path in branch["paths"]:
                        h = hp - true - (amount - r) * ratio
                        status = "before" if h <= 0 else None
                        actions = [("Setup", h)]
                        for move in path["order"]:
                            if h <= 0:
                                break
                            h -= side if move == "Smite" else r * ratio
                            actions.append((move, h))
                        reply = next(
                            (k for k, n in actions if armed and foe >= n > 0), None
                        )
                        self.assertEqual(path["reply"], reply)
                        self.assertEqual(
                            path["state"],
                            status
                            or ("short" if h > 0 else "open" if reply else "clear"),
                        )
                        self.assertEqual(
                            [(a["after"], F(a["units"], 14)) for a in path["steps"]],
                            [(k, max(0, n)) for k, n in actions],
                        )
