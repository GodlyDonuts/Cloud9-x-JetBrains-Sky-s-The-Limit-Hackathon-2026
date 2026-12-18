"""Historical window integrity and the independently replayed June experiment."""

from collections import Counter
from unittest import TestCase
from unittest.mock import patch

from metis import wave
from metis.catalog import ROLES
from metis.draft import REPLAYS, history, validate
from metis.lab import DEFAULT
from metis.server import api as server_api
from tools.verify_wave import turn_matrix

BANS = ("Annie", "Gragas")
FOURTH = "Wukong"


class WaveStudyTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.models = {k: wave.Study(key=k) for k in wave.VARIANTS}

    def test_independent_bitset_reference_all_legal_bans(self):
        totals = []
        for name, model in self.models.items():
            with self.subTest(name):
                reference = turn_matrix(name)
                self.assertEqual(reference, model.matrix)
                totals.append(sum(map(len, reference.values())))
        self.assertEqual(sum(totals[:10]), 7126)
        self.assertEqual(sum(totals), 9397)

    def test_future_draft_actions_are_irrelevant(self):
        original = self.models["default"]
        self.assertEqual(original.prefix, REPLAYS[DEFAULT]["actions"][:14])
        # Spoil all six later actions, including both final bans.
        with patch.dict(REPLAYS[DEFAULT], actions=original.prefix + ["invalid"] * 6):
            check = wave.Study()
            self.assertEqual(original.matrix, check.matrix)
            self.assertEqual(original.explain(*BANS, FOURTH), check.explain(*BANS, FOURTH))
        self.assertEqual(
            server_api("/api/wave-record", {"id": DEFAULT})["actions"],
            ["Jayce", "Jax", "Naafiri", "Sejuani", "Ambessa", "Shen"],
        )
        self.assertEqual(original.s["before"], "2026-06-13")
        self.assertEqual(len(original.s["locked"]), 20)
        self.assertTrue(
            all(
                g["at"][:10] < original.s["before"]
                for t in original.s["scouts"].values()
                for g in t["games"]
            )
        )

    def test_early_jobs_and_the_ban_counterexample(self):
        x = self.models["default"]
        self.assertEqual((len(x.us), len(x.them)), (77, 90))
        self.assertEqual(Counter(p.mode for p in x.menu), {"side": 3, "river": 6})
        self.assertEqual(x.breaks, ["Annie"])
        self.assertEqual(x.safe["Wukong"], ["Xin Zhao"])
        annie = x.matrix["Annie"]
        self.assertEqual(len(annie), 27)
        for ban, blocked in annie.items():
            if ban == "Wukong":
                self.assertIn("Gragas", blocked)
            else:
                self.assertEqual(blocked, {"Wukong"})
        line = x.explain(*BANS, FOURTH)
        self.assertEqual(Counter(r["by"] for r in line["denied"]), {"Annie": 4, "Wukong": 2})
        self.assertEqual(len(line["answers"]), 3)
        for a in line["answers"]:
            self.assertFalse(a["works"])
            self.assertEqual(a["tools"]["reset"], ("Lulu",))
            for jobs in a["assignments"]:
                self.assertEqual((jobs["holder"], jobs["mover"]), ("Twisted Fate", "Pantheon"))
            for trial in a["trials"]:
                self.assertTrue({"Neeko", "Wukong"}.issubset(trial["tools"]["start"]))
                self.assertIn("exit", trial["reasons"])
        wide = self.models["lower_team_gate"]
        self.assertEqual(len(wide.us), 151)
        self.assertEqual(wide.breaks, ["Annie"])

    def test_timing_comparison_has_identical_role_evidence(self):
        one = self.models["sequential"]
        two = self.models["yunara_clear"]
        self.assertEqual(one.us, two.us)
        self.assertEqual(one.them, two.them)
        self.assertEqual(one.matrix, two.matrix)
        for model, clear in ((one, "Twisted Fate"), (two, "Yunara")):
            self.assertFalse(model.breaks)
            self.assertEqual(model.safe["Annie"], ["Gragas"])
            replies = model.response(*BANS)
            self.assertEqual(len(replies), 18)
            self.assertEqual([r["name"] for r in replies if r["answers"] <= 3], ["Wukong"])
            line = model.explain(*BANS, FOURTH)
            passing = [r for r in line["answers"] if r["works"]]
            counts = {"K'Sante": (7, 7), "Ambessa": (1, 7), "Gwen": (2, 8)}
            self.assertEqual({r["pair"] for r in passing}, {(c, "Xin Zhao") for c in counts})
            for r in passing:
                self.assertFalse(r["past"])
                self.assertEqual(r["starts"]["Jungle"], 4)
                self.assertEqual((r["starts"]["Top"], len(r["trials"])), counts[r["pair"][0]])
                self.assertEqual(set(r["tools"]["reset"]), {"Lulu", "Xin Zhao"})
                jobs = r["assignments"][0]
                self.assertEqual((jobs["holder"], jobs["mover"]), (clear, "Twisted Fate"))
                self.assertEqual(jobs["mapping"]["Mid"], "Twisted Fate")
                self.assertEqual(jobs["mapping"]["Bot"], "Yunara")
                self.assertEqual(jobs["mapping"]["Top"], jobs["solo"])
        self.assertEqual(wave.roles(one.s, "S", "Gragas")[0]["starts"], 2)
        self.assertEqual(wave.roles(one.s, "S", "Wukong")[0]["starts"], 3)

    def test_distinct_neutral_bans_and_invalid_choices(self):
        x = self.models["sequential"]
        legal = {c for g in history(x.s["before"], x.s["patch"]) for c in g["actions"]}
        neutral = x.explain("Other", "Other", FOURTH)["concrete"]
        self.assertEqual(len(set(neutral)), 2)
        self.assertTrue(set(neutral).issubset(legal - set(x.names) - x.locked))
        for body in [
            {"variant": "unknown"},
            {"id": True},
            {"id": -1},
            {"first": "Gnar"},
            {"first": []},
            {"first": "Annie", "second": "Annie"},
            {"second": "Gragas"},
            {"fourth": "Wukong"},
            {"first": "Annie", "second": "Gragas", "fourth": "Gragas"},
            {"first": "Other", "second": "Other", "fourth": "Ezreal"},
        ]:
            with self.subTest(body), self.assertRaises(ValueError):
                wave.api(body)

    def test_every_fourth_pick_can_be_replayed_without_a_last_pick_oracle(self):
        # Check the full tree after the nominated ban for both timings, not
        # just the displayed Wukong line. Recreate actual 20-action drafts.
        for k in wave.BASE:
            x = self.models[k]
            for reply in x.response(*BANS):
                fourth = reply["name"]
                line = x.explain(*BANS, fourth)
                expected = set()
                self.assertEqual(len(line["denied"]) + len(line["answers"]), len(x.menu))
                for answer in line["answers"]:
                    legal = {
                        c
                        for a, c in x.enemy
                        if a == fourth and c not in BANS and c not in answer["pair"]
                    }
                    self.assertTrue(legal)
                    self.assertEqual({z["last"] for z in answer["trials"]}, legal)
                    self.assertEqual(answer["works"], all(not z["reasons"] for z in answer["trials"]))
                    if answer["works"]:
                        expected.add((answer["mode"], answer["pair"]))
                    for job in answer["assignments"]:
                        self.check_roles(x, "F", job["mapping"], x.own + list(answer["pair"]))
                        if job["mode"] == "side":
                            self.assertNotIn(job["solo"], {job["holder"], job["mover"]})
                            self.assertNotIn(job["solo"], answer["tools"]["reset"])
                            if k != "sequential":
                                self.assertNotEqual(job["holder"], job["mover"])
                    for trial in answer["trials"]:
                        self.check_roles(x, "S", trial["enemy"], x.opponent + [fourth, trial["last"]])
                        path = x.prefix + [*BANS, fourth, *answer["pair"], trial["last"]]
                        validate(x.s["games"][:-1] + [path])
                self.assertEqual(reply["answers"], len(expected))
                self.assertEqual(not expected, fourth in x.matrix["Annie"]["Gragas"])

    def check_roles(self, x, seat, mapping, names):
        self.assertEqual(set(mapping), set(ROLES))
        self.assertEqual(set(mapping.values()), set(names))
        for r, c in mapping.items():
            self.assertIn(c, x.s["pools"][seat][r])
            self.assertGreaterEqual(x.s["scouts"][seat]["played"][r][c], 1)

    def test_adverse_rules_preserve_disagreements(self):
        for key in ("xin_no_reset", "viktor_start", "duelist_veto", "jax_start", "both_top_starts"):
            self.assertIn("Annie", self.models[key].breaks)
        self.assertEqual(len(self.models["gragas_no_start"].safe["Annie"]), 26)
        self.assertEqual(self.models["opponent_two"].safe["Annie"], ["Gragas"])
        self.assertEqual(self.models["player_two"].breaks, ["Xin Zhao"])
        self.assertNotIn("Annie", self.models["player_two"].names)
        strict = self.models["ambessa_start"].explain(*BANS, FOURTH)
        self.assertEqual([r["pair"] for r in strict["answers"] if r["works"]], [("Ambessa", "Xin Zhao")])

    def test_population_keeps_the_unscorable_openings(self):
        x = wave.population()
        self.assertEqual(x["total"], 43)
        self.assertEqual([x["totals"][k]["answered"] for k in wave.BASE], [8, 9, 9, 9])
        self.assertEqual({x["totals"][k]["unsolved"] for k in wave.BASE}, {28})
        self.assertEqual(
            [r["id"] for r in x["rows"] if r["sequential"].get("force") != r["default"].get("force")],
            [DEFAULT],
        )
        self.assertEqual(
            [
                r["id"]
                for r in x["rows"]
                if r["lower_team_gate"].get("force") != r["default"].get("force")
            ],
            [203],
        )
        for r in x["rows"]:
            self.assertEqual(r["sequential"].get("force"), r["yunara_clear"].get("force"))
