"""Solve the last ten turns of a mixed-date roster exercise.

One bit per available champion. The last C9 ban is evaluated for every name
in parallel. At the preceding three bans, collapse only names that appear
in no relevant finish. The play-by-play view expands all legal ban names.
"""

from collections import defaultdict
from dataclasses import dataclass, replace
from functools import lru_cache
from itertools import product
from typing import NamedTuple

from .catalog import CHAMPIONS, ROLES, TAGS
from .clubs import pools
from .draft import completions, picks, snapshot, validate
from .lab import DEFAULT
from .patches import roster
from .wave import credit, plans, threats

PATCH = "26.11"
MODES = ("river", "side")
GOALS = ("both", "river", "side", "either", "same", "react")


@dataclass(frozen=True)
class Rules:
    minimum: int = 2
    senior: bool = False
    sequential: bool = True
    shove: bool = True
    zone: bool = True
    xin: bool = False
    poppy: bool = False
    ksante: bool = False
    ambessa: bool = True
    jax: bool = True
    prior: bool = True
    edits: tuple = ()
    strip: tuple = ()
    early: tuple = ()
    archive: bool = False
    mid: str = "Viktor"


ZYRA = ("F", "Jungle", "Zyra", True)
JUNGLE = ("S", "Jungle", "Poppy", True)
TOP = ("S", "Top", "Poppy", True)
FLEX = (ZYRA, JUNGLE, TOP)
GALIO = ("F", "Top", "Galio", True)
TF = ("F", "Mid", "Twisted Fate", True)

CLOCK = Rules(edits=(JUNGLE,), xin=True, poppy=True)
CLOCK_RULES = {
    "pin-ksante": dict(ksante=True),
    "pin-init": dict(ksante=True, strip=(("K'Sante", "reset"),)),
    "pin-top": dict(edits=(JUNGLE, TOP)),
    "pin-both": dict(edits=(JUNGLE, TOP), ksante=True),
    "pin-shove": dict(shove=False),
    "pin-zone": dict(zone=False),
    "pin-split": dict(sequential=False),
    "pin-senior": dict(senior=True),
    "pin-no-poppy": dict(edits=()),
}


# The Annie exercise has the same two Poppy roles as pin-both. Vary
# the two Liquid jungle permissions, the senior filter, K'Sante's start
# credit and the Blaber Lillia exception. Match credits on both teams.
def fifth_rules(bits):
    if type(bits) is not int or bits not in range(32):
        raise ValueError("Choose a defined Annie roster assumption.")
    edits = [JUNGLE, TOP]
    for flag, name in ((1, "Skarner"), (2, "Nidalee")):
        if bits & flag:
            edits.append(("S", "Jungle", name, True))
    if bits & 16:
        edits.append(("F", "Jungle", "Lillia", True))
    return replace(
        CLOCK, edits=tuple(edits), senior=bool(bits & 4), ksante=not bits & 8
    )


VARIANTS = {
    "full": Rules(),
    "senior": Rules(senior=True),
    "three": Rules(minimum=3),
    "one": Rules(minimum=1),
    "split": Rules(sequential=False),
    "shove": Rules(shove=False),
    "zone": Rules(zone=False),
    "xin": Rules(xin=True),
    "ambessa": Rules(ambessa=False),
    "jax": Rules(jax=False),
    "neither": Rules(ambessa=False, jax=False),
    "fresh": Rules(prior=False),
    "zyra": Rules(edits=(ZYRA,)),
    "jungle": Rules(edits=(ZYRA, JUNGLE)),
    "top": Rules(edits=(ZYRA, TOP)),
    "flex": Rules(edits=FLEX),
    "galio": Rules(edits=(*FLEX, GALIO)),
    "ivern": Rules(edits=(("F", "Jungle", "Ivern", True),)),
    "maokai": Rules(edits=(("F", "Jungle", "Maokai", True),)),
    "kennen": Rules(senior=True, edits=(("F", "Top", "Kennen", True),)),
    "roots": Rules(edits=(ZYRA,), strip=(("Zyra", "reset"),)),
    "zyra-xin": Rules(edits=(ZYRA,), xin=True),
    "zyra-shove": Rules(edits=(ZYRA,), shove=False),
    "zyra-split": Rules(edits=(ZYRA,), sequential=False),
    "zyra-senior": Rules(edits=(ZYRA,), senior=True),
    "duo-anchor": Rules(edits=(*FLEX, GALIO), strip=(("Poppy", "anchor"),)),
    "tf": Rules(edits=(TF,)),
    "tf-zyra": Rules(edits=(TF, ZYRA)),
    "archive": Rules(archive=True),
    "signal": Rules(edits=(JUNGLE,), xin=True),
    "pin": CLOCK,
    **{f"fifth-{bits}": fifth_rules(bits) for bits in range(32)},
    **{k: replace(CLOCK, **v) for k, v in CLOCK_RULES.items()},
    "early": Rules(edits=FLEX, early=(4, "Maokai")),
    "early-gragas": Rules(edits=FLEX, early=(4, "Gragas")),
    "early-ksante": Rules(edits=FLEX, early=(4, "K'Sante")),
}


