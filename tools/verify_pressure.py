"""Independent check for the four-ban rehearsal.

Rebuild the role assignments with the direct checker, then test every
assignment against the remaining last picks. Counting prefixes and solving
turns 13–16 use separate paths. No campaign frequencies enter either one.
"""

from argparse import ArgumentParser
from collections import Counter
from itertools import combinations
import json
from math import comb, perm
from pathlib import Path
import subprocess
from time import perf_counter

from metis.catalog import ROLES
from metis.relay import CLOCK_RULES, VARIANTS, exercise
from metis.relay_view import api
from tools.verify_clock import Audit, OPENERS, R, S

PRIMARY = ("pin", "pin-top", "pin-ksante", "pin-both")
ALL = ("pin", "signal", *CLOCK_RULES)
P, M, G, K, T = "Poppy", "Maokai", "Gragas", "K'Sante", "Taliyah"
BOTH_MIDS = {"Annie", T}
DIRECTIONS = ("either", "react")


def singles(bits):
    return not bits & (bits - 1)


class Boundary:
    """A direct certificate for the set of possible turn-16 actions.

    A bit for each champion that can appear and one extra bit for names
    outside the role pools. Three prior bans cannot exhaust this last class.
    """

    def __init__(self, variant):
        self.variant = variant
        check = Audit(VARIANTS[variant])
        self.free = sorted(check.free)
        self.enemy = sorted(set().union(*check.enemy))
        self.used = sorted(set(self.enemy).union(*check.own))
        self.extra = sorted(set(check.free) - set(self.used))
        assert len(self.extra) >= 5
        self.other = 1 << len(self.used)
        self.code = {n: 1 << i for i, n in enumerate(self.used)}
        self.rows = []
        self.lookup = {}
        for fourth in self.enemy:
            answers = {}
            for pair, roles in check.enemy.items():
                if fourth in pair:
                    (last,) = set(pair) - {fourth}
                    # Only champion sets affect the enemy's spell credits.
                    answers[last] = roles[0]
            trials = set()
            for pair, lineups in check.own.items():
                if fourth in pair:
                    continue
                lasts = answers.keys() - set(pair)
                if not lasts:
                    continue
                for own in lineups:
                    lost_river = lost_side = 0
                    for last in lasts:
                        flags = check.calls(own, answers[last])
                        if not flags & R:
                            lost_river |= self.code[last]
                        if not flags & S:
                            lost_side |= self.code[last]
                    trials.add(
                        (self.mask(pair), self.mask(lasts), lost_river, lost_side)
                    )
            self.rows.append((self.code[fourth], self.mask(answers), sorted(trials)))
        check.calls.cache_clear()

    def mask(self, bans):
        return sum(self.code.get(c, 0) for c in bans)

    def names(self, bits, bans):
        return [
            c
            for c in self.free
            if c not in bans and bits & self.code.get(c, self.other)
        ]

    def solve(self, banned):
        if banned in self.lookup:
            return self.lookup[banned]
        unspent = ((self.other << 1) - 1) & ~banned
        early = late = unspent
        live = 0
        for fourth, lasts, trials in self.rows:
            available = lasts & ~banned
            if fourth & banned or not available:
                continue
            # Banning the fourth or its only remaining last removes
            # this obligation. Exclude cases with no fourth left later.
            duty = unspent & ~fourth
            if singles(available):
                duty &= ~available
            live |= duty
            need = late & duty
            if not need:
                continue
            early_moves = late_moves = 0
            for pair, options, no_river, no_side in trials:
                remaining = options & ~banned
                if pair & banned or not remaining:
                    continue
                can = need & ~pair
                if singles(remaining):
                    can &= ~remaining
                failures = no_river & remaining, no_side & remaining
                for losses in failures:
                    if singles(losses):
                        early_moves |= can & (losses or can)
                # Roles were fixed before intersecting the failures.
                either = failures[0] & failures[1]
                if singles(either):
                    late_moves |= can & (either or can)
                if late_moves & need == need and early_moves & need == need:
                    break
            early &= ~duty | early_moves
            late &= ~duty | late_moves
            if not late:
                break
        result = early & live, late & live
        assert result[0] & ~result[1] == 0
        self.lookup[banned] = result
        return result

    def options(self, pre, late=True):
        assert len(set(pre)) == len(pre) == 3 and set(pre) <= set(self.free)
        return self.names(self.solve(self.mask(pre))[late], pre)

    def witness(self, pre, final, late=True):
        if final in pre or final not in self.free:
            return False
        return bool(self.solve(self.mask(pre))[late] & self.code.get(final, self.other))

    def compare(self, client=False):
        """Every distinct prior blocked set, including no material ban."""
        branch = exercise(VARIANTS[self.variant]).branch(*OPENERS)
        assert self.free == branch.free
        histogram = Counter()
        cells = []
        for amount in range(4):
            for positions in combinations(self.used, amount):
                pre = (*positions, *self.extra[: 3 - amount])
                blocked = branch.mask_of(pre)
                oracle = self.solve(self.mask(pre))
                counts = []
                for goal, bits in zip(DIRECTIONS, oracle):
                    expected = self.names(bits, pre)
                    actual = branch.names(branch.final(blocked, goal))
                    if expected != actual:
                        raise AssertionError(
                            (self.variant, pre, goal, set(expected) ^ set(actual))
                        )
                    counts.append(len(expected))
                histogram[tuple(counts)] += 6 * comb(len(self.extra), 3 - amount)
                if client:
                    cells.append([pre, *oracle])
        assert histogram.total() == perm(len(self.free), 3)
        if client:
            query = dict(
                case=self.variant,
                opener=OPENERS[0],
                third=OPENERS[1],
                goal="react",
                bans=["Annie", G, "Kennen", "Pantheon"],
            )
            payload = dict(
                line=api(query),
                roles=ROLES,
                cells=cells,
                used=self.used,
                counts=[[a, b, n] for (a, b), n in histogram.items()],
            )
            subprocess.run(
                ["node", str(Path(__file__).with_suffix(".mjs"))],
                input=json.dumps(payload),
                text=True,
                check=True,
            )
        return histogram

    def forced(self, target=None, late=True, reserve=False):
        """For each first ban, one 14 must handle all permitted 15s.

        Use three explicit anonymous representatives plus the named
        target if needed. An actual swap with an anonymous 14 always
        has an anonymous 15 left as a counter.
        """
        distinguished = set(self.used)
        if target:
            distinguished.add(target)
        extras = [x for x in self.extra if x not in distinguished]
        moves = sorted(distinguished - ({target} if reserve else set())) + extras[:3]
        outcomes = {}
        for first in moves:
            okay = []
            for second in moves:
                if first == second:
                    continue
                for third in moves:
                    if third in (first, second):
                        continue
                    pre = first, second, third
                    test = self.solve(self.mask(pre))[late]
                    if not test or (
                        target
                        and target not in pre
                        and not test & self.code.get(target, self.other)
                    ):
                        break
                else:
                    okay.append(second)
            if okay:
                outcomes[first] = okay
        # Expand both indices. Swapping an unused name cannot change
        # feasibility, but using the same literal name twice is illegal.
        return {
            first: [
                n
                for n in self.free
                if n != first
                and (n in good or (n in extras and any(x in extras for x in good)))
            ]
            for first in self.free
            if (good := outcomes.get(first if first in distinguished else extras[0]))
        }

    def read(self, first_action, rank, late=True, target=None):
        """All literal histories reachable by this policy. Keep failures."""
        bad = []
        total = 0
        for first in self.free:
            second = first_action(first)
            assert second in self.free and second != first
            for third in self.free:
                if third in (first, second):
                    continue
                pre = (first, second, third)
                final = next(n for n in rank(pre) if n not in pre)
                total += 1
                if (target and target not in (*pre, final)) or not self.witness(
                    pre, final, late
                ):
                    bad.append((*pre, final))
        assert total == len(self.free) * (len(self.free) - 2)
        return bad


