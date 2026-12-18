"""Synthetic oracle for the production draft proof."""

from collections import Counter
from functools import lru_cache
from itertools import combinations
import unittest

from metis.catalog import CHAMPIONS, ROLES
from metis.draft import completions, picks, validate
from metis.faults import FaultWindow, Minimums
from metis.playbook import Window
from metis.pressure import ban_rows, legal_line, repair_line, cost, attack


def fixture():
    champions = sorted(CHAMPIONS)
    prefix = champions[:12]
    a, b, c, d, e, f, g = champions[12:19]
    originals = {
        "F": [picks(prefix, "F"), [a, b, c], [d, e]],
        "S": [picks(prefix, "S"), [a, b], [d, f]],
    }
    pools = {
        seat: {r: set(names) for r, names in zip(ROLES, [*([x] for x in front), bot, supp])}
        for seat, (front, bot, supp) in originals.items()
    }
    tags = {name: {"start", "zone", "anchor", "reach"} for name in champions}
    scouts = {
        seat: dict(counts=Counter(), played={r: Counter() for r in ROLES}, games=[]) for seat in pools
    }
    base = dict(
        games=[prefix],
        patch="26.17",
        first="Cloud9",
        locked=set(),
        pools=pools,
        tags=tags,
        scouts=scouts,
        rejoin=False,
        sequential=False,
    )
    wide = {
        **base,
        "pools": {
            **pools,
            "S": {**pools["S"], ROLES[3]: {a, b, c}, ROLES[4]: {d, f, g}},
        },
    }
    return base, wide


def fault_fixture():
    base, wide = fixture()
    champs = sorted(CHAMPIONS)
    prefix = base["games"][-1]
    attacked, guard = picks(prefix, "F"), picks(prefix, "S")
    base["tags"] = {c: set() for c in champs}
    base["tags"].update(
        {
            attacked[0]: {"start", "zone", "anchor"},
            attacked[1]: {"start"},
            guard[0]: {"reset"},
            champs[14]: {"reset"},
            champs[18]: {"reset"},
        }
    )
    wide["tags"] = base["tags"]
    # Give Cloud9 a disjoint 3x3 finish supply. Opponent additions can
    # spoil free bans without thereby spoiling the quantified active policy.
    for slot, role in enumerate(ROLES[-2:]):
        base["pools"]["F"][role] = set(champs[19 + 3 * slot : 22 + 3 * slot])
    return base, wide


class Oracle:
    """Enumerate the ban game using concrete champion names and set membership."""

    def __init__(self, x, concrete, pairs, scorer):
        self.x = x
        self.concrete = frozenset(concrete)
        self.pairs = pairs
        self.score = scorer

    @lru_cache(None)
    def enemies(self, banned):
        return [set(pair) for pair in self.pairs if not banned.intersection(pair)]

    def answer(self, menu, banned, fourth):
        allowed = [next(iter(pair - {fourth})) for pair in self.enemies(banned) if fourth in pair]
        good = []
        for i in menu:
            plan = self.x.plans[i]
            hands = set(plan["pair"])
            if hands & (banned | {fourth}):
                continue
            lasts = set(allowed) - hands
            if lasts and all(sum(self.score(plan, fourth, last)) >= self.x.target for last in lasts):
                good.append(i)
        return good

    def safe(self, depth, banned, menu, fixed=False):
        if depth == 4:
            fourths = set().union(*self.enemies(banned))
            answers = [self.answer(menu, banned, c) for c in fourths]
            return bool(set.intersection(*(set(ids) for ids in answers))) if fixed else all(answers)
        children = (banned | {c} for c in self.concrete - banned if self.enemies(banned | {c}))
        return (any if depth % 2 else all)(
            self.safe(depth + 1, after, menu, fixed) for after in children
        )

    safe = lru_cache(None)(safe)


