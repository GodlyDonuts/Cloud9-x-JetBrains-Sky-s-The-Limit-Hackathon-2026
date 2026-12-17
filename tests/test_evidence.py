import csv
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from metis import evidence
from metis.feeds import FeedError, cutoff_at, parse_feed


def fixture(series_id="501", *, date="2026-10-01T19:00:00Z", invalid=False):
    return [
        json.loads(line)
        for line in evidence._synthetic_envelopes(
            series_id, cutoff_at(date), 0, ("meridian", "meridian"), invalid=invalid,
        )
    ]


def pack(envelopes):
    return "\n".join(json.dumps(envelope) for envelope in envelopes) + "\n"


def parse(envelopes, **kwargs):
    return parse_feed(io.StringIO(pack(envelopes)), series_id="501", source="synthetic", **kwargs)


def final_state(envelopes):
    return envelopes[-1]["events"][0]["seriesState"]


class FeedAdmissionTests(unittest.TestCase):
    def test_one_good_session_survives_a_separate_invalid_restart(self):
        valid = fixture()
        invalid = fixture(date="2026-10-03T19:00:00Z", invalid=True)
        result = parse(valid + invalid)
        self.assertEqual([game.number for game in result.series.games], [1, 2])
        self.assertEqual([(issue.reason, issue.session) for issue in result.issues], [("invalid_session", 2)])

    def test_two_complete_valid_sessions_are_ambiguous(self):
        result = parse(fixture() + fixture(date="2026-10-03T19:00:00Z"))
        self.assertIsNone(result.series)
        self.assertEqual(result.issues[-1].reason, "ambiguous_valid_sessions")

    def test_terminal_partial_does_not_replace_last_full_state_but_can_invalidate_it(self):
        envelopes = fixture()
        terminal = envelopes[-1]["events"]
        full = terminal[0]
        full["type"] = "series-completed-result"
        terminal.append({"type": "grid-ended-feed", "seriesState": {"id": "501"}})
        self.assertEqual(len(parse(envelopes).series.games), 2)
        terminal[-1]["seriesState"]["valid"] = False
        rejected = parse(envelopes)
        self.assertIsNone(rejected.series)
        self.assertEqual(rejected.issues[-1].reason, "invalid_session")

    def test_missing_feed_end_and_missing_sequence_are_excluded(self):
        envelopes = fixture()
        self.assertEqual(parse(envelopes[:-1]).issues[0].reason, "missing_feed_end")
        del envelopes[3]
        result = parse(envelopes)
        self.assertIsNone(result.series)
        self.assertEqual(result.issues[0].reason, "sequence_gap_or_duplicate")

    def test_invalid_score_or_missing_game_excludes_entire_series(self):
        envelopes = fixture()
        final_state(envelopes)["teams"][0]["score"] = 1
        self.assertEqual(parse(envelopes).issues[0].reason, "series_score_mismatch")
        final_state(envelopes)["games"].pop(0)
        self.assertEqual(parse(envelopes).issues[0].reason, "missing_or_out_of_order_game_number")

    def test_bad_team_or_duplicate_champion_excludes_entire_series(self):
        envelopes = fixture()
        state = final_state(envelopes)
        game_one_red = state["games"][0]["teams"][1]
        game_one_red["id"] = "unrelated"
        self.assertEqual(parse(envelopes).issues[0].reason, "changed_series_teams")
        game_one_red["players"][0]["character"] = state["games"][0]["teams"][0]["players"][0]["character"]
        self.assertEqual(parse(envelopes).issues[0].reason, "duplicate_game_player_or_champion")

    def test_rolled_back_game_observations_do_not_attach_to_replacement(self):
        envelopes = fixture()
        target_id = final_state(envelopes)["games"][0]["id"]
        rollback = {
            "type": "series-!started-game",
            "target": {"type": "game", "id": target_id},
        }
        envelopes[6]["events"].append(rollback)
        self.assertEqual(parse(envelopes).issues[0].reason, "duplicate_or_rolled_back_final_game")
        # Treat an abandoned attempt as a separate ID. Only the final games can
        # contribute to league observations.
        rollback["target"]["id"] = "abandoned"
        result = parse(envelopes)
        self.assertEqual({game.id for game in result.series.games}, {"501-1", "501-2"})

    def test_undoing_an_objective_disables_game_capture_and_setup_evidence(self):
        envelopes = fixture()
        capture = envelopes[4]["events"][0]
        envelopes[4]["events"].append({**capture, "type": "player-!completed-slayDragon"})
        result = parse(envelopes)
        self.assertFalse(result.series.games[0].objective_coverage)
        report = evidence.build_report([result.series], cutoff="2026-10-03", team_id="meridian")
        self.assertEqual(report["macro"]["dragon_setup"]["observed_series"], 0)
        self.assertEqual(report["macro"]["dragon_setup"]["missing"], {"objective_reversal_or_unknown_game": 1})
        self.assertEqual(report["macro"]["first_dragon"]["games_with_timed_capture"], 1)

    def test_positional_measurement_drops_inconsistent_coordinate_bounds(self):
        envelopes = fixture()
        final_state(envelopes)["games"][0]["map"]["bounds"]["max"]["x"] = 16000
        result = parse(envelopes)
        self.assertFalse(result.series.games[0].trajectories)
        self.assertTrue(result.series.games[1].trajectories)

    def test_missing_first_clock_is_not_filled_by_a_later_capture(self):
        envelopes = fixture()
        update = envelopes[4]["events"][0]
        update["seriesState"]["games"][0].pop("clock")
        later_update = envelopes[5]["events"][0]
        later_update["type"] = "player-completed-slayDragon"
        report = evidence.build_report([parse(envelopes).series], cutoff="2026-10-03", team_id="meridian")
        self.assertEqual(report["macro"]["first_dragon"]["missing"], {"first_dragon_clock_missing": 1})
        self.assertEqual(report["macro"]["dragon_setup"]["observed_series"], 0)

    def test_invalid_draft_disables_replay_without_erasing_roster_observation(self):
        envelopes = fixture()
        final_state(envelopes)["games"][0]["draftActions"].pop()
        result = parse(envelopes)
        self.assertEqual(result.series.games[0].draft, ())
        self.assertEqual(len(result.series.games[0].teams[0].players), 5)
        self.assertEqual(len(result.series.games[1].draft), 20)

    def test_draft_slots_allow_zero_and_resolve_an_explicit_player_drafter(self):
        envelopes = fixture()
        game = final_state(envelopes)["games"][0]
        draft = game["draftActions"]
        for action in draft:
            action["sequenceNumber"] = str(int(action["sequenceNumber"]) - 1)
        player = game["teams"][0]["players"][0]
        pick = next(action for action in draft if action["draftable"]["id"] == player["character"]["id"])
        pick["drafter"] = {"id": player["id"], "type": "player"}
        recorded = parse(envelopes).series.games[0].draft
        self.assertEqual([action.order for action in recorded], list(range(20)))
        self.assertEqual(recorded[int(pick["sequenceNumber"])].team_id, game["teams"][0]["id"])

    def test_documented_pick_and_ban_events_can_recover_a_missing_snapshot_draft(self):
        envelopes = fixture()
        game = final_state(envelopes)["games"][0]
        actions = game.pop("draftActions")
        draft_events = []
        for action in actions:
            kind = "picked" if action["type"] == "pick" else "banned"
            draft_events.append({
                "type": f"team-{kind}-character",
                "actor": {**action["drafter"], "type": "team"},
                "target": {**action["draftable"], "type": "character"},
                "seriesState": {"games": [{"id": game["id"]}]},
            })
        envelopes[0]["events"].extend(draft_events)
        recorded = parse(envelopes).series.games[0].draft
        self.assertEqual([action.champion_id for action in recorded], [action["draftable"]["id"] for action in actions])
        reversal = {**draft_events[-1], "type": "team-!picked-character"}
        envelopes[0]["events"].append(reversal)
        self.assertEqual(parse(envelopes).series.games[0].draft, ())

    def test_coordinates_require_an_explicit_movement_or_position_delta(self):
        envelopes = fixture()
        update = envelopes[3]["events"][0]
        del update["seriesStateDelta"]
        report = evidence.build_report([parse(envelopes).series], cutoff="2026-10-03", team_id="meridian")
        self.assertEqual(report["macro"]["dragon_setup"]["missing"], {"incomplete_fresh_positions": 1})
        update["seriesStateDelta"] = {"games": update["seriesState"]["games"]}
        update["seriesState"]["games"] = [*update["seriesState"]["games"], {"id": "unrelated"}]
        report = evidence.build_report([parse(envelopes).series], cutoff="2026-10-03", team_id="meridian")
        self.assertEqual(report["macro"]["dragon_setup"]["observed_series"], 1)

    def test_integer_game_clock_seconds_are_distinct_from_wall_clock_milliseconds(self):
        self.assertEqual(cutoff_at("2026-10-02T14:32:03.456-04:00").isoformat(), "2026-10-02T18:32:03.456000+00:00")
        envelopes = fixture()
        clock = envelopes[4]["events"][0]["seriesState"]["games"][0]["clock"]
        for invalid_seconds in (390_000, "390", 390.0):
            with self.subTest(value=invalid_seconds):
                clock["currentSeconds"] = invalid_seconds
                self.assertIsNone(parse(envelopes).series.games[0].objectives[0].second)
        clock["currentSeconds"] = 390
        self.assertEqual(parse(envelopes).series.games[0].objectives[0].second, 390)

    def test_explicit_inactive_players_and_conflicting_roles(self):
        envelopes = fixture()
        players = final_state(envelopes)["games"][0]["teams"][0]["players"]
        players[0]["roles"] = [{"name": "TOP"}, {"name": "Mid"}]
        players.append({
            "id": "inactive-reserve", "participationStatus": "inactive",
            "character": {"id": "unused-champion", "name": "Unused"},
        })
        result = parse(envelopes)
        roster = next(team.players for team in result.series.games[0].teams if team.id == "meridian")
        self.assertEqual(len(roster), 5)
        self.assertIsNone(next(player.role for player in roster if player.id == "aster"))

    def test_index_agreement_and_patch_fallback(self):
        result = parse(fixture(), indexed_sessions={1: {"501-1": "archived", "501-2": None}})
        self.assertEqual([game.patch for game in result.series.games], ["archived", "26.20"])
        result = parse(fixture(), indexed_sessions={1: {"501-1": "archived"}})
        self.assertEqual(result.issues[-1].reason, "game_index_mismatch")

    def test_model_version_is_not_a_patch(self):
        envelopes = fixture()
        game = final_state(envelopes)["games"][0]
        self.assertEqual(parse(envelopes).series.games[0].patch, "26.20")
        del game["titleVersion"]
        game["version"] = "3.50"
        self.assertIsNone(parse(envelopes).series.games[0].patch)

    def test_malformed_envelope_cannot_leave_a_partial_result(self):
        result = parse_feed(io.StringIO(pack(fixture()) + "{bad}\n"), series_id="501")
        self.assertIsNone(result.series)
        self.assertEqual(result.issues[0].reason, "malformed_envelope")