def poppy_cases(tree):
    """Compare a fixed list against one yes/no call with the same names."""

    def first(n):
        return G if n == P else P

    base = (G, M, "Pantheon")
    alt = (M, G, "Pantheon")
    orders = (lambda _: base, lambda _: alt, lambda pre: alt if T in pre else base)
    bad = [tree.read(first, f, target=P) for f in orders]
    assert [len(b) for b in bad] == [2, 4, 0]
    assert all({a, c} == BOTH_MIDS for a, b, c, d in bad[0])
    assert set(tree.options((P, G, M))) == set(tree.free) - {P, G, M}
    for a, b, c, wrong in bad[0] + bad[1]:
        assert tree.options((a, b, c)) == [M if wrong == G else G]
    # In all six failures both G and M were available. A fixed list
    # would need to order them both ways at the same time.
    return bad


def audit(variant, client=False):
    start = perf_counter()
    tree = Boundary(variant)
    histogram = tree.compare(client)
    improvement = sum(n for (before, after), n in histogram.items() if after > before)
    scores = [
        len(tree.forced("Pantheon", late, reserve=True)) for late in (False, True)
    ]
    print(
        variant,
        len(tree.lookup),
        "blocked sets,",
        histogram.total(),
        "prefixes,",
        improvement,
        "gains, Pantheon at 16",
        scores,
        flush=True,
    )
    if variant == "pin":
        assert improvement == 110952 and histogram[(1, 136)] == 792
        assert scores == [4, 137]
        assert (
            set(tree.free) - {"Pantheon"} - tree.forced("Pantheon", reserve=True).keys()
            == BOTH_MIDS
        )
        assert set(tree.forced("Pantheon", False, True)) == {P, M, G, K}
        for a, c in [("Annie", T), (T, "Annie")]:
            for b in tree.free:
                if b not in (a, c, "Pantheon"):
                    assert not tree.witness((a, b, c), "Pantheon")
        assert tree.options(("Annie", G, T)) == [K]
        assert tree.options(("Annie", G, "Kennen"), False) == [K]
        assert (
            sum(
                len(tree.options(("Annie", G, n))) == 136
                and len(tree.options(("Annie", G, n), False)) == 1
                for n in tree.free
                if n not in ("Annie", G)
            )
            == 132
        )
    if variant in ("pin", "pin-top"):
        poppy_cases(tree)
        print(
            "  Poppy policy 19,320/19,320. Fixed priorities miss 2 and 4.", flush=True
        )
    if variant in PRIMARY:
        after_annie = set(tree.forced().get("Annie", ()))
        assert (
            after_annie
            == {
                "pin": {G, K, P, M},
                "pin-top": {P},
                "pin-ksante": {G, K},
                "pin-both": set(),
            }[variant]
        )
        print("  Any target after Annie", sorted(after_annie) or "None", flush=True)
    if variant in ("pin-ksante", "pin-both"):
        assert not improvement
    print(" ", round(perf_counter() - start, 2), "seconds", flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions are required. Run without -O.")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--all", action="store_true", help="Check all clock settings.")
    parser.add_argument(
        "--client", action="store_true", help="Check the browser engine with Node too."
    )
    args = parser.parse_args()
    for key in ALL if args.all else PRIMARY:
        audit(key, args.client)
