"""The pre-ban contract, live rehearsal, adversarial search and repair costs."""

from itertools import combinations
import json
import unittest

from metis.draft import snapshot, validate
from metis.lab import DEFAULT, context
from metis.playbook import Books, Window
from metis.pressure import block, explore, problem, legal_line, ban_rows
from metis.search import evaluate


class BookTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.x = problem({}, "jobs", 3)
        cls.search = Books(cls.x)
        cls.menu = cls.search.solve()

    def test_every_smaller_set_fails(self):
        x = self.x
        self.assertEqual(x.counts, (93, 42))
        self.assertEqual(len(x.used), 14)
        self.assertEqual(len(x.needs), 13)
        self.assertEqual(self.search.minimum, 4)
        self.assertEqual(self.search.summary[3], dict(tested=364, possible=364, winners=0))
        self.assertEqual(self.search.summary[4], dict(tested=1001, possible=1001, winners=32))
        self.assertEqual({sum(x.plans[i]["mode"] == "river" for i in m) for m in self.search.menus}, {3})
        self.assertEqual(len(self.search.common()), 8)
        self.assertIn(("Top", "Twisted Fate"), self.search.common())
        self.assertEqual(sum(not x.pressures(m)[0] for m in self.search.menus), 20)

    def test_prune_is_only_a_necessary_condition(self):
        # Compare with unpruned enumeration, including *every* success.
        b = Books(self.x)
        b.prepare_attacks()
        for k in (3, 4):
            kept = []
            for m in combinations(b.opts, k):
                if not b.skip(m) and self.x.win(self.x.success(m)):
                    kept.append(m)
            self.assertEqual(kept, [] if k == 3 else self.search.menus)

    def test_unlimited_single_route_and_early_commitment_controls(self):
        summary = self.search.comparisons
        self.assertTrue(summary["react"]["force"])
        for key in ("river", "side", "fixed"):
            self.assertFalse(summary[key]["force"])
        self.assertEqual(
            summary["river"]["witness"], dict(bans=("Annie", "Gnar"), steal="Wukong", remaining=2)
        )
        self.assertEqual(summary["side"]["witness"]["steal"], "Pantheon")
        self.assertEqual(summary["fixed"]["witness"]["bans"], ("Annie",))
        for k, names in (("river", {"Annie", "Gnar"}), ("side", set())):
            steal = summary[k]["witness"]["steal"]
            for i in self.x.used:
                p = self.x.plans[i]
                if p["mode"] == k and names.isdisjoint(p["pair"]):
                    self.assertIn(steal, p["pair"])

    def test_no_future_picks_or_bans(self):
        base = explore({})
        games = snapshot(DEFAULT)
        past = games[-1][:12]
        games[-1] = past
        self.assertEqual(base, explore(dict(config=dict(games=games))))
        games[-1] = past + self.x.neutral[:4]
        self.assertEqual(base, explore(dict(config=dict(games=games))))
        self.assertNotIn("historical", base)

    def test_every_supported_last_pick_on_every_recommended_ban_path(self):
        x = self.x
        w = x.success(self.menu)
        leaves = set()
        for first in x.active_first:
            second = x.can_force(w, first)
            self.assertIsNotNone(second)
            for third in x.next[first | second]:
                b = first | second | third
                end = next(k for k in x.next[b] if (1 << x.index[b | k]) & w)
                leaves.add(b | end)
        for leaf in leaves:
            denied = {name for code, name in x.names.items() if code & leaf}
            for c, answers in x.responses.items():
                remaining = {last for last in answers if last not in denied}
                if c in denied or not remaining:
                    continue
                expected = set()
                for i in self.menu:
                    p = x.plans[i]
                    if not set(p["pair"]).isdisjoint(denied | {c}):
                        continue
                    legal = remaining - set(p["pair"])
                    if legal and all(
                        sum(evaluate(p["mode"], p["features"], answers[last], clear=p["clear"])) >= 3
                        for last in legal
                    ):
                        expected.add(i)
                self.assertTrue(expected)
                self.assertEqual(set(x.response(self.menu, leaf, c)), expected)

    def test_a_single_earlier_role_can_force_a_dedicated_ban(self):
        base = explore({})
        self.assertEqual(base["cost"]["losses"], 0)
        self.assertEqual(base["wide"]["surviving"], 32)
        self.assertEqual(base["wide"]["passive"], 15)
        self.assertEqual((base["wide"]["losses"], base["wide"]["eligible"]), (844, 26539))
        self.assertEqual(base["wide"]["fixes"], ["Xin Zhao"])
        (entry,) = base["wide"]["entrants"]
        self.assertEqual((entry["champion"], entry["role"], entry["starts"]), ("K'Sante", "Top", 1))
        self.assertEqual(entry["games"][0]["at"][:10], "2026-06-06")
        w = problem(dict(edits={"S": {"Top": {"K'Sante": True}}}), "jobs", 3)
        self.assertTrue(w.win(w.success(self.menu)))
        losses, actions = w.pressures(self.menu)
        self.assertEqual(losses.bit_count(), 424)
        self.assertEqual(actions, ["Xin Zhao"])
        p = base["wide"]["attack"]
        self.assertEqual(legal_line(w, self.menu, p["bans"], p["fourth"])["score"], 2)
        self.assertEqual(p["bans"][::2], ["Gnar", "Wukong"])
        self.assertEqual(p["fourth"], "K'Sante")
        self.assertEqual(p["answers"][0]["last"], "Xin Zhao")
        self.assertEqual(p["answers"][0]["counters"][0]["tests"], (True, True, False, False, False))

    def test_witness_and_both_repairs_replay_complete_legal_drafts(self):
        tests = [dict(demo="attack"), dict(demo="ban", ban="Xin Zhao")] + [
            dict(demo="swap", swap=i) for i in range(3)
        ]
        for n, cfg in enumerate(tests):
            data = explore(dict(wide=True, **cfg))
            self.assertEqual(data["line"]["fourth"], "K'Sante")
            if n == 0:
                self.assertEqual(data["line"]["score"], 2)
            else:
                self.assertGreaterEqual(data["line"]["score"], 3)
            if n == 1:
                self.assertIn("Xin Zhao", data["bans"][1::2])
            if n >= 2:
                self.assertEqual(data["cost"]["losses"], 0)
            if n == 2:
                self.assertIn("Renekton", data["menu"][3]["pair"])
            for card, answer in zip(data["menu"], data["line"]["answers"]):
                for last in answer.get("counters", []):
                    game = data["prefix"] + data["bans"] + [data["fourth"], *card["pair"], last["last"]]
                    validate(self.x.s["games"][:-1] + [game])
                    self.assertEqual(
                        set(last["enemy"].values()), set(self.x.theirs + [data["fourth"], last["last"]])
                    )

    def test_every_untargeted_ban_state_and_neutral_pads(self):
        x = self.x
        self.assertEqual(block(x, x.neutral[:4]), 0)
        full = x.pool(self.menu)
        scope = x.passive(self.menu)
        for j, b in enumerate(x.bans):
            self.assertEqual(bool(scope & (1 << j)), x.active(b) and (b & full).bit_count() <= 2)
        self.assertFalse(scope & ~x.success(self.menu))
        for c in (x.neutral[0], x.neutral[1]):
            self.assertEqual(
                [r["safe"] for r in ban_rows(x, self.menu, [c])],
                [r["safe"] for r in ban_rows(x, self.menu, [x.neutral[2]])],
            )

    def test_single_change_can_kill_the_result(self):
        veto = explore(dict(config=dict(edits={"F": {"Top": {"Twisted Fate": False}}})))
        self.assertNotIn("menu", veto)
        self.assertIn("Gnar", veto["base"]["comparisons"]["react"]["fails"])
        self.assertNotIn("menu", explore(dict(contract="front")))
        self.assertNotIn("menu", explore(dict(target=4)))
        for cfg in (dict(sequential=True), dict(traits={"Yunara": ["clear"]})):
            y = problem(cfg, "jobs", 3)
            self.assertTrue(y.comparison()["side"]["force"])

    def test_fifteen_minute_blocks_have_a_real_cut_counterexample(self):
        d = explore(dict(wide=True, demo="swap", swap=0))
        x = problem({"opponentMinimum": 1}, "jobs", 3)
        rep = d["practice"]
        self.assertEqual([r["states"] for r in rep["rows"]], [0, 15187, 23755, 26539])
        prepared = tuple(p["id"] for p in d["menu"])
        for item in rep["rows"]:
            self.assertEqual(len(item["ids"]), item["slots"])
            self.assertTrue(set(item["ids"]) & set(rep["pin"]))
            space = x.passive(prepared)
            self.assertEqual(
                item["states"],
                max(
                    (space & x.success(menu)).bit_count()
                    for menu in combinations(prepared, item["slots"])
                    if set(menu) & set(rep["pin"])
                ),
            )
            if item["states"] == rep["states"]:
                self.assertIsNone(item["example"])
            else:
                gap = item["example"]
                subset = item["ids"]
                under = legal_line(x, subset, gap["bans"], gap["fourth"])
                self.assertFalse(any(a["meets"] for a in under["answers"]))
                for restore in gap["restore"]:
                    self.assertNotIn(restore, subset)
                    self.assertTrue(
                        legal_line(x, [restore], gap["bans"], gap["fourth"])["answers"][0]["meets"]
                    )
        fix = explore(dict(wide=True, demo="ban", ban="Xin Zhao"))["practice"]
        self.assertEqual(fix["ban"], "Xin Zhao")
        self.assertEqual(fix["states"], fix["rows"][-1]["states"])

    def test_rehearsals_have_legal_anchors_and_exact_removal_costs(self):
        for payload in [
            dict(wide=True, demo="swap", swap=0),
            dict(wide=True, demo="ban", ban="Xin Zhao"),
            dict(demo="sample"),
            dict(wide=True, demo="attack"),
            {},
        ]:
            data = explore(payload)
            x = problem({"opponentMinimum": 1} if payload.get("wide") else {}, "jobs", 3)
            practice = data["practice"]
            all_ids = [c["id"] for c in data["menu"]]
            domain = x.passive(all_ids)
            if practice["ban"]:
                domain &= ~x.free[practice["ban"]]
            for row in practice["rows"]:
                self.assertEqual([r["id"] for r in row["exercises"]], list(row["ids"]))
                for drill in row["exercises"]:
                    id = drill["id"]
                    rest = [other for other in row["ids"] if other != id]
                    self.assertEqual(
                        row["states"] - (domain & x.success(rest)).bit_count(), drill["statesLost"]
                    )
                    no_other = 0
                    for i, c in enumerate(x.calls):
                        candidates = domain & x.coverage[id][i] & x.needs[c]
                        for plan in rest:
                            candidates &= ~x.coverage[plan][i]
                        no_other += candidates.bit_count()
                    self.assertEqual(drill["exclusive"], no_other)
                    if "bans" not in drill:
                        self.assertFalse(any(v & domain for v in x.coverage[id]))
                        continue
                    bans = drill["bans"]
                    line = legal_line(x, row["ids"], bans, drill["fourth"])
                    answers = [a for a in line["answers"] if a["meets"]]
                    self.assertEqual(drill["alone"], len(answers) == 1)
                    match = next(a for a in answers if a["id"] == id)
                    self.assertEqual(drill["last"], match["last"])
                    self.assertEqual(drill["tests"], match["counters"][0]["tests"])
                    if drill["staff"]:
                        self.assertEqual((bans, drill["fourth"]), (data["bans"], data["fourth"]))
                    else:
                        self.assertTrue(drill["inScope"])
                        self.assertFalse(
                            set(bans[1::2]) & set().union(*(x.plans[i]["pair"] for i in all_ids))
                        )
                        if practice["ban"]:
                            self.assertEqual(bans[1], practice["ban"])
                    if payload.get("swap") == 0 and drill["staff"]:
                        self.assertEqual(
                            (drill["fourth"], drill["last"], drill["score"]), ("K'Sante", "Vi", 3)
                        )

    def test_manual_play_and_validation(self):
        data = explore(dict(demo="sample"))
        self.assertIn(["river"], [p["modes"] for p in data["picks"]])
        self.assertIn(["side"], [p["modes"] for p in data["picks"]])
        self.assertEqual(data["line"]["score"], 3)
        json.dumps(data, allow_nan=False)
        for malformed in (
            dict(target=False),
            dict(target=0),
            dict(contract="auto"),
            dict(wide=1),
            dict(swap=9),
            dict(demo="ban", wide=True, ban="Naafiri"),
            dict(bans=["Annie", "Annie"]),
            dict(bans=["Lulu"]),
            dict(bans=["Nonsense"]),
            dict(fourth="Gnar"),
            dict(bans=[self.x.s["locked"][0]]),
        ):
            with self.subTest(malformed=malformed), self.assertRaises(ValueError):
                explore(malformed)
        second = context(dict(first="Team Liquid"))
        with self.assertRaises(ValueError):
            Window(second)
