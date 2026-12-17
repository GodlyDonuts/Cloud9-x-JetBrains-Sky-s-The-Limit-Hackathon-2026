import json
import unittest
from itertools import combinations

from metis.book_audit import CONTRACT, TARGET
from metis.catalog import ROLES
from metis.faults import DESTINATION, FaultWindow, audit, opening
from metis.lab import context
from metis.playbook import Window
from metis.pressure import explore


class FaultTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = json.loads(DESTINATION.read_text(encoding="utf-8"))
        cls.cases = {c["id"]: c for c in cls.report["cases"]}

    def test_bundled_report_reproduces_all_minimums(self):
        self.assertEqual(json.loads(json.dumps(audit())), self.report)
        self.assertEqual(len(self.cases), 9)
        reoptimized = [c for c in self.cases.values() if c["checks"]["reoptimized"]["status"] == "found"]
        self.assertEqual([c["id"] for c in reoptimized], [77])
        self.assertEqual(
            reoptimized[0]["checks"]["reoptimized"]["witnesses"],
            [
                [
                    dict(role="Top", champion="K'Sante"),
                    dict(role="Mid", champion="Anivia"),
                    dict(role="Mid", champion="Veigar"),
                ]
            ],
        )
        self.assertEqual(self.cases[153]["checks"]["fixedTargeted"]["status"], "no-fault")
        self.assertEqual(self.cases[217]["fullWidening"]["fixedFree"], True)

    def test_every_broken_branch_opens_the_right_frozen_book(self):
        count = 0
        for code, case in self.cases.items():
            for scenario in case["scenarios"]:
                for reason, play in scenario["replays"].items():
                    with self.subTest(code=code, reason=reason, subset=scenario["approvals"]):
                        payload = dict(config=dict(id=code), bans=play["bans"], fourth=play["fourth"])
                        if scenario["approvals"]:
                            payload.update(approvals=scenario["approvals"], wide=True)
                        data = explore(payload)
                        self.assertLess(data["line"]["score"] or 0, TARGET)
                        self.assertEqual(
                            [(tuple(c["pair"]), c["mode"]) for c in data["menu"]],
                            [(tuple(c["pair"]), c["mode"]) for c in case["book"]],
                        )
                        shown = data["wide" if data["expanded"] else "base"]
                        self.assertEqual(
                            shown["details"]["theirPairs"],
                            case["baseOpponentPairs"] + scenario["newOpponentPairs"],
                        )
                        count += 1
        self.assertEqual(count, 23)

    def test_only_new_historical_role_edges_are_admitted(self):
        good = dict(role="Top", champion="K'Sante")
        for approvals in (
            [good, good],
            [],
            [dict(good, extra=True)],
            [dict(good, role="ANY")],
            [dict(good, champion="Unknown")],
            "K'Sante",
            [{"role": []}],
        ):
            with self.subTest(approvals=approvals), self.assertRaises(ValueError):
                explore(dict(config=dict(id=77), wide=True, approvals=approvals))
        with self.assertRaises(ValueError):
            explore(dict(config=dict(id=77), approvals=[good]))
        blocked = dict(id=77, edits={"S": {"Top": {"K'Sante": False}}})
        with self.assertRaises(ValueError):
            explore(dict(config=blocked, wide=True, approvals=[good]))

    def test_last_card_stolen_still_shows_the_prior_game(self):
        for code, champ, player in [(148, "Gwen", "Dhokla"), (152, "K'Sante", "Morgan")]:
            review = explore(dict(config=dict(id=code), wide=True, demo="attack"))
            self.assertIsNone(review["line"]["best"])
            (edge,) = review["wide"]["entrants"]
            self.assertEqual((edge["role"], edge["champion"], edge["player"]), ("Top", champ, player))
            self.assertEqual(len(edge["games"]), 1)

    def test_against_direct_window(self):
        demo = (("Top", "K'Sante"), ("Mid", "Anivia"), ("Mid", "Veigar"))
        examples = {
            77: [sub for n in range(4) for sub in combinations(demo, n)],
            99: [(), (("Top", "Ambessa"),)],
            153: [(), (("Top", "K'Sante"),)],
            176: [(), (("Top", "K'Sante"),)],
        }
        for code, trials in examples.items():
            base, wide = opening(code)
            frozen = self.cases[code]["book"]
            fast = FaultWindow(base, wide, frozen)
            for approvals in trials:
                with self.subTest(case=code, approvals=approvals):
                    self.match_window(code, fast, frozen, approvals)

    def match_window(self, code, fast, frozen, approvals):
        edits = {r: {c: True for role, c in approvals if role == r} for r in ROLES}
        base = fast.base
        direct = Window(context(dict(id=code, games=base["games"], edits={"S": edits})))
        direct.prepare(TARGET, CONTRACT)
        card_keys = {(tuple(c["pair"]), c["mode"]) for c in frozen}
        menu = [i for i, p in enumerate(direct.plans) if (p["pair"], p["mode"]) in card_keys]
        fixed = direct.success(menu)
        everyone = direct.success(direct.used)
        mask = sum(1 << fast.approvals.index(a) for a in approvals)
        family = fast.pair_mask(mask)
        self.assertEqual(
            set(direct.enemy),
            set(fast.base_pairs) | {p for i, p in enumerate(fast.optional) if family & (1 << i)},
        )
        exact = fast.verdicts(family, family)
        self.assertEqual(
            exact,
            dict(
                fixedFree=not direct.pressures(menu, fixed)[0],
                fixedTargeted=direct.win(fixed),
                reoptimized=direct.win(everyone),
            ),
        )

        for check, passed in exact.items():
            if passed:
                continue
            replay = fast.replay(mask, check)
            blocked = sum(direct.codes.get(c, 0) for c in replay["bans"])
            for earlier in range(1, 5):
                partial = sum(direct.codes.get(c, 0) for c in replay["bans"][:earlier])
                self.assertTrue(direct.active(partial))
            self.assertTrue(direct.needs[replay["fourth"]] & (1 << direct.index[blocked]))
            self.assertEqual(
                direct.response(
                    direct.used if check == "reoptimized" else menu,
                    blocked,
                    replay["fourth"],
                ),
                [],
            )
            if check == "fixedFree":
                held = {c for i in menu for c in direct.plans[i]["pair"]}
                self.assertTrue(held.isdisjoint(replay["bans"][1::2]))
            else:
                won = everyone if check == "reoptimized" else fixed
                first = direct.codes.get(replay["bans"][0], 0)
                self.assertIsNone(direct.can_force(won, first))
                if replay["forcingBans"] is not None:
                    targets = replay["forcingBans"]
                    witness = direct.forcing_bans(won, direct.used if check == "reoptimized" else menu)
                    self.assertIsNotNone(witness)
                    self.assertEqual(tuple(targets), witness["bans"])

    def test_interval_does_not_certify_the_sentinels_failing_leaf(self):
        case = self.cases[77]
        fast = FaultWindow(*opening(77), case["book"])
        witness = case["checks"]["reoptimized"]["witnesses"][0]
        mask = sum(1 << fast.approvals.index((a["role"], a["champion"])) for a in witness)
        family = fast.pair_mask(mask)
        # The outcome on the unedited endpoint cannot certify this interval.
        self.assertTrue(fast.verdicts(0, 0)["reoptimized"])
        self.assertFalse(fast.verdicts(0, family)["reoptimized"])
        for scenario in case["scenarios"]:
            approvals = {a["champion"] for a in scenario["approvals"]}
            if approvals == {"K'Sante", "Anivia"}:
                self.assertEqual(
                    {m["ban"] for m in scenario["branch"]["cloud9FirstBans"]},
                    {"Anivia", "Taliyah"},
                )
            elif approvals == {"K'Sante", "Veigar"}:
                self.assertEqual(
                    {m["ban"] for m in scenario["branch"]["cloud9FirstBans"]},
                    {"Taliyah", "Veigar"},
                )