class EvidenceTests(unittest.TestCase):
    def test_synthetic_report_is_reproducible_and_shows_failures(self):
        report = evidence.synthetic_report()
        self.assertEqual(report, evidence.synthetic_report())
        self.assertEqual(report["source"], "synthetic")
        self.assertEqual(report["quality"]["eligible_games"], 9)
        self.assertEqual(report["quality"]["eligible_series"], 6)
        setup = report["macro"]["dragon_setup"]
        self.assertEqual(setup["observed_series"], 5)
        self.assertEqual(setup["supports"], 2)
        self.assertEqual(len(setup["counterexamples"]), 3)
        self.assertEqual(setup["missing"]["incomplete_fresh_positions"], 1)
        self.assertGreater(setup["interval_95"][1] - setup["interval_95"][0], 0.6)
        for case in setup["examples"] + setup["counterexamples"]:
            self.assertEqual(len(case["positions"]), 5)
            for position in case["positions"]:
                self.assertLessEqual(position["before"]["second"], case["capture_second"] - 30)
                self.assertLessEqual(position["after"]["second"], case["capture_second"] - 10)

    def test_exact_roster_patch_and_pool_denominators(self):
        report = evidence.synthetic_report(patch="26.20", roster={"aster", "bramble", "comet", "dune", "echo"})
        self.assertEqual(report["quality"]["eligible_games"], 7)
        for player in report["pools"]:
            self.assertEqual(player["eligible_games"], 7)
            self.assertEqual(sum(pick["observed_games"] for pick in player["picks"]), player["eligible_games"])
            self.assertTrue(all(pick["patches"] == ["26.20"] for pick in player["picks"]))
        report = evidence.synthetic_report(roster={"replacement", "bramble", "comet", "dune", "echo"})
        self.assertEqual(report["quality"]["eligible_games"], 0)
        self.assertEqual(report["pools"], [])
        self.assertIsNone(report["macro"]["dragon_setup"]["interval_95"])

    def test_whole_series_exclusive_cutoff_and_optional_reveal(self):
        parsed = parse(fixture()).series
        report = evidence.build_report([parsed], cutoff=parsed.ended_at.isoformat(), team_id="meridian")
        self.assertEqual(report["quality"]["eligible_games"], 0)
        base = evidence.synthetic_report()
        self.assertNotIn("reveal", base)
        revealed = evidence.synthetic_report(reveal_through="2026-11-04")
        self.assertEqual(revealed.pop("reveal")["crossing_cutoff_series"], 1)
        self.assertEqual(base, revealed)
        reveal = evidence.synthetic_report(reveal_through="2026-11-04")["reveal"]
        self.assertEqual(reveal["eligible_series"], 1)
        self.assertEqual({game["series_id"] for game in reveal["games"]}, {"synthetic-8"})

    def test_reveal_contains_known_prior_game_picks_and_actions(self):
        report = evidence.synthetic_report("2026-10-05", reveal_through="2026-10-06")
        first, second = report["reveal"]["games"]
        self.assertEqual(first["prior_game_picks"], [])
        self.assertEqual(len(second["prior_game_picks"]), 10)
        self.assertEqual(len(second["draft"]), 20)
        self.assertEqual(sum(action["kind"] == "ban" for action in second["draft"]), 10)

    def test_rejects_incompatible_dates_and_provenance(self):
        parsed = parse(fixture()).series
        with self.assertRaisesRegex(ValueError, "explicit timezone"):
            evidence.synthetic_report("2026-11-01T00:00:00")
        with self.assertRaisesRegex(ValueError, "after cutoff"):
            evidence.synthetic_report(reveal_through="2026-10-31")
        with self.assertRaisesRegex(ValueError, "single source"):
            evidence.build_report([parsed], source="observed", cutoff="2026-11-01", team_id="meridian")

    def test_local_paths_cannot_read_or_write_observed_data_into_project(self):
        with self.assertRaisesRegex(FeedError, "outside this repository"):
            evidence.local_report(evidence.ROOT, team_id="meridian", cutoff="2026-11-01")
        with self.assertRaisesRegex(FeedError, "outside this repository"):
            evidence._write_report({"source": "observed"}, evidence.ROOT / "should-not-create.json")


