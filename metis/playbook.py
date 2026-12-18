"""Plan the last four alternating bans before either side makes one.

One bit per *set* of material bans. Keep order in the decision tree, but
share every equivalent residual pool and its position in the coverage masks.
Every nonmaterial ban has the same effect. Its representative is a legal,
distinct champion when a line is played out.
"""

from collections import defaultdict
from itertools import combinations
from functools import reduce
from operator import or_
from math import comb
from .draft import completions, picks
from .patches import roster
from .search import _plans, evaluate, features


def meets(p, contract):
    """An overall total cannot substitute for a coach's mandatory jobs."""
    if contract == "score":
        return True
    if p["mode"] == "side":
        return bool(p["solo"] and p["holder"] and p["mover"])
    return p["features"]["start"] >= 2 and (contract != "front" or p["features"]["anchor"] >= 2)


def subbits(bits):
    while bits:
        step = bits & -bits
        yield step
        bits ^= step


class Window:
    """Immutable draft through turn 12. Seat F = Cloud9, S = the opponent."""

    def __init__(self, s):
        self.s = s
        if not 12 <= len(s["games"][-1]) <= 20 or s["first"] != "Cloud9":
            raise ValueError("Use a first-selection Cloud9 opening with six picks.")
        self.prefix = s["games"][-1][:12]
        self.taken = set(s["locked"]).union(self.prefix)
        self.ours = picks(self.prefix, "F")
        self.theirs = picks(self.prefix, "S")
        mine = completions(self.ours, s["pools"]["F"], self.taken)
        enemy = completions(self.theirs, s["pools"]["S"], self.taken)
        if len(mine) > 1400 or len(enemy) * len(mine) > 1_500_000:
            raise ValueError("Narrow a role pool to test all four bans.")
        self.assignments = mine
        self.plans = list(
            _plans(self.ours, mine, s["scouts"]["F"]["counts"], s["tags"], s["rejoin"], s["sequential"])
        )
        if not self.plans or not enemy:
            raise ValueError("The first six picks lack a supported finish. Review the player pools.")
        # Equivalence is for the stated target and menu. Champions outside every
        # supported Cloud9 plan and every opposing pair never affect an answer.
        universe = set().union(*enemy, *(p["pair"] for p in self.plans))
        self.names = {1 << i: c for i, c in enumerate(sorted(universe))}
        self.codes = {c: b for b, c in self.names.items()}
        self.neutral = sorted(roster(s["patch"]) - universe - self.taken)
        if len(self.neutral) < 4 or len(universe) > 37:
            raise ValueError("This ban tree is too wide for a live proof. Narrow the player pools.")
        self.enemy = dict(sorted(enemy.items()))
        self.responses = defaultdict(dict)
        for a, b in self.enemy:
            f = features(self.theirs + [a, b], s["tags"])
            self.responses[a][b] = self.responses[b][a] = f
        self.calls = sorted(self.responses)
        self.plan_codes = [sum(self.codes[c] for c in p["pair"]) for p in self.plans]
        n = len(self.names)
        self.width = sum(comb(n, i) for i in range(5))
        if self.width * len(self.plans) * len(self.calls) > 240_000_000:
            raise ValueError("Reduce the number of player approvals to compare all four bans.")
        self.counts = (len(mine), len(enemy))
        self.bans = [sum(xs) for k in range(5) for xs in combinations(self.names, k)]
        assert len(self.bans) == self.width
        self.index = {b: i for i, b in enumerate(self.bans)}
        self.all = (1 << self.width) - 1
        masks = {c: bytearray((self.width + 7) // 8) for c in self.names}
        for i, blocked in enumerate(self.bans):
            for c in subbits(blocked):
                masks[c][i >> 3] |= 1 << (i & 7)
        self.free = {self.names[c]: self.all ^ int.from_bytes(m, "little") for c, m in masks.items()}
        self.alive = 0
        self.needs = {}
        for fourth, pool in self.responses.items():
            present = 0
            for name in pool:
                present |= self.free[name]
            self.needs[fourth] = present & self.free[fourth]
            self.alive |= self.needs[fourth]
        self.levels = []  # Distinct reachable material states after each action.
        self.next = {}
        self.finals = {}
        self.moves = [*self.names, 0]
        for level in range(4):
            self.levels.append([b for b in self.bans if b.bit_count() <= level and self.active(b)])
        for blocked in self.levels[-1]:
            self.next[blocked] = tuple(
                m for m in self.moves if not m & blocked and self.active(blocked | m)
            )
            self.finals[blocked] = sum(1 << self.index[blocked | m] for m in self.next[blocked])
        self.active_first = self.next[0]

    def active(self, blocked):
        return bool(self.alive & (1 << self.index[blocked]))

    def checks(self, plan, fourth, last):
        """Score both the bitset proof and the replay under one consistent rule."""
        if self.judge is not None:
            return self.judge(plan, fourth, last)
        their = self.responses[fourth][last]
        return evaluate(plan["mode"], plan["features"], their, clear=plan["clear"])

    def prepare(self, target=3, contract="jobs", *, judge=None):
        """For each S4 and plan, all ban sets where that plan guarantees target."""
        if type(target) is not int or not 1 <= target <= 5:
            raise ValueError("Choose a target between one and five checks.")
        if contract not in ("jobs", "front", "score"):
            raise ValueError("Choose the core jobs, front line or score-only test.")
        self.contract = contract
        self.judge = judge
        self.target = target
        self.coverage = []
        for plan in self.plans:
            available = self.free[plan["pair"][0]] & self.free[plan["pair"][1]]
            vector = []
            for fourth in self.calls:
                good = bad = 0
                if fourth not in plan["pair"]:
                    for last in self.responses[fourth]:
                        if last in plan["pair"]:
                            continue
                        score = sum(self.checks(plan, fourth, last))
                        if score >= target:
                            good |= self.free[last]
                        else:
                            bad |= self.free[last]
                vector.append(available & self.free[fourth] & good & ~bad)
            self.coverage.append(tuple(vector))
        self.trivial = tuple(self.all ^ self.needs[c] for c in self.calls)
        self.supported = [i for i, row in enumerate(self.coverage) if any(row)]
        self.admitted = [i for i, p in enumerate(self.plans) if meets(p, contract)]
        self.used = [i for i in self.admitted if any(self.coverage[i])]
        self.leaves = [self.success([i]) for i in range(len(self.plans))]

    def contributions(self, menu):
        bits = list(self.trivial)
        for i in menu:
            for j, covered in enumerate(self.coverage[i]):
                bits[j] |= covered
        return bits

    def success(self, menu):
        bits = self.alive
        for row in self.contributions(menu):
            bits &= row
            if not bits:
                break
        return bits

    def can_force(self, won, first):
        """After S13, return one C14 winning every S15 with some C16, or None."""
        for c in self.next[first]:
            both = first | c
            if all(self.finals[both | d] & won for d in self.next[both]):
                return c
        return None

    def winners(self, won):
        return [b for b in self.active_first if self.can_force(won, b) is not None]

    def win(self, won):
        return all(self.can_force(won, b) is not None for b in self.active_first)

    def response(self, menu, blocked, fourth):
        if fourth not in self.needs:
            return []
        bit = 1 << self.index[blocked]
        j = self.calls.index(fourth)
        return [i for i in menu if self.coverage[i][j] & bit]

    def early(self, menu):
        """Force a single fixed plan after both bans, before seeing S4."""
        return reduce(or_, (self.leaves[i] for i in menu), 0)

    def pool(self, menu):
        return reduce(or_, (self.plan_codes[i] for i in menu), 0)

    def passive(self, menu):
        """Admissible terminal sets if C9 never bans its own rehearsed pairs.

        At most two menu champions can disappear to the opponent's bans.
        All other material effects (including removing their last answer)
        are retained. Every such set can be ordered by putting menu champs
        on the opponent's turns and padding with distinct nonmaterial bans.
        """
        one = two = three = 0
        for code in subbits(self.pool(menu)):
            hit = self.all ^ self.free[self.names[code]]
            three |= two & hit
            two |= one & hit
            one |= hit
        return self.alive & ~three

    def pressures(self, menu, won=None):
        """Bad ban sets and exact single bans protecting *all* other choices."""
        if won is None:
            won = self.success(menu)
        possible = self.passive(menu)
        failures = possible & ~won
        fixes = []
        if failures:
            for code, name in self.names.items():
                if code & self.pool(menu) or failures & ~self.free[name]:
                    continue
                # If S13 didn't ban it, can C9 still legally ban it at 14?
                if all(b == code or code in self.next[b] for b in self.active_first):
                    fixes.append(name)
        return failures, fixes

    def insufficient(self, won):
        return [
            self.names.get(first, "Other")
            for first in self.active_first
            if self.can_force(won, first) is None
        ]

    def forcing_bans(self, won, menu):
        """A small certificate against every intervening Cloud9 action.

        If all triples remain admissible, the opponent can force any two
        named bans. If C9 preempts one, use a neutral champion instead.
        Smaller target lists are padded with neutral bans as well.
        """
        if len(self.levels[-1]) != sum(comb(len(self.names), k) for k in range(4)):
            return None
        order = sorted(self.codes, key=lambda c: (-self.s["scouts"]["F"]["counts"][c], c))
        for n in range(3):
            for names in combinations(order, n):
                sets = self.alive
                for c in names:
                    sets &= ~self.free[c]
                if won & sets:
                    continue
                remaining = [i for i in menu if set(names).isdisjoint(self.plans[i]["pair"])]
                steal = next(
                    (
                        c
                        for c in self.calls
                        if c not in names
                        and remaining
                        and all(c in self.plans[i]["pair"] for i in remaining)
                        and not sets & self.free[c] & ~self.needs[c]
                    ),
                    None,
                )
                return dict(bans=names, steal=steal, remaining=len(remaining))
        return None

    def comparison(self):
        """Each row can reoptimize both bans, with the same opponent."""
        report = {}
        for goal, plans in (
            ("river", [i for i in self.used if self.plans[i]["mode"] == "river"]),
            ("side", [i for i in self.used if self.plans[i]["mode"] == "side"]),
            ("fixed", self.used),
            ("react", self.used),
        ):
            won = self.early(plans) if goal == "fixed" else self.success(plans)
            breaks = self.insufficient(won)
            report[goal] = dict(
                plans=len(plans),
                fails=breaks,
                force=not breaks,
                witness=self.forcing_bans(won, plans) if breaks else None,
            )
        return report

    def preference(self, i):
        """Evidence used only to resolve ties between equal-size, safe menus."""
        p = self.plans[i]
        scout = self.s["scouts"]["F"]
        scarce = {(role, c) for role, c in p["mapping"].items() if scout["played"][role][c] < 2}
        prior = sum(all(c in g["picks"] for c in p["pair"]) for g in scout["games"])
        return scarce, prior, p["support"]

    def survivor(self, menu):
        """An inclusion-minimal fallback. Never advertised as smallest."""
        keep = list(menu)
        for i in sorted(menu, key=lambda i: self.preference(i)[1:]):
            sub = [j for j in keep if j != i]
            if self.win(self.success(sub)):
                keep = sub
        return tuple(keep)


class Books:
    """Minimum training sets. All wins use the full game, including on large pools.

    A necessary condition speeds up the large cases. Suppose every pair of
    enemy bans is enforceable. Even if we knew both enemy bans in advance
    and could choose any two additional bans, the surviving sub-menu would
    still need at least one winning terminal set containing that pair.
    A failing optimistic test prunes the menu. It never certifies a win.
    """

    def __init__(self, x):
        self.x = x
        self.opts = tuple(x.used)
        self.force_two = len(x.levels[-1]) == sum(comb(len(x.names), k) for k in range(4))
        self.preferences = {i: x.preference(i) for i in self.opts}
        self.comparisons = x.comparison()
        self.summary = {}
        self.menus = []
        self.minimum = None
        self.lower = 1

    def prepare_attacks(self):
        x = self.x
        codes = [a | b for a, b in combinations(x.names, 2)]
        self.includes = [(x.all ^ x.free[a]) & (x.all ^ x.free[b]) for a, b in combinations(x.codes, 2)]
        self.hit = {
            i: sum(1 << j for j, ban in enumerate(codes) if x.plan_codes[i] & ban) for i in self.opts
        }
        self.omit = {}

    def miss(self, *key):
        if key not in self.omit:
            won = self.x.leaves[key[0]] if len(key) == 1 else self.x.success(key)
            self.omit[key] = sum(
                1 << j for j, required in enumerate(self.includes) if not won & required
            )
        return self.omit[key]

    def skip(self, menu):
        if len(menu) == 3:
            a, b, c = menu
            return (
                self.hit[a] & self.hit[b] & self.miss(c)
                or self.hit[a] & self.hit[c] & self.miss(b)
                or self.hit[b] & self.hit[c] & self.miss(a)
            )
        a, b, c, d = menu
        return (
            self.hit[a] & self.hit[b] & self.miss(c, d)
            or self.hit[a] & self.hit[c] & self.miss(b, d)
            or self.hit[a] & self.hit[d] & self.miss(b, c)
            or self.hit[b] & self.hit[c] & self.miss(a, d)
            or self.hit[b] & self.hit[d] & self.miss(a, c)
            or self.hit[c] & self.hit[d] & self.miss(a, b)
        )

    def rank(self, menu):
        x = self.x
        failures, _ = x.pressures(menu)
        weak = set().union(*(self.preferences[i][0] for i in menu))
        seen = sum(self.preferences[i][1] for i in menu)
        support = sum(self.preferences[i][2] for i in menu)
        return bool(failures), len(weak), -seen, -support, menu

    def solve(self):
        x = self.x
        if not self.comparisons["react"]["force"]:
            return ()
        total = len(self.opts)
        prefilter = self.force_two and total > 18
        if prefilter:
            self.prepare_attacks()
        # Enumerate whole small families to prove mandatory assignments.
        # On larger pools a successful candidate still proves the minimum
        # if every smaller size was exhausted. Never count a partial family.
        for k in range(1, min(4, total) + 1):
            n = comb(total, k)
            if prefilter and k < 3:
                # One enemy ban on each exact pair, padding if needed.
                self.summary[k] = dict(tested=n, possible=n, winners=0)
                self.lower = k + 1
                continue
            if k == 4 and total > 75:
                # A huge four-set space. Start near familiar options.
                order = sorted(
                    self.opts,
                    key=lambda i: (
                        -self.x.leaves[i].bit_count(),
                        -self.preferences[i][1],
                        -self.preferences[i][2],
                    ),
                )
            else:
                order = self.opts
            tested = 0
            limit = 900_000 if prefilter else 35_000
            for subset in combinations(order, k):
                if tested >= limit or len(self.menus) >= 2500:
                    break
                tested += 1
                menu = tuple(sorted(subset))
                if prefilter and self.skip(menu):
                    continue
                if x.win(x.success(menu)):
                    self.menus.append(menu)
                    if total > 30:
                        break
            self.summary[k] = dict(tested=tested, possible=n, winners=len(self.menus))
            if self.menus:
                self.minimum = k
                return min(self.menus, key=self.rank)
            if tested < n:
                break
            self.lower = k + 1
        menu = x.survivor(self.opts)
        if len(menu) == self.lower:
            self.minimum = self.lower
        return menu

    def complete(self):
        if not self.menus:
            return False
        counts = self.summary[self.minimum]
        return counts["tested"] == counts["possible"]

    def common(self):
        """Only claim edges forced across all role mappings, even on ties."""
        if not self.complete():
            return []
        x = self.x
        always = {
            i: set.intersection(*(set(m.items()) for m in x.assignments[x.plans[i]["pair"]]))
            for i in self.opts
        }
        return sorted(set.intersection(*(set().union(*(always[i] for i in m)) for m in self.menus)))