def traits(rules):
    tags = {n: set(jobs) for n, jobs in TAGS.items()}
    for name, included in (
        ("Ambessa", rules.ambessa),
        ("Jax", rules.jax),
        ("Xin Zhao", rules.xin),
        ("Poppy", rules.poppy),
        ("K'Sante", rules.ksante),
    ):
        if included:
            tags[name].add("start")
    if not rules.shove:
        tags["Taliyah"].discard("reset")
    if not rules.zone:
        tags["Taliyah"].discard("zone")
    for name, tag in rules.strip:
        tags[name].remove(tag)
    return {n: sorted(jobs) for n, jobs in tags.items()}


class Exercise:
    """Assign from the new players' own recorded role starts at earlier clubs."""

    def __init__(self, rules=Rules()):
        games = snapshot(DEFAULT)
        self.prefix = games[-1][:10]
        if rules.early:
            slot, champion = rules.early
            if slot not in (0, 2, 4) or champion not in roster(PATCH):
                raise ValueError("Only edit an early Cloud9 ban.")
            self.prefix[slot] = champion
        self.prefix[8] = rules.mid
        self.previous = games[:-1] if rules.prior else []
        self.locked = validate(self.previous + [self.prefix])
        self.free = sorted(roster(PATCH) - self.locked - set(self.prefix))
        self.codes = {n: 1 << i for i, n in enumerate(self.free)}
        self.rules = rules
        self.pools = pools(rules.minimum, rules.senior)
        self.edits = rules.edits
        if rules.archive:
            from .clubs import historical_edits

            self.edits = historical_edits(self.free, rules.minimum) + self.edits
        for seat, role, name, include in self.edits:
            if (
                seat not in ("F", "S")
                or role not in ROLES
                or name not in self.codes
                or type(include) is not bool
            ):
                raise ValueError("Edit an available champion in one player's role.")
            allowed = set(self.pools[seat][role])
            (allowed.add if include else allowed.discard)(name)
            self.pools[seat][role] = sorted(allowed)
        if rules.mid not in self.pools["S"]["Mid"] or rules.mid not in roster(PATCH):
            raise ValueError("Choose a recorded middle pick available at turn nine.")
        self.tags = traits(rules)
        self.state = dict(tags=self.tags, sequential=rules.sequential)
        self.picks = {seat: picks(self.prefix, seat) for seat in ("F", "S")}
        blocked = set(CHAMPIONS) - set(self.free)
        self.openers, self.replies = (
            {
                c: ways
                for c in self.free
                if (
                    ways := completions(
                        self.picks[seat] + [c], self.pools[seat], blocked | {c}
                    )
                )
            }
            for seat in ("F", "S")
        )
        self.routes = {
            c: plans(ways, self.state, self.codes) for c, ways in self.openers.items()
        }
        self.enemy = {}
        for c, ways in self.replies.items():
            options = defaultdict(dict)
            for a, b in sorted(ways):
                group = self.picks["S"] + [c, a, b]
                supply = {
                    job: credit(group, self.tags, job)
                    for job in ("start", "reset", "anchor", "side")
                }
                options[a][b] = options[b][a] = supply
            self.enemy[c] = dict(options)

    def thirds(self, opener):
        if opener not in self.openers:
            raise ValueError("Choose a Cloud9 third with a role-complete finish.")
        return [
            n
            for n, ways in self.replies.items()
            if n != opener and any(opener not in pair for pair in ways)
        ]

    def branch(self, opener="Taliyah", third="Xin Zhao"):
        return Branch(self, opener, third)


@lru_cache(maxsize=6)
def exercise(rules=Rules()):
    return Exercise(rules)


class Candidate(NamedTuple):
    """If the pair is taken, some last must remain and every loss must be banned."""

    pair: int
    possible: int
    losses: int