@unittest.skipUnless(shutil.which("zstd"), "zstd command needed to create the compressed synthetic fixture")
class CompressedEvidenceTests(unittest.TestCase):
    def test_local_cli_reads_index_and_gives_an_audited_report(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "lol").mkdir()
            (root / "meta").mkdir()
            (root / "lol" / "series.csv").write_text(
                "series_id,event,file\n501,Fictional evaluation,lol/events_501_grid.jsonl.zst\n",
                encoding="utf-8",
            )
            with (root / "meta" / "games.csv").open("w", encoding="utf-8", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow((
                    "title", "series_id", "game_id", "team1_id", "team2_id", "session", "session_valid",
                    "patch", "game_number",
                ))
                writer.writerow(("lol", "501", "501-1", "meridian", "halcyon", "1", "True", "26.20", "1"))
                writer.writerow(("lol", "501", "501-2", "meridian", "halcyon", "1", "True", "26.20", "2"))
                writer.writerow(("val", "501", "501-1", "meridian", "halcyon", "1", "True", "wrong-title", "5"))
                writer.writerow(("lol", "100", "100-1", "other", "unrelated", "1", "True", "26.20", "1"))
                writer.writerow(("lol", "100", "100-1", "other", "unrelated", "1", "True", "26.20", "1"))
            envelopes = fixture()
            for game in final_state(envelopes)["games"]:
                game["sequenceNumber"] += 50
            compressed = subprocess.run(
                ["zstd", "-q", "-c"], input=pack(envelopes).encode(), capture_output=True, check=True,
            ).stdout
            feed_path = root / "lol" / "events_501_grid.jsonl.zst"
            feed_path.write_bytes(compressed)
            destination = root / "report.json"
            args = [
                sys.executable, "-m", "metis.evidence", "--grid-root", folder,
                "--team", "meridian", "--cutoff", "2026-10-03", "--output", str(destination),
            ]
            subprocess.run(args, cwd=evidence.ROOT, check=True, capture_output=True)
            report = json.loads(destination.read_text(encoding="utf-8"))
            self.assertEqual(report["source"], "observed")  # Adapter mode exercised using invented records.
            self.assertEqual(report["audit"]["files_admitted"], 1)
            self.assertEqual(report["quality"]["eligible_games"], 2)
            self.assertEqual(report["pools"][0]["picks"][0]["observed_games"], 1)
            self.assertEqual(report["macro"]["dragon_setup"]["supports"], 1)
            feed_path.write_bytes(compressed[:-3])
            subprocess.run(args, cwd=evidence.ROOT, check=True, capture_output=True)
            report = json.loads(destination.read_text(encoding="utf-8"))
            self.assertEqual(report["audit"]["files_rejected"], 1)
            self.assertEqual(report["pools"], [])
