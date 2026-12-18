import random
import unittest

from metis.challenge_stats import report


def fixture(ref, league, pair_hits, draft_hits, *, cutoff="2026-02-01T12:00:00Z"):
    teams = (league + "-A", league + "-B")
    return {
        "ref": ref,
        "league": league,
        "cutoff": cutoff,
        "pairs": [dict(team=team, hits=hits) for team, hits in zip(teams, pair_hits)],
        "drafts": [
            dict(number=i + 1, team=teams[i % 2], redFirst=i % 2 == 0, hits=hits)
            for i, hits in enumerate(draft_hits)
        ],
    }


class ChallengeStatsTests(unittest.TestCase):
    def test_controls_and_team_omission_keep_other_rows_in_same_series(self):
        fixtures = [
            fixture("C1", "LCKC", [["model"], ["club", "model"]], [["model"], []]),
            fixture("C2", "LCKC", [["model"], ["club"]], [["model"], ["model"]]),
            fixture("N1", "NACL", [["model"], []], [["model"], ["model"], ["role"]]),
        ]
        result = report(fixtures, draws=160)
        pairs = result["pairs"]
        self.assertEqual(
            pairs["pooled"],
            {
                "n": 6,
                "hits": {
                    "model": 4,
                    "club": 2,
                    "local": 0,
                    "foreign": 0,
                    "combined": 0,
                },
            },
        )
        self.assertEqual(pairs["leagues"]["NACL"]["n"], 2)
        club = pairs["comparisons"]["club"]
        self.assertEqual(club["extra"], 2)
        self.assertEqual(club["improvingTeams"], 2)
        self.assertEqual(club["excluded"], "LCKC-A")
        self.assertEqual(club["worstLeaveOut"], 0)
        self.assertEqual(club["leaveOneTeamOut"]["LCKC-B"], 3 / 4)
        drafts = result["drafts"]
        self.assertEqual(drafts["later"]["n"], 4)
        self.assertEqual(drafts["firstSelection"]["red"]["n"], 4)
        self.assertEqual(drafts["firstSelection"]["blue"]["hits"]["model"], 2)
        self.assertEqual(
            drafts["comparisons"]["role"]["leaveOneTeamOut"]["NACL-A"], 4 / 5
        )
        self.assertTrue(pairs["passes"])
        self.assertTrue(drafts["passes"])

    def test_direction_checks_are_independent_of_pooled_gain_and_bounds(self):
        fixtures = [
            fixture("C", "LCKC", [["model"], ["model"]], [["model"], ["role"]]),
            fixture("N", "NACL", [["club"], []], [["model"], []]),
        ]
        result = report(fixtures, draws=2)
        self.assertEqual(
            result["pairs"]["comparisons"]["club"]["checks"],
            {
                "minimum": True,
                "direction": False,
                "interval": True,
            },
        )
        self.assertEqual(
            result["drafts"]["comparisons"]["role"]["checks"],
            {
                "minimum": True,
                "direction": False,
                "interval": True,
            },
        )
        self.assertFalse(result["pairs"]["passes"])
        self.assertFalse(result["drafts"]["passes"])

    def test_empty_groups_and_undefined_draws(self):
        fixtures = [
            fixture("missing", "LCKC", [[], []], []),
            fixture("short", "LCKC", [["model"], []], [["model"]]),
        ]
        result = report(fixtures, draws=32)
        self.assertEqual(result["drafts"]["pooled"]["n"], 1)
        self.assertIsNone(result["drafts"]["comparisons"]["field"]["lower"])
        self.assertIsNone(result["drafts"]["comparisons"]["field"]["worstLeaveOut"])
        self.assertFalse(result["pairs"]["comparisons"]["club"]["checks"]["direction"])
        self.assertIsNone(report([], draws=1)["pairs"]["comparisons"]["club"]["gain"])
        with self.assertRaises(ValueError):
            report(fixtures, draws=0)

    def test_exact_pooled_threshold_can_still_fail_the_bound(self):
        fixtures = [
            fixture(
                f"{league}-{i}",
                league,
                [["model"] if i == 0 else [], []],
                [[], ["model"] if i == 0 else []] if i < 10 else [],
            )
            for league in ("LCKC", "NACL")
            for i in range(25)
        ]
        result = report(fixtures, draws=640)
        for key, control, threshold in (
            ("pairs", "club", 0.02),
            ("drafts", "field", 0.05),
        ):
            comparison = result[key]["comparisons"][control]
            self.assertEqual(comparison["gain"], threshold)
            self.assertEqual(comparison["lower"], 0)
            self.assertEqual(
                comparison["checks"],
                {"minimum": True, "direction": True, "interval": False},
            )
            self.assertFalse(result[key]["passes"])

    def test_paired_series_bootstrap_matches_direct_reference(self):
        rng = random.Random(79)
        controls = {
            "pairs": ("club", "local", "foreign", "combined"),
            "drafts": ("field", "team", "role", "comfort"),
        }

        def random_hits(methods, rows):
            return [
                [method for method in ("model", *methods) if rng.randrange(3)]
                for _ in range(rows)
            ]

        fixtures = [
            fixture(
                f"{league}-{i}",
                league,
                random_hits(controls["pairs"], 2),
                random_hits(controls["drafts"], i % 4 + 1),
                cutoff=f"2026-05-{i // 2 + 1:02d}T12:00:00Z",
            )
            for league, count in (("NACL", 7), ("LCKC", 10))
            for i in range(count)
        ]
        rng.shuffle(fixtures)
        draws = 640
        actual = report(fixtures, draws=draws)
        self.assertEqual(actual, report(fixtures[::-1], draws=draws))
        strata = [
            sorted(
                (f for f in fixtures if f["league"] == league),
                key=lambda f: (f["cutoff"], f["ref"]),
            )
            for league in ("LCKC", "NACL")
        ]
        rng = random.Random(172023)
        samples = {
            (key, control): []
            for key, methods in controls.items()
            for control in methods
        }
        for _ in range(draws):
            selected = [
                group[rng.randrange(len(group))] for group in strata for _ in group
            ]
            for (key, control), values in samples.items():
                rows = [r["hits"] for series in selected for r in series[key]]
                net = sum(("model" in hits) - (control in hits) for hits in rows)
                values.append(net / len(rows))
        for (key, control), values in samples.items():
            with self.subTest(section=key, control=control):
                self.assertEqual(
                    actual[key]["comparisons"][control]["lower"], sorted(values)[3]
                )


if __name__ == "__main__":
    unittest.main()
