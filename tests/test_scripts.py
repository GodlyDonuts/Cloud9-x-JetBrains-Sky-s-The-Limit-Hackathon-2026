"""A fixed last pick must survive legal theft as well as the stated jobs."""

import json
from unittest import TestCase
from unittest.mock import patch

from metis import wave, scripts
from metis.server import api
from metis.draft import snapshot
from tools.audit_scripts import audit, winning_scripts, VARIANTS


class ScriptProof(TestCase):
    def test_check_every_script_against_raw_enumeration(self):
        for scenario in VARIANTS:
            with self.subTest(scenario=scenario):
                data = audit(scenario, include_details=True)
                key = "default" if scenario == "split" else scenario
                result = scripts.study(key)
                self.assertEqual((len(result["rows"]), result["bans"]), (27, 137))
                self.assertEqual(result["games"], 45)
                self.assertEqual(result["familiar"], dict(bans=1, effects=1))
                if result["covered"]["bans"] == 137:
                    self.assertIn(
                        tuple(sorted((r["fourth"], r["last"]) for r in result["book"])),
                        data["minimumBooks"],
                    )
                    self.assertEqual(result["fewestNew"], 2)
                    self.assertEqual(result["fewestNames"], 4)
                    self.assertEqual(result["solutions"], len(data["minimumBooks"]))
                for row in result["rows"]:
                    trial = data["compressed"][row["ban"]]
                    self.assertEqual(
                        {(o["fourth"], o["last"]) for o in row["options"]},
                        winning_scripts(trial),
                    )
                    self.assertEqual(
                        set(row["adaptive"]),
                        {k for k, v in trial.items() if v["adaptiveWin"]},
                    )
                    if row["order"]:
                        chosen = trial[row["order"]["fourth"]]
                        self.assertEqual(
                            chosen["roleCompleteC9Pairs"], row["order"]["roles"]
                        )
                        self.assertEqual(
                            chosen["macroQualifiedC9Pairs"], row["order"]["qualified"]
                        )

    def test_live_rule_switch(self):
        for name in ("", "yunara_"):
            for key, opp, count in (
                ("ambessa_start", "Ambessa", (13, 0)),
                ("jax_start", "Jax", (0, 0)),
                ("both_top_starts", "Jax", (0, 0)),
            ):
                response = api(
                    "/api/wave-scripts",
                    dict(
                        variant=name + key, second="Gragas", fourth="Wukong", last=opp
                    ),
                )
                self.assertEqual((response["roles"], response["qualified"]), (60, 20))
                self.assertEqual((response["stolen"], response["passes"]), count)
                self.assertEqual(response["fixed"], opp == "Jax")
                json.dumps(response, allow_nan=False)
        for key in ("sequential", "yunara_clear"):
            result = scripts.api(
                dict(variant=key, second="Gragas", fourth="Wukong", last="Jax")
            )
            self.assertEqual(result["passes"], 3)
            self.assertFalse(result["fixed"])

    def test_no_spoiler_paths(self):
        games = snapshot(153)
        original = scripts.study("jax_start")
        games[-1][14:] = ["Jax"] * 6
        wave.load.cache_clear()
        scripts.study.cache_clear()
        try:
            with patch.object(wave, "snapshot", return_value=games):
                self.assertEqual(scripts.study("jax_start"), original)
        finally:
            wave.load.cache_clear()
            scripts.study.cache_clear()

    def test_empty_or_illegal_script(self):
        for bad in (
            dict(variant=1),
            dict(variant=[]),
            dict(second="Annie"),
            dict(second="Gragas", fourth="Jax"),
            dict(last="Jax"),
            dict(second="Gragas", fourth="Wukong", last="Gragas"),
            dict(second="Gragas", fourth=[], last="Jax"),
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                scripts.api({"variant": "sequential", **bad})

    def test_synthetic_exact_cover(self):
        # Duplicate masks give distinct books. Count novel pairs unordered.
        a, b, c = ("A", "B"), ("A", "C"), ("B", "A")
        cover = {a: 3, b: 3, c: 4}
        self.assertEqual(
            scripts.minimum(cover, {a: [], b: [], c: []}), ((a, c), 2, 1, 2)
        )
        self.assertEqual(scripts.minimum({}, {}), ((), 0, 0, 0))
