import copy
import unittest

from metis.foresight import _binomial_upper, _holm, demo_inputs, demo_report, evaluate, freeze


class ForesightTests(unittest.TestCase):
    def setUp(self):
        self.protocol, self.history, self.holdout = demo_inputs()

    def test_synthetic_demo_preserves_hits_misses_and_inconclusive_alerts(self):
        report = demo_report()
        self.assertEqual(report["evidence_kind"], "synthetic")
        self.assertEqual(report["forecast_kind"], "model-derived")
        cases = {row["id"]: row for row in report["candidates"]}
        self.assertEqual(cases["tide-relay"]["status"], "hit")
        self.assertEqual(cases["anchor-crash"]["status"], "false_alarm")
        self.assertEqual(cases["line-switch"]["status"], "miss")
        self.assertEqual(cases["pocket-staging"]["status"], "correct_rejection")
        self.assertIsNone(cases["tower-wedge"]["outcome"])
        self.assertTrue(cases["tower-wedge"]["predicted"])
        counts = report["baselines"]["regional_transfer"]
        self.assertEqual((counts["tp"], counts["fp"], counts["fn"], counts["unresolved_alerts"]), (1, 1, 2, 1))
        self.assertEqual(report["low_local_uptake_baselines"]["regional_transfer"]["fn"], 1)

    def test_input_record_order_does_not_change_the_locked_forecast(self):
        manifest = freeze(self.protocol, self.history)
        self.assertEqual(manifest, freeze(self.protocol, self.history[::-1]))
        self.assertEqual(evaluate(manifest, self.holdout), evaluate(manifest, self.holdout[::-1]))

    def test_holdout_cannot_change_the_frozen_predictions(self):
        manifest = freeze(self.protocol, self.history)
        original = evaluate(manifest, self.holdout)
        for row in self.holdout:
            if "tide-relay" in row["opportunities"]:
                row["opportunities"]["tide-relay"]["adopted"] = False
        changed = evaluate(manifest, self.holdout)
        self.assertEqual(original["forecast_sha256"], changed["forecast_sha256"])
        self.assertTrue(changed["candidates"][0]["predicted"])
        self.assertEqual(changed["candidates"][0]["status"], "false_alarm")

    def test_mutating_protocol_or_manifest_cannot_silently_change_score(self):
        manifest = freeze(self.protocol, self.history)
        self.protocol["thresholds"]["adoption_min_rate"] = 0.9
        self.assertEqual(evaluate(manifest, self.holdout)["protocol"]["thresholds"]["adoption_min_rate"], 0.35)
        manifest["forecasts"][0]["predicted"] = False
        with self.assertRaisesRegex(ValueError, "checksum"):
            evaluate(manifest, self.holdout)

    def test_complete_series_chronology_and_snapshot_visibility(self):
        spanning = {**self.history[0], "id": "crossing", "started_at": "2026-07-31T18:00:00Z",
                    "ended_at": "2026-08-01T02:00:00Z", "available_at": "2026-08-01T05:00:00Z"}
        late = {**self.history[1], "id": "late", "available_at": "2026-08-01T05:00:00Z"}
        unavailable = {**self.holdout[0], "id": "unavailable", "available_at": "2026-09-04T00:00:00Z"}
        manifest = freeze(self.protocol, self.history + [spanning, late])
        self.assertEqual(manifest["history_exclusions"]["crosses_boundary"], 1)
        self.assertEqual(manifest["history_exclusions"]["unavailable_at_snapshot"], 1)
        self.assertEqual(manifest["forecasts"][0]["source"]["opportunities"], 12)
        report = evaluate(manifest, self.holdout + [unavailable])
        self.assertEqual(report["exclusions"]["holdout"]["unavailable_at_snapshot"], 1)
        with self.assertRaisesRegex(ValueError, "at or after cutoff"):
            freeze(self.protocol, self.history + [self.holdout[0]])
        with self.assertRaisesRegex(ValueError, "overlap"):
            evaluate(manifest, [spanning])

    def test_invalid_feed_and_mismatched_roster_are_excluded(self):
        report = demo_report()
        self.assertEqual(report["exclusions"]["holdout"]["invalid_feed"], 1)
        row = report["candidates"][0]["target_holdout"]
        self.assertEqual(row["roster_mismatch"], 1)
        self.assertEqual((row["adoptions"], row["opportunities"]), (7, 12))

    def test_missing_annotations_and_playable_without_outcome_are_unknown(self):
        del self.holdout[0]["opportunities"]["tide-relay"]
        self.holdout[1]["opportunities"]["tide-relay"]["adopted"] = None
        self.holdout[2]["opportunities"]["tide-relay"]["state"] = "unknown"
        self.holdout[2]["opportunities"]["tide-relay"]["adopted"] = None
        report = evaluate(freeze(self.protocol, self.history), self.holdout)
        case = report["candidates"][0]
        summary = case["target_holdout"]
        self.assertEqual((summary["missing_annotation"], summary["missing_outcome"], summary["unknown_playability"]), (1, 1, 1))
        self.assertEqual((summary["opportunities"], summary["unknown"], summary["blocked"]), (9, 3, 0))
        self.assertIsNone(case["outcome"])

    def test_bad_input_cannot_silently_extend_candidate_universe_or_mix_provenance(self):
        holdout = copy.deepcopy(self.holdout)
        holdout[0]["opportunities"]["extra"] = holdout[0]["opportunities"]["tide-relay"]
        manifest = freeze(self.protocol, self.history)
        with self.assertRaisesRegex(ValueError, "unregistered"):
            evaluate(manifest, holdout)
        with self.assertRaisesRegex(ValueError, "Duplicate series id"):
            evaluate(manifest, self.holdout + [self.holdout[0]])
        self.holdout[0]["evidence_kind"] = "observed"
        with self.assertRaisesRegex(ValueError, "evidence_kind"):
            evaluate(manifest, self.holdout)

    def test_rate_tests_cover_full_family(self):
        report = demo_report()
        self.assertEqual(report["families"]["holdout_rate"]["family_size"], len(report["candidates"]))
        self.assertAlmostEqual(_binomial_upper(2, 3, 0.5), 0.5)
        adjusted = _holm({"a": 0.01, "b": 0.03, "c": 0.04, "unresolved": 1.0})
        self.assertEqual(adjusted, {"a": 0.04, "b": 0.09, "c": 0.09, "unresolved": 1.0})