class Matchup(NamedTuple):
    route: object
    possible: int
    losses: int


def _compact(candidates):
    # Five independent refutations cannot be erased by four single bans.
    return tuple(
        sorted(
            {x for x in candidates if x.losses.bit_count() <= 4},
            key=lambda x: (x.losses.bit_count(), x),
        )
    )


def alternatives(rows):
    """Fix champions and roles. Test when the map call must become final."""
    river, side = (defaultdict(set), defaultdict(set))
    for r, live, lost in rows:
        bucket = river if r.mode == "river" else side
        bucket[r.denied].add(Candidate(r.denied, live, lost))
    rivers = _compact(x for group in river.values() for x in group)
    sides = _compact(x for group in side.values() for x in group)
    # An even more demanding control lets the same two champions carry
    # both plans. Require identical role assignments across the two routes.
    jobs = defaultdict(lambda: defaultdict(set))
    for r, live, lost in rows:
        for seat in r.seats:
            mapping = tuple(seat["mapping"][i] for i in ROLES)
            jobs[mapping][r.mode].add(Candidate(r.denied, live, lost))
    same = _compact(
        Candidate(a.pair, a.possible, a.losses | b.losses)
        for modes in jobs.values()
        for a, b in product(modes["river"], modes["side"])
    )
    either = _compact((*rivers, *sides))
    # A policy can also wait to call until the last champion is public.
    # Use raw routes. Two individually hopeless plans (more than four
    # losses) might have disjoint vulnerabilities. Matching the full role
    # vector ensures both see exactly the same set of legal last picks.
    responses = (
        Candidate(a.pair, a.possible, a.losses & b.losses)
        for modes in jobs.values()
        for a, b in product(modes["river"], modes["side"])
    )
    react = _compact((*either, *responses))
    by_pair = defaultdict(list)
    for answer in either:
        by_pair[answer.pair].append(answer)
    return {
        "river": rivers,
        "side": sides,
        "same": same,
        "either": either,
        "react": react,
        "pairs": tuple(tuple(group) for group in by_pair.values()),
    }


def covered(candidates, blocked, wanted):
    """Return the subset of fourth bans that admit at least one answer."""
    found = 0
    for pair, possible, losses in candidates:
        if pair & blocked:
            continue
        need = losses & ~blocked
        if need.bit_count() > 1:
            continue
        live = possible & ~blocked
        if not live:
            continue
        bans = wanted & ~pair
        if need:
            bans &= need
        if live.bit_count() == 1:
            bans &= ~live
        found |= bans
        if found == wanted:
            break
    return found


def two_pairs(groups, blocked, wanted):
    """When each mode works, two distinct pairs suffice for a matching."""
    once = twice = 0
    for candidates in groups:
        viable = covered(candidates, blocked, wanted & ~twice)
        twice |= once & viable
        once |= viable
        if twice == wanted:
            break
    return twice


