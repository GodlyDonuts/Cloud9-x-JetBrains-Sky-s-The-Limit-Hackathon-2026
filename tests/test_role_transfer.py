from dataclasses import replace
from datetime import datetime, timedelta
import json
from pathlib import Path
import unittest

from metis import role_transfer as study


BASE = datetime(2025, 4, 1, 23)
TEAMS = (("First Club", "first"), ("Second Club", "second"))
PAIR = tuple(name for name, _ in TEAMS)


def fixture(date=BASE, *, number=1, league="LEC", patch="15.07", suffix=""):
    return study.Fixture(
        f"{league}-{date.isoformat()}-{number}-{suffix}",
        league,
        "Spring",
        date,
        patch,
        number,
        PAIR,
        TEAMS,
        True,
    )


def observation(
    draft_fixture, champion="Corki", role="bot", organization="first", bans=()
):
    draft = study.Draft(
        draft_fixture,
        (study.Pick(champion, role, organization),),
        frozenset(bans),
        {organization: ("A", "B", "C", "D", "E")},
    )
    return study.Observation((draft,))


class RoleTransferTests(unittest.TestCase):
    def test_series_crosses_midnight_but_cannot_cross_cutoff(self):
        first = fixture()
        second = fixture(BASE + timedelta(hours=1, minutes=10), number=2)
        orphan = fixture(BASE + timedelta(days=2), number=2)
        valid, rejected = study.group_series([second, orphan, first])
        self.assertEqual([row.games for row in valid], [(first, second)])
        self.assertEqual([row.games for row in rejected], [(orphan,)])
        midnight = datetime(2025, 4, 2)
        self.assertFalse(valid[0].in_window(datetime(2025, 1, 1), midnight))
        self.assertFalse(valid[0].in_window(midnight, datetime(2025, 5, 1)))
        self.assertTrue(valid[0].in_window(datetime(2025, 1, 1), datetime(2025, 5, 1)))

    def test_malformed_second_map_invalidates_whole_group(self):
        first = fixture()
        second = replace(
            fixture(BASE + timedelta(hours=1), number=2),
            valid=False,
            teams=(TEAMS[0],),
        )
        valid, rejected = study.group_series([first, second])
        self.assertEqual(valid, [])
        self.assertEqual([row.games for row in rejected], [(first, second)])

    def test_valid_draft_joins_roles_and_bans_by_side(self):
        teams = []
        players = []
        for side, (name, team_id), (opponent, _) in zip(
            study.SIDES, TEAMS, reversed(TEAMS)
        ):
            context = {
                "date": BASE.isoformat(),
                "patch": "15.07",
                "year": "2025",
                "league": "LEC",
                "split": "Spring",
                "side": side,
                "team_name": name,
                "opponent_team_name": opponent,
            }
            row = {**context, "team_id": team_id}
            for slot, role in enumerate(study.ROLES, 1):
                champion = f"{side} champion {slot}"
                row[f"pick{slot}"] = champion
                row[f"ban{slot}"] = f"{side} ban {slot}" if slot != 5 else ""
                players.append(
                    {
                        **context,
                        "playername": f"{side} player {slot}",
                        "champion": champion,
                        "position": role,
                    }
                )
            teams.append(row)
        draft = study.validate_draft(fixture(), teams, list(reversed(players)))
        self.assertIsNotNone(draft)
        self.assertEqual(len(draft.bans), 8)
        self.assertIn(study.Pick("Red champion 1", "bot", "second"), draft.picks)
        self.assertEqual(draft.lineups["first"][0], "blue player 1")
        teams[0]["ban5"] = "Red champion 1"
        self.assertIsNone(study.validate_draft(fixture(), teams, players))

    def test_later_prior_map_prevents_novelty_but_future_does_not_change_queue(self):
        history = [
            observation(
                fixture(BASE + timedelta(days=index)),
                organization="first" if index % 2 else "second",
            )
            for index in range(6)
        ]
        history[0] = study.Observation(
            (
                history[0].first,
                observation(
                    fixture(BASE + timedelta(hours=1), number=2), role="top"
                ).first,
            )
        )
        history.extend(
            [
                observation(fixture(BASE, league="LCK"), role="mid"),
                observation(
                    fixture(BASE + timedelta(days=1), league="LPL"), role="mid"
                ),
            ]
        )
        cutoff = BASE + timedelta(days=10)
        frozen = study.freeze_block(history, "LEC", cutoff)
        self.assertEqual(frozen["manifest"]["universe"], 3)
        self.assertEqual(
            frozen["manifest"]["queues"]["recent_regional"], [["Corki", "mid"]]
        )
        self.assertNotIn("top", [row.role for row in frozen["candidates"]])

        later = [
            observation(
                fixture(cutoff + timedelta(days=index), patch="15.08"),
                role="mid" if index < 2 else "bot",
            )
            for index in range(6)
        ]
        _, cases = study.evaluate_block(frozen, history, later, "LEC")
        corki_mid = next(row for row in cases if row["role"] == "mid")
        self.assertEqual(corki_mid["status"], "hit")
        self.assertEqual(corki_mid["holdout"]["prior_lineup_picks"], 2)
        self.assertEqual(corki_mid["holdout"]["same_patch_opportunities"], 0)
        _, cases_without_later = study.evaluate_block(frozen, history, [], "LEC")
        self.assertEqual(
            next(row for row in cases_without_later if row["role"] == "mid")["status"],
            "unresolved",
        )
        self.assertEqual(
            frozen["manifest"]["queues"]["recent_regional"], [["Corki", "mid"]]
        )

    def test_rankers_use_distinct_signals_and_keep_one_role_per_champion(self):
        def case(champion, role, recent, season, presence):
            return study.Candidate(
                champion, "bot", role, 5, 2, 6, presence, season, 2, recent, 2, {}, {}
            )

        rows = [
            case("Corki", "mid", 3, 3, 1),
            case("Corki", "top", 2, 2, 1),
            case("Tristana", "mid", 1, 6, 1),
            case("Lucian", "mid", 1, 1, 4),
        ]
        queues = study.nominate(rows)
        self.assertEqual(
            [row.key for row in queues["recent_regional"]], [("Corki", "mid")]
        )
        self.assertEqual(queues["season_regional"][0].champion, "Tristana")
        self.assertEqual(queues["local_priority"][0].champion, "Lucian")
        self.assertEqual(len(queues["season_regional"]), 3)

    def test_full_draft_ban_is_not_a_calendar_opportunity(self):
        row = study.Candidate(
            "Corki", "bot", "mid", 5, 2, 6, 2, 3, 2, 2, 2, {"LCK": 2}, {"15.07": 2}
        )
        draft = observation(
            fixture(), champion="Jax", role="jng", bans=("Corki",)
        ).first
        available = observation(fixture(BASE + timedelta(days=1)), role="mid").first
        result = study.score_case(row, [draft, available], set())
        self.assertEqual(result["opportunities"], 1)
        self.assertEqual(result["picks"], 1)
        self.assertEqual(result["same_patch_picks"], 1)
        self.assertEqual(study.status(True, result), "unresolved")

    def test_published_aggregate_preserves_null_result_and_set_accounting(self):
        path = Path(__file__).resolve().parents[1] / "metis" / "public" / "flex.json"
        self.assertLess(path.stat().st_size, 75 * 1024)
        report = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(
            report["source"]["protocol_sha256"], study.file_sha256(study.PROTOCOL)
        )
        self.assertEqual(
            report["primary"]["hits"],
            dict.fromkeys(study.METHODS, 1) | {"no_checks": 0},
        )
        self.assertFalse(report["primary"]["promotion"])
        for block in report["blocks"]:
            for target in block["targets"]:
                for method in study.METHODS:
                    row = target["methods"][method]
                    self.assertEqual(
                        sum(row[label] for label in study.STATUSES), target["universe"]
                    )
                    self.assertEqual(
                        row["queued"],
                        row["hit"] + row["false_alarm"] + row["queued_unresolved"],
                    )
        examples = {row["status"] for row in report["examples"]}
        self.assertTrue({"hit", "false_alarm", "unresolved"} <= examples)


if __name__ == "__main__":
    unittest.main()
