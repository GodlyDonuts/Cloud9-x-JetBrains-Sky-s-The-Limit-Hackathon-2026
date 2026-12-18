import csv
from dataclasses import replace
from datetime import timedelta
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from metis import transfer


def game(match_id, start, first="red", *, number=1, series=None):
    return transfer.Game(match_id, series or match_id, number, "LCS/2026_Season/Summer_Season", "LCS", start,
                         "26.14", 2614, "Harbor", "Summit", first)


def rows(game, champion_ids=None):
    ids = champion_ids or tuple(range(1, 21))
    first_actor = 0 if game.first_side == "blue" else 1
    result = []
    for index, (action, seat) in enumerate(transfer.ORDER):
        actor = first_actor if seat == "first" else 1 - first_actor
        champion = ids[index]
        result.append({
            "match_id:token": game.match_id, "series_id:token": game.series_id,
            "game_number:float": str(game.number), "timestamp:float": str(float(index)), "patch:float": "2614",
            "tournament:token": game.tournament, "draft_format:token": "td20_10.1",
            "user_id:token": f"{game.match_id}_{actor}", "item_id:token": str(champion),
            "action_type:token": action, "label:float": str(float(action == "pick")),
            "hero_action:token": f"champion_{champion}_{action}", "first_team:float": str(int(seat == "first")),
        })
    return result


def csv_row(game):
    return {
        "match_id": game.match_id, "series_id": game.series_id, "game_number": game.number, "tournament": game.tournament,
        "start_time_utc": transfer._utc(game.started_at), "patch_label": game.patch, "patch": game.patch_number,
        "blue_team": game.blue, "red_team": game.red, "first_side": game.first_side, "tier": "primary",
    }


def write_csv(path, records, delimiter=","):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(records[0]), delimiter=delimiter)
        writer.writeheader()
        writer.writerows(records)


def read_headlines(report):
    baseline = report["baselines"]["regional_transfer"]
    return baseline["tp"], baseline["fp"], baseline["tn"], baseline["fn"], baseline["unresolved"]