class Branch:
    """Fix turns 11 and 12. Compute legal strategies for the next eight."""

    def __init__(self, study, opener, third):
        if third not in study.thirds(opener):
            raise ValueError("Choose a supported Liquid third still available.")
        self.study = study
        self.opener, self.third = opener, third
        self.codes = study.codes
        self.free = [n for n in self.codes if n not in (opener, third)]
        self.mask = sum(self.codes[n] for n in self.free)
        self.routes = [r for r in study.routes[opener] if third not in r.pair]
        self.lasts = {}
        self.matchups = {}
        self.obligations = []
        relevant = 0
        for fourth, enemies in sorted(study.enemy[third].items()):
            if fourth == opener:
                continue
            choices = {n: e for n, e in enemies.items() if n != opener}
            lasts = sum(self.codes[n] for n in choices)
            if not lasts:
                continue
            self.lasts[fourth] = choices
            f = self.codes[fourth]
            relevant |= f | lasts
            rows = []
            for route in self.routes:
                live = lasts & ~route.denied
                if route.denied & f or not live:
                    continue
                lost = sum(
                    self.codes[n]
                    for n, enemy in choices.items()
                    if self.codes[n] & live and threats(route, enemy, False)
                )
                rows.append(Matchup(route, live, lost))
                if lost.bit_count() <= 4:
                    relevant |= route.denied
            self.matchups[fourth] = rows
            groups = alternatives(rows)
            for candidate in groups["react"]:
                relevant |= candidate.pair
            self.obligations.append((f, lasts, groups))
        self.relevant = relevant
        self.neutrals = [n for n in self.free if not self.codes[n] & relevant]
        self.priority = {}
        for goal in GOALS:

            def constraint(row):
                groups = row[2]
                if goal == "both":
                    return min(len(groups["river"]), len(groups["side"]))
                return len(groups[goal])

            self.priority[goal] = sorted(self.obligations, key=constraint)

    def names(self, mask):
        return [name for name in self.free if self.codes[name] & mask]

    def mask_of(self, bans):
        if (
            not isinstance(bans, (list, tuple))
            or len(bans) > 4
            or any(n not in self.free for n in bans)
            or len(set(bans)) != len(bans)
        ):
            raise ValueError("Choose up to four distinct bans available after turn 12.")
        return sum(self.codes[n] for n in bans)

    def final(self, blocked, goal):
        """One bit per possible C9 last ban. Intersect tests across TL fourths."""
        allowed = self.mask & ~blocked
        result = allowed
        active = 0
        for fourth, lasts, groups in self.priority[goal]:
            if fourth & blocked:
                continue
            left = lasts & ~blocked
            if not left:
                continue
            # A fourth with no remaining last is no longer an obligation.
            live = allowed & ~fourth
            if left.bit_count() == 1:
                live &= ~left
            active |= live
            test = result & live
            if not test:
                continue
            if goal == "both":
                works = covered(groups["side"], blocked, test)
                if works:
                    works = covered(groups["river"], blocked, works)
                if works:
                    works = two_pairs(groups["pairs"], blocked, works)
            else:
                works = covered(groups[goal], blocked, test)
            result &= ~test | works
            if not result:
                return 0
        # Exhausting the opponent's measured pool cannot produce a win.
        return result & active

    def policy(self, goal="both"):
        if goal not in GOALS:
            raise ValueError("Unknown plan requirement.")
        return Policy(self, goal)

    def guarantees(self):
        # Logical implications save full searches without comparing scores.
        both = self.policy().holds()
        river = both or self.policy("river").holds()
        side = both or self.policy("side").holds()
        either = river or side or self.policy("either").holds()
        return dict(
            both=both,
            river=river,
            side=side,
            either=either,
            react=either or self.policy("react").holds(),
            same=river and side and self.policy("same").holds(),
        )

    def fourths(self, blocked):
        return [
            n
            for n, ends in self.lasts.items()
            if not self.codes[n] & blocked
            and any(not self.codes[last] & blocked for last in ends)
        ]

    def answers(self, blocked, fourth):
        """All structurally feasible replies, including those that fail."""
        return [
            Matchup(r, live & ~blocked, lost & ~blocked)
            for r, live, lost in self.matchups[fourth]
            if live & ~blocked and not r.denied & blocked
        ]


class Policy:
    """A ban can depend on previous actions and never on a later choice."""

    def __init__(self, branch, goal):
        self.branch = branch
        self.goal = goal
        self.cache = {}
        # A name outside all endings that could work is equivalent to any
        # other such name. Use a fresh one on each move, never a pass.
        self.reps = [branch.codes[n] for n in branch.names(branch.relevant)]
        self.blanks = [branch.codes[n] for n in branch.neutrals]

    def choices(self, blocked):
        used = (blocked & ~self.branch.relevant).bit_count()
        if used < len(self.blanks):
            yield self.blanks[used]
        yield from (code for code in self.reps if not code & blocked)

    def solve(self, blocked):
        if blocked in self.cache:
            return self.cache[blocked]
        turn = blocked.bit_count()
        if turn == 3:
            ok = bool(self.branch.final(blocked, self.goal))
        else:
            choose = any if turn == 1 else all
            ok = choose(self.solve(blocked | bit) for bit in self.choices(blocked))
        self.cache[blocked] = ok
        return ok

    def reduced(self, mask):
        kept = mask & self.branch.relevant
        return kept | sum(self.blanks[: (mask ^ kept).bit_count()])

    def holds(self):
        return self.solve(0)

    def options(self, bans):
        """Return every next ban preserving the goal under optimal later play."""
        blocked = self.branch.mask_of(bans)
        if len(bans) >= 4:
            raise ValueError("The four bans are already set.")
        if len(bans) == 3:
            return self.branch.names(self.branch.final(blocked, self.goal))
        return [
            n
            for n in self.branch.free
            if not self.branch.codes[n] & blocked
            and self.solve(self.reduced(blocked | self.branch.codes[n]))
        ]
