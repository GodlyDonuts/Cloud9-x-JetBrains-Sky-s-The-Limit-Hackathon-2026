import json
import math
import unittest

from metis.closing_margin import LABELS, _archive, _row, contrast, options, ranked
from metis.closing_trial import DATA
from metis.role_transfer import object_sha256


class ClosingMarginsTest(unittest.TestCase):
    def test_every_historical_row_matches_the_frozen_pool_and_order(self):
        trial = json.loads((DATA / "closing-forecasts.json").read_bytes())
        lcs = json.loads((DATA / "closing-lcs.json").read_bytes())
        records = {
            **{f"t{i}": r for i, r in enumerate(trial["rows"])},
            **{f"c{r['id']}": r["forecast"]["row"] for r in lcs["rows"]},
        }
        self.assertEqual(len(records), 498)
        self.assertEqual(set(_archive()[1]), set(records))
        for key, frozen in records.items():
            with self.subTest(key=key):
                names = options(key)
                rows = _row(key)
                self.assertEqual(len(names), frozen["candidates"])
                self.assertEqual(len(set(names)), len(names))
                self.assertEqual(object_sha256(names), frozen["pool"])
                self.assertEqual(ranked(key)[:2], frozen["tips"]["model"])
                self.assertEqual(rows, tuple(sorted(rows, key=lambda row: (-row[1], row[0]))))
                for _, score, parts in rows:
                    if not math.isclose(math.fsum(parts), score, rel_tol=0, abs_tol=1e-12):
                        self.fail(f"The grouped score does not sum to the model score for {key}.")

    def test_actual_contrasts_show_counterevidence(self):
        result = contrast("c152", "Rumble", "Ornn")
        self.assertEqual((result["rankA"], result["rankB"]), (1, 2))
        self.assertAlmostEqual(result["gap"], 0.344, places=3)
        self.assertEqual(result["factors"][0]["label"], "Open role")
        self.assertLess(result["factors"][0]["value"], 0)
        self.assert_almost_reversible("c152", "Rumble", "Ornn")

        result = contrast("c153", "Ambessa", "Shen")
        self.assertEqual((result["rankA"], result["rankB"]), (2, 3))
        self.assertAlmostEqual(result["gap"], 0.023, places=3)
        self.assertEqual(result["factors"][0]["label"], "Open role")
        self.assertLess(result["factors"][0]["value"], 0)
        self.assert_almost_reversible("c153", "Ambessa", "Shen")

    def assert_almost_reversible(self, key, a, b):
        forward = contrast(key, a, b)
        reverse = contrast(key, b, a)
        self.assertEqual(forward["gap"], -reverse["gap"])
        values = {f["label"]: f["value"] for f in forward["factors"]}
        self.assertEqual(set(values), set(LABELS))
        self.assertEqual(values, {f["label"]: -f["value"] for f in reverse["factors"]})
        self.assertAlmostEqual(math.fsum(values.values()), forward["gap"], places=12)
        self.assertEqual(list(values.values()), sorted(values.values(), key=lambda v: -abs(v)))

    def test_rejects_unknown_replay_and_out_of_pool_name(self):
        with self.assertRaisesRegex(ValueError, "available replay"):
            ranked("x152")
        with self.assertRaisesRegex(ValueError, "candidate pool"):
            contrast("c152", "Rumble", "None")


if __name__ == "__main__":
    unittest.main()