class PlaybookInvariants(unittest.TestCase):
    def test_collapsed_proof_matches_concrete_name_oracle(self):
        for scenario in fixture():
            x = Window(scenario)

            def judge(plan, fourth, last):
                # Vary good and bad endings, independent of the draft's fabricated tags.
                return (int(sum(map(ord, "".join((*plan["pair"], fourth, last)))) % 3 != 0),)

            x.prepare(1, "score", judge=judge)
            pairs = completions(x.theirs, scenario["pools"]["S"], set(x.prefix))
            names = sorted(set().union(*pairs, *(p["pair"] for p in x.plans)))
            concrete = [*names, *x.neutral[:4]]
            oracle = Oracle(x, concrete, pairs, judge)
            for menu in (tuple(x.admitted), (0,), tuple(x.admitted[1::2])):
                won = x.success(menu)
                self.assertEqual(x.win(won), oracle.safe(0, frozenset(), menu))
                self.assertEqual(x.win(x.early(menu)), oracle.safe(0, frozenset(), menu, True))
                for bans in combinations(concrete, 4):
                    denied = frozenset(bans)
                    live = oracle.enemies(denied)
                    if not live:
                        continue
                    blocked = sum(x.codes.get(c, 0) for c in bans)
                    win = oracle.safe(4, denied, menu)
                    self.assertEqual(bool(won & (1 << x.index[blocked])), win)
                    held = set().union(*(x.plans[i]["pair"] for i in menu))
                    passive = len(held & denied) <= 2
                    self.assertEqual(bool(x.passive(menu) & (1 << x.index[blocked])), passive)
                    for fourth in set().union(*live):
                        actual = legal_line(x, menu, list(bans), fourth)
                        self.assertEqual(
                            [a["id"] for a in actual["answers"] if a["meets"]],
                            oracle.answer(menu, denied, fourth),
                        )
                        for a in actual["answers"]:
                            for counter in a.get("counters", []):
                                validate(
                                    [
                                        [
                                            *x.prefix,
                                            *bans,
                                            fourth,
                                            *x.plans[a["id"]]["pair"],
                                            counter["last"],
                                        ]
                                    ]
                                )
                for first in concrete:
                    if not oracle.enemies(frozenset({first})):
                        continue
                    for row in ban_rows(x, menu, [first]):
                        self.assertEqual(
                            row["safe"], oracle.safe(2, frozenset({first, row["name"]}), menu)
                        )

    def test_interval_bounds_match_exhaustive_subset_search(self):
        base, wide = fault_fixture()
        direct = Window(base)
        direct.prepare(3, "jobs")
        frozen = [direct.plans[i] for i in direct.admitted if i in (0, 4, 8)]
        audit = FaultWindow(base, wide, frozen)
        search = Minimums(audit)
        self.assertTrue(all(search.exact(0).values()))
        self.assertFalse(search.exact(search.universe)["fixedFree"])
        self.assertTrue(search.exact(search.universe)["fixedTargeted"])
        # Every interval certificate must hold at each compatible leaf.
        goals = tuple(search.exact(0))
        universe = range(search.universe + 1)
        for known in universe:
            for possible in universe:
                if known & possible != known:
                    continue
                for goal in goals:
                    if search.certified(goal, known, possible):
                        self.assertTrue(
                            all(
                                search.exact(test)[goal]
                                for test in universe
                                if known & test == known and possible & test == test
                            )
                        )
        for goal in goals:
            failures = [m for m in universe if not search.exact(m)[goal]]
            _, minimum, actual = search.search(goal)
            expected = min((m.bit_count() for m in failures), default=None)
            self.assertEqual(minimum, expected)
            self.assertCountEqual(actual, [m for m in failures if m.bit_count() == expected])

    def test_new_last_pick_can_restore_previously_unanswerable_fourth(self):
        base, wide = fixture()
        tight = Window(base)
        full = Window(wide)
        for x in (tight, full):
            x.prepare(3, "jobs")
        a, _, _, d, _, f, _ = sorted(CHAMPIONS)[12:19]
        original = next(i for i, p in enumerate(tight.plans) if frozenset(p["pair"]) == {a, d})
        widened = next(i for i, p in enumerate(full.plans) if frozenset(p["pair"]) == {a, d})
        bans = [f, *full.neutral[:3]]
        # Other remains a possible fourth in both. The same Cloud9 card
        # consumes the original legal last, but an added role restores one.
        fourth = sorted(CHAMPIONS)[13]
        self.assertFalse(legal_line(tight, [original], bans, fourth)["answers"][0]["meets"])
        self.assertTrue(legal_line(full, [widened], bans, fourth)["answers"][0]["meets"])


class InsuranceReplay(unittest.TestCase):
    def test_verified_c14_insurance_must_replay_even_when_c16_is_too_late(self):
        base, wide = fault_fixture()
        wide["pools"]["S"][ROLES[3]] = base["pools"]["S"][ROLES[3]]
        filler = sorted(CHAMPIONS)[25]
        wide["pools"]["F"][ROLES[3]].add(filler)
        primary, secondary = sorted(base["pools"]["S"][ROLES[4]])
        wide["scouts"]["S"]["counts"].update({primary: 7, filler: 6, secondary: 5})
        x = Window(wide)
        x.prepare(3, "jobs")
        menu = (0, 4, 8)
        choices = cost(x, menu)
        self.assertTrue(choices["force"])
        self.assertEqual(choices["fixes"], ["Braum"])
        proof = attack(x, menu, x.pressures(menu)[0], choices["fixes"])
        self.assertEqual(proof["bans"], ["Aurora", "Bel'Veth", "Brand", "Darius"])
        bans, fourth = repair_line(x, menu, proof, "Braum")
        self.assertEqual(bans[1], "Braum")
        self.assertEqual(bans[::2], proof["bans"][::2])
        self.assertEqual(fourth, proof["fourth"])
        self.assertGreaterEqual(legal_line(x, menu, bans, fourth)["score"], 3)