class TransferTests(unittest.TestCase):
    def setUp(self):
        self.game = game("synthetic-game", transfer.LOCAL_START + timedelta(days=1))
        self.window = transfer._window([self.game])

    def test_second_seat_may_be_blue_and_pair_order_is_canonical(self):
        actions = rows(self.game)[::-1]
        draft = transfer._draft(self.window, actions)
        self.assertEqual(draft.actor, "Harbor")
        self.assertEqual(draft.selected, (8, 9))
        self.assertEqual(draft.unavailable, frozenset(range(1, 8)))
        self.assertEqual(len(draft.blue_picks), 5)
        self.assertEqual(len(draft.red_picks), 5)
        blue_first = replace(self.game, first_side="blue")
        self.assertEqual(transfer._draft(transfer._window([blue_first]), rows(blue_first)).actor, "Summit")

    def test_passes_are_legal_but_corrupt_and_duplicate_actions_are_excluded(self):
        ids = (0, 0, *range(3, 21))
        draft = transfer._draft(self.window, rows(self.game, ids))
        self.assertEqual(draft.unavailable, frozenset(range(3, 8)))
        with self.assertRaisesRegex(ValueError, "twice"):
            transfer._draft(self.window, rows(self.game, (2, 2, *range(3, 21))))
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            transfer._draft(self.window, rows(self.game)[:-1])
        actions = rows(self.game)
        actions[8]["user_id:token"] = self.game.match_id + "_1"
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            transfer._draft(self.window, actions)

    def test_opportunity_depends_on_public_prefix_and_frozen_pool(self):
        draft = transfer._draft(self.window, rows(self.game))
        opp = transfer.Opportunity(draft, frozenset(range(1, 20)))
        self.assertEqual(transfer._cohort([opp], (7, 8))["opportunities"], 0)
        self.assertEqual(transfer._cohort([opp], (8, 9))["adoptions"], 1)
        no_pool = (8, 20)
        self.assertEqual(transfer._cohort([opp], no_pool)["opportunities"], 0)
        self.assertEqual(transfer._cohort([opp], no_pool, qualified=False)["opportunities"], 1)
        # Champion 13 is banned later. It remains a legal option at the double-pick decision.
        self.assertEqual(transfer._cohort([opp], (8, 13))["opportunities"], 1)
        self.assertEqual(transfer._cohort([opp], (8, 13))["adoptions"], 0)

    def test_pool_cannot_learn_from_a_series_until_after_the_buffer(self):
        initial = transfer._draft(self.window, rows(self.game))
        during = game("during", self.game.started_at + timedelta(hours=2))
        after = game("after", self.game.started_at + timedelta(hours=6))
        drafts = [initial, transfer._draft(transfer._window([during]), rows(during)),
                  transfer._draft(transfer._window([after]), rows(after))]
        opportunities, pools = transfer._collect_pools(drafts)
        history = opportunities["target_history"]
        self.assertEqual(history[0].pool, frozenset())
        self.assertEqual(history[1].pool, frozenset())
        self.assertEqual(history[2].pool, drafts[0].blue_picks)
        self.assertEqual(pools[("LCS", "Harbor")], drafts[2].blue_picks)

    def test_window_rejects_missing_map_mixed_patch_or_out_of_order_times(self):
        second = replace(self.game, number=2, started_at=self.game.started_at + timedelta(hours=1))
        cases = [replace(second, number=3), replace(second, patch="26.15"),
                 replace(second, started_at=self.game.started_at - timedelta(hours=1))]
        for invalid in cases:
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    transfer._window([self.game, invalid])

    def test_whole_series_buffer_and_post_cutoff_draft_leakage(self):
        a = game("a", transfer.CUTOFF - timedelta(days=2))
        b = game("b", transfer.CUTOFF - timedelta(days=1), "blue")
        spanning = game("spanning-1", transfer.CUTOFF - timedelta(hours=8), series="spanning")
        late = game("spanning-2", transfer.CUTOFF - timedelta(hours=5), number=2, series="spanning")
        holdout = game("holdout", transfer.CUTOFF + timedelta(days=1))
        with tempfile.TemporaryDirectory() as temporary:
            meta = Path(temporary) / "games.csv"
            actions = Path(temporary) / "all.inter"
            all_rows = [csv_row(item) for item in [a, b, spanning, late, holdout]]
            write_csv(meta, all_rows)
            history_actions = rows(a) + rows(b)
            write_csv(actions, history_actions + rows(holdout), "\t")
            manifest = transfer.freeze_observed(meta, actions)
            self.assertEqual(manifest["history_exclusions"]["crosses_boundary_or_buffer"], 1)
            self.assertEqual(manifest["history_series_ids"], ["a", "b"])
            self.assertEqual(manifest["champions_in_universe"], 10)
            first = transfer.evaluate_observed(manifest, meta, actions, full=True)
            self.assertEqual(first["exclusions"]["holdout"]["admitted_series"], 1)
            self.assertEqual(first["baselines"]["regional_transfer"]["unresolved"], 45)
            # Alter future picks and even future metadata without changing frozen labels.
            all_rows[-1]["tournament"] = "LCS/2026_Season/Spring_Season"
            write_csv(meta, all_rows)
            write_csv(actions, history_actions, "\t")
            self.assertEqual(transfer.freeze_observed(meta, actions), manifest)
            second = transfer.evaluate_observed(manifest, meta, actions)
            self.assertEqual(second["exclusions"]["holdout"]["invalid_or_missing_game_one_draft"], 1)
            self.assertEqual(first["forecast_sha256"], second["forecast_sha256"])

    def test_committed_aggregate_matches_frozen_protocol_and_exposes_miss(self):
        root = Path(__file__).resolve().parents[1]
        protocol_digest = hashlib.sha256((root / "docs/PROTOCOL.md").read_bytes()).hexdigest()
        report = json.loads((root / "metis/public/transfer.json").read_text(encoding="utf-8"))
        self.assertEqual(report["protocol_sha256"], protocol_digest)
        self.assertEqual(report["evidence_kind"], "observed")
        self.assertEqual(report["forecast_kind"], "model-derived")
        self.assertTrue(report["candidates_are_excerpt"])
        self.assertEqual(report["protocol"]["candidate_count"], 1830)
        self.assertEqual(read_headlines(report), (0, 0, 745, 1, 1084))
        missed = next(candidate for candidate in report["candidates"] if candidate["status"] == "miss")
        self.assertEqual(missed["label"], "Lucian + Milio")
        self.assertEqual(missed["target_holdout"]["adoptions"], 3)
        self.assertEqual(missed["target_holdout"]["opportunities"], 12)
        self.assertNotIn("series_id", json.dumps(report))
