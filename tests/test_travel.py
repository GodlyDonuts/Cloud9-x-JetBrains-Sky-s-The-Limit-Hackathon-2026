"""The June transfer stress test must keep roles, evidence and decisions aligned."""

import json
from unittest import TestCase

from metis import travel, wave, whole_book
from metis.catalog import TAGS
from metis.draft import REPLAYS
from metis.lab import DEFAULT


class TravelTests(TestCase):
    def test_controls_are_factual_and_cut_off(self):
        record = travel.evidence()
        self.assertEqual(
            record["extras"], ["Aatrox", "Aurora", "Cho'Gath", "Fiora", "Gwen"]
        )
        self.assertEqual(record["repeated"], ["Aatrox", "Aurora", "Cho'Gath", "Gwen"])
        self.assertEqual(
            (
                record["domestic"],
                record["starts"],
                record["prior"],
                record["priorSeries"],
            ),
            (45, 45, 101, 38),
        )
        self.assertEqual(record["patch"], "26.11")
        for r in record["rows"]:
            for g in r["games"] + r["local"]:
                self.assertLess(g["at"][:10], record["cutoff"][:10])
                self.assertNotIn("winner", g)
        gwen = next(r for r in record["rows"] if r["name"] == "Gwen")
        self.assertEqual(
            (gwen["lcs"], gwen["team"], gwen["korean"], gwen["series"]), (0, 0, 6, 6)
        )
        self.assertEqual(record["player"], "Morgan")
        self.assertEqual(sum(r["lcs"] for r in record["rows"]), 45)
        self.assertEqual(sum(r["korean"] for r in record["rows"]), 101)

    def test_proof_uses_every_prior_card_and_every_novel_role_pair(self):
        d = travel.api({})
        proof = d["proof"]
        self.assertEqual(
            (proof["literal"], proof["replyCount"], proof["possible"]),
            (1, 137, ["Gragas"]),
        )
        self.assertEqual(len(proof["rows"]), 20)
        self.assertEqual(len(proof["prior"]), 10)
        self.assertEqual(proof["passing"], [dict(Top="Gwen", Jungle="Xin Zhao")])
        choices = [r for r in proof["rows"] if r["fourthOK"]]
        self.assertEqual(
            {r["roles"]["Top"] for r in choices}, {"Gwen", "K'Sante", "Ambessa"}
        )
        for r in choices:
            n = r["roles"]["Top"]
            self.assertEqual(r["collision"], [] if n == "Gwen" else [n])
            self.assertEqual(r["misses"], r["collision"])
        self.assertFalse(any(c["coFive"] for c in d["cards"]))
        self.assertFalse(d["originalGaps"])
        self.assertEqual(d["base"]["newPairs"], 1)
        self.assertEqual(d["base"]["plans"], 4)
        self.assertEqual(len(d["minimum"]["familiar"]["ties"]), 6)
        self.assertEqual(d["minimum"]["frontier"], 427)

    def test_condition_on_availability_and_revealed_draft_order(self):
        data = travel.evidence()
        order = data["order"]
        self.assertEqual(len(order["games"]), data["starts"])
        self.assertEqual(
            [
                order[x]
                for x in ["eligible", "final", "late", "at17", "paired", "topFirst"]
            ],
            [41, 39, 10, 3, 2, 0],
        )
        both = []
        for g in order["games"]:
            self.assertLess(g["at"], data["cutoff"])
            self.assertEqual(
                g["late"], g["seat"] == "S" and g["openAt17"] and g["topAt"] >= 17
            )
            self.assertEqual(g["both"], g["late"] and g["jungleAt"] >= 17)
            if g["both"]:
                self.assertEqual((g["topAt"], g["jungleAt"]), (20, 17))
                both.append((g["reference"], g["fourth"], g["last"]))
        self.assertEqual(
            both,
            [
                ("LOLTMNT01_394402", "Nocturne", "Shen"),
                ("LOLTMNT01_382460", "Sejuani", "Jax"),
            ],
        )

    def test_late_gwen_can_answer_other_tops_but_cannot_preempt_c9(self):
        q = dict(allow=["Gwen"], gwenLast=True)
        late = travel.api({"situation": q})
        self.assertTrue(late["gwenLast"])
        self.assertEqual(late["minimum"], travel.api({})["minimum"])
        self.assertEqual(late["oldGaps"], [])
        self.assertEqual(
            late["proof"]["passing"], [dict(Top="Gwen", Jungle="Xin Zhao")]
        )

        def hinge(fourth):
            return travel.api(
                dict(
                    situation=q,
                    kind="hinge",
                    query=dict(first="Annie", second="Gragas", fourth=fourth),
                )
            )

        with self.assertRaises(ValueError):
            hinge("Gwen")
        answers = [r for r in hinge("Wukong")["line"]["answers"] if r["works"]]
        self.assertEqual(len(answers), 3)
        for r in answers:
            self.assertEqual(
                any(v["enemy"]["Top"] == "Gwen" for v in r["trials"]),
                "Gwen" not in r["pair"],
            )
        self.assertFalse(
            travel.api(
                dict(situation=q, kind="whole", query={"menu": late["base"]["ids"]})
            )["tested"]["obstructions"]
        )
        for args in [
            dict(gwenLast=True),
            dict(allow=["Gwen"], gwenLast=1),
            dict(allow=["Gwen"], gwenLast="false"),
        ]:
            with self.assertRaises(ValueError):
                travel.api({"situation": args})

    def test_new_fourth_closes_just_one_line(self):
        q = {"allow": ["Gwen"]}
        d = travel.api({"situation": q})
        self.assertEqual(d["oldGaps"], ["Gwen"])
        self.assertEqual([g["name"] for g in d["originalGaps"]], ["Annie"])
        self.assertFalse(d["proof"]["passing"])
        self.assertEqual(len(d["proof"]["rows"]), 20)
        self.assertEqual(d["proof"]["possible"], ["Gragas"])
        self.assertEqual(d["proof"]["fourths"], 19)
        self.assertEqual(d["minimum"]["frontier"], 557)
        for k, expected in (("familiar", (2, 4, 24)), ("compact", (3, 3, 3))):
            b = d["minimum"][k]
            self.assertEqual((b["newPairs"], b["plans"], len(b["ties"])), expected)
        checks = {v["name"]: v for v in d["checks"]}
        self.assertFalse(checks["Gwen"]["original"])
        self.assertEqual(checks["Gwen"]["passed"], [9, 14, 30, 31])
        self.assertEqual(len(d["repair"]["preserve"]), 4)
        self.assertEqual(len(d["repair"]["change"]), 2)
        for r in d["repair"]["change"]:
            self.assertEqual(r["drop"], [13])
            self.assertIn(r["add"], [[14], [31]])
        for r in d["repair"]["change"] + d["repair"]["preserve"]:
            self.assertEqual(
                set(r["ids"]), set(d["base"]["ids"] + r["add"]) - set(r["drop"])
            )
            b = travel.api(
                {"situation": q, "kind": "whole", "query": {"menu": r["ids"]}}
            )["tested"]
            self.assertFalse(b["obstructions"])
            self.assertEqual(sum(row["count"] for row in b["policy"]), 138)
            self.assertEqual(b["newPairs"], 2)
        # The newly taken top disallows every C9 pair including the same champion.
        response = travel.api(
            {
                "kind": "hinge",
                "situation": q,
                "query": dict(first="Annie", second="Gragas", fourth="Gwen"),
            }
        )
        passing = [a for a in response["line"]["answers"] if a["works"]]
        self.assertEqual(len(passing), 4)
        for v in passing:
            self.assertNotIn("Gwen", v["pair"])
            self.assertTrue(v["trials"])
            self.assertTrue(
                all(
                    not t["reasons"] and t["enemy"]["Top"] == "Gwen"
                    for t in v["trials"]
                )
            )

    def test_old_roles_do_not_become_domestic_starts(self):
        before = whole_book.api({})
        m = travel.model(("Gwen",), ())
        self.assertIn("Gwen", m.h.x.s["pools"]["S"]["Top"])
        self.assertEqual(m.h.x.s["scouts"]["S"]["played"]["Top"]["Gwen"], 0)
        self.assertNotIn(
            "Gwen", wave.load(DEFAULT, "sequential").s["pools"]["S"]["Top"]
        )
        self.assertEqual(before, whole_book.api({}))
        self.assertEqual(REPLAYS[DEFAULT]["actions"][:14], before["prefix"])

    def test_conditional_join_never_rewrites_champion_mechanics(self):
        for who in ("Shen", "Camille"):
            with self.subTest(who):
                d = travel.api({"situation": {"joins": [who]}})
                self.assertEqual([g["name"] for g in d["forcing"]], ["Annie"])
                self.assertIsNone(d["minimum"]["familiar"])
                self.assertEqual(d["proof"]["literal"], 0)
                self.assertIsNone(d["repair"])
                self.assertEqual(len(d["challenged"]), 3)
                for a in d["challenged"]:
                    self.assertFalse(a["works"])
                    self.assertEqual([t["last"] for t in a["stops"]], [who])
                    self.assertEqual(
                        set(a["stops"][0]["tools"]), {"Neeko", "Wukong", who}
                    )
                self.assertNotIn("start", TAGS[who])
                base = whole_book.cached("sequential")
                m = travel.model((), (who,))
                for key, values in m.h.x.enemy.items():
                    if set(key) != {"Wukong", who}:
                        self.assertEqual(values, base.h.x.enemy[key])
        self.assertEqual(len(wave.VARIANTS), 13)
        self.assertEqual(travel.api({})["proof"]["possible"], ["Gragas"])

    def test_invalid_inputs(self):
        for q in [
            {"allow": ["Gwen"]},
            {"situation": None},
            {"situation": {"allow": "Gwen"}},
            {"situation": {"allow": ["Camille"]}},
            {"situation": {"allow": ["Gwen", "Gwen"]}},
            {"situation": {"allow": ["Locke"]}},
            {"situation": {"joins": ["Yorick"]}},
            {"situation": {"allow": [True]}},
            {"situation": {"enemy": True}},
            {"kind": "fake"},
            {"kind": "hinge", "query": {"id": 8}},
            {"kind": "whole", "query": {"variant": "default"}},
            {"query": {"fourth": "Gwen"}},
            {"query": []},
        ]:
            with self.subTest(q=q), self.assertRaises(ValueError):
                travel.api(q)
        self.assertEqual(
            travel.controls({"allow": ["Gwen", "Aatrox"]}),
            (("Aatrox", "Gwen"), (), False),
        )
        json.dumps(travel.api({}), allow_nan=False)

    def test_independent_solver_agrees_card_by_card(self):
        from tools.verify_travel import calculate

        for additions in ((), ("Gwen",), tuple(travel.evidence()["extras"])):
            with self.subTest(additions=additions):
                ref = calculate(additions)
                m = travel.model(additions, ())
                cost = travel.cost(m)
                for key, k in (("familiar", "novel"), ("compact", "size")):
                    solution = cost[key]
                    self.assertEqual(
                        (solution["newPairs"], solution["plans"]), ref[k + "_first"]
                    )
                    witnesses = frozenset(
                        frozenset(travel.identity(m.h.cards[i]) for i in ids)
                        for ids in solution["ties"]
                    )
                    self.assertEqual(witnesses, ref[k + "_ties"])
