"""Search next game's first rotation over every role-complete finish of this game.

The bound concerns the tested team's role pool in isolation. A concrete witness
also gives the attacking team a role-complete lineup under the six example bans.
"""

from collections import Counter
from functools import lru_cache
from itertools import combinations

from .catalog import CHAMPIONS, ROLES
from .draft import ARCHIVE, PICKS, SEATS, completions, picks, validate
from .lab import context

BIT = {c: 1 << i for i, c in enumerate(CHAMPIONS)}
GROUPS = [roles for k in range(1, 6) for roles in combinations(ROLES, k)]


def bits(names):
    return sum(BIT[c] for c in set(names))


def names(mask):
    return sorted(c for c, bit in BIT.items() if bit & mask)


def live_branches(state):
    """Retain each ordered *team* assignment. Ignore order inside each closing pair."""
    game = state["games"][-1]
    if len(game) == 20:
        return [(bits(game[16:]), tuple(game[16:]))]
    denied = set(state["locked"]).union(game)
    us_first = state["first"] == "Cloud9"
    f, s = ("F", "S") if us_first else ("S", "F")
    a, b = [
        completions(picks(game, seat), state["pools"][team], denied)
        for seat, team in [("F", f), ("S", s)]
    ]
    if len(a) * len(b) > 120_000:
        raise ValueError("Narrow these custom pools to compare future games.")
    right = [(bits(pair), pair) for pair in sorted(b)]
    return [
        (mask | other, (u, *ours, v))
        for ours in sorted(a)
        for mask in [bits(ours)]
        for other, (u, v) in right
        if not mask & other
    ]


def unions(pool):
    return {group: bits(c for role in group for c in pool[role]) for group in GROUPS}


def hall_margin(cuts, remove):
    """Minimum arbitrary champion losses that stop this team filling five roles.

    The canonical witness prefers the smallest group, then role order.
    A zero means the role pool was already short before a new ban.
    """
    return min(
        (max(0, (mask & ~remove).bit_count() - len(group) + 1), i)
        for i, (group, mask) in enumerate(cuts.items())
    )


def evaluate_branches(pool, locks, branches):
    cuts = unions(pool)
    # Four unplayed champions can move a constraint by at most four.
    raw = {roles: (mask & ~locks).bit_count() - len(roles) + 1 for roles, mask in cuts.items()}
    bound = min(raw.values())
    cuts = {r: m for r, m in cuts.items() if raw[r] <= max(bound + 4, 4)}
    rows = []
    for mask, ending in branches:
        k, i = hall_margin(cuts, locks | mask)
        rows.append((k, i, mask, ending))
    low, index, mask, ending = min(rows, key=lambda x: (x[0], x[1], x[3]))
    roles = list(cuts)[index]
    declared = cuts[roles]
    remaining = declared & ~(locks | mask)
    # A public-prefix certificate is stronger than one failing scenario.
    fixed = all(declared & ~(locks | excluded) == remaining for excluded, _ in branches)
    high = max(k for k, *_ in rows)
    return dict(
        low=low,
        high=high,
        counts=sorted(Counter(k for k, *_ in rows).items()),
        roles=roles,
        remaining=names(remaining),
        fixed=fixed,
        ending=ending,
        original=names(declared),
        retired=names(declared & (locks | mask)),
    )


def _candidate_list(state, seat, locks, veto):
    scout = state["scouts"][seat]
    available = {}
    for role in ROLES:
        for champion, n in sorted(scout["played"][role].items()):
            if (
                BIT[champion] & locks
                or champion in state["pools"][seat][role]
                or veto.get(role, {}).get(champion) is False
            ):
                continue
            game = next(
                g
                for g in reversed(scout["games"])
                if list(g.get("players", {}).get(role, [])[:2]) == [scout["lineup"][role], champion]
            )
            available[role, champion] = dict(
                role=role,
                champion=champion,
                player=scout["lineup"][role],
                n=n,
                at=game["at"],
                game=game["game"],
                vs=game["vs"],
            )
    return available


def repairs(pool, locks, branches, available, limit, cap=4):
    """Witness-guided search for the smallest set of prior player-role additions.

    A violating group and completion need a new neighbor outside their remaining
    champion set. Every successful superset must add such an edge. Branch only
    on those edges and check *all* role groups again after each edit.
    """
    cuts = unions(pool)
    patterns = sorted({mask for mask, _ in branches})
    budget = 20000

    @lru_cache(maxsize=None)
    def worst(union):
        live = union & ~locks
        k, chosen = max(((live & mask).bit_count(), mask) for mask in patterns)
        return live.bit_count() - k, chosen

    def failure(edges):
        bad = []
        for group, base in cuts.items():
            union = base | bits(c for r, c in edges if r in group)
            if (union & ~locks).bit_count() - 4 >= len(group) + limit:
                continue
            number, ending = worst(union)
            missing = len(group) + limit - number
            if missing > 0:
                options = [
                    edge
                    for edge in available
                    if edge[0] in group and not BIT[edge[1]] & (locks | union | ending)
                ]
                bad.append((missing, options))
        return max(bad, key=lambda x: (x[0], -len(x[1]))) if bad else None

    seen = set()
    solutions = set()
    best = cap + 1

    def visit(edges):
        nonlocal best
        if len(seen) >= budget or edges in seen or len(edges) > min(best, cap):
            return
        seen.add(edges)
        problem = failure(edges)
        if not problem:
            if len(edges) < best:
                solutions.clear()
                best = len(edges)
            solutions.add(tuple(sorted(edges)))
            return
        needed, options = problem
        if len(edges) + needed <= min(best, cap):
            for move in options:
                visit(edges | {move})

    visit(frozenset())
    if len(seen) >= budget:
        return dict(exhausted=True, cap=cap, count=None, minimum=None, options=[])

    def order(edges):
        return -sum(available[e]["n"] for e in edges), edges

    picks = sorted(solutions, key=order)
    return dict(
        exhausted=False,
        cap=cap,
        count=len(picks),
        minimum=best if picks else None,
        options=[[available[e] for e in row] for row in picks[:12]],
    )


def _field(pool, unavailable, forced=None):
    """Find a five, optionally with a particular champion as first pick."""
    choices = {role: sorted(set(pool[role]) - unavailable) for role in ROLES}
    if forced and not any(forced in cs for cs in choices.values()):
        return None

    def extend(chosen):
        if len(chosen) == 5:
            return chosen
        free = {
            r: [c for c in cs if c not in chosen.values()]
            for r, cs in choices.items()
            if r not in chosen
        }
        r = min(free, key=lambda role: len(free[role]))
        for c in free[r]:
            witness = extend({**chosen, r: c})
            if witness:
                return witness
        return None

    if not forced:
        return extend({})
    return next((w for r in ROLES if forced in choices[r] and (w := extend({r: forced}))), None)


def _neutral_bans(state):
    # Prefer frequent recorded ordinary bans from the *earlier* admitted series.
    past = {g["series"] for s in state["scouts"].values() for g in s["games"]}
    counts = Counter(
        c for g in ARCHIVE if g["series"] in past for i, c in enumerate(g["actions"]) if i not in PICKS
    )
    return sorted(counts, key=lambda c: (-counts[c], c))


def _attack(state, seat, first, analysis, only=None):
    """Construct a lawful new first rotation for the worst current completion.

    Hold the victim's example bans outside the tested pool. Allow the attacking
    side to take one critical champion only when it owns first selection.
    """
    if not analysis["low"] or analysis["low"] > 3 + first:
        return None
    prefix = state["games"][-1][:16]
    game = prefix + list(analysis["ending"])
    retired = set(state["locked"]).union(picks(game))
    other = "S" if seat == "F" else "F"
    attacking = state["pools"][other]
    defending = state["pools"][seat]
    live = set(c for group in defending.values() for c in group) - retired
    fillers = _neutral_bans(state)
    groups = unions(defending)
    k = analysis["low"]
    cuts = []
    for roles, mask in groups.items():
        if only and roles != (only,):
            continue
        group = names(mask & ~bits(retired))
        if len(group) - len(roles) + 1 == k:
            cuts.extend((roles, row) for row in combinations(group, k))
    for take in [True, False] if first else [False]:
        if k - int(take) > 3:
            continue
        for roles, row in cuts:
            for picked in row if take else [None]:
                bans = [c for c in row if c != picked]
                squad = _field(attacking, retired.union(bans), picked)
                if not squad:
                    continue
                filler = [c for c in fillers if c not in retired | live | set(squad.values())]
                if len(filler) < 6 - len(bans):
                    continue
                tail = iter(filler)
                opposing = iter(bans)
                actions = [next(opposing, None) if (s == "F") == first else None for s in SEATS[:6]]
                actions = [c or next(tail) for c in actions]
                if picked:
                    actions.append(picked)
                validate(state["games"][:-1] + [game, actions])
                if _field(defending, retired.union(actions)):
                    raise ArithmeticError("Invalid role shortage witness")
                return dict(
                    current=game,
                    next=actions,
                    first=state["scouts"][other if first else seat]["team"],
                    picks=picked,
                    bans=bans,
                    lineup=squad,
                    roles=roles,
                    remaining=names(groups[roles] & ~bits(retired)),
                )
    return None


def _role_certificates(state, seat, first, branches, locks, available, limit):
    """Independent lower bounds from single-role losses with real ban sequences.

    If a role ever has n champions and faces k arbitrary losses, k+1-n more
    distinct approvals are necessary in that role for the unrestricted test.
    To check necessity against playable actions, try every subset of *one less*
    approval at this completion. For each, require a concrete attacking lineup.
    By monotonicity the witness also works against every contained subset.
    """
    from math import comb

    rows = []
    total = 0
    pool = state["pools"][seat]
    for role in ROLES:
        declared = bits(pool[role]) & ~locks
        worst, example = min(((declared & ~mask).bit_count(), ending) for mask, ending in branches)
        best = max((declared & ~mask).bit_count() for mask, _ in branches)
        need = max(0, limit + 1 - worst)
        candidates = [c for r, c in available if r == role]
        confirmed = False
        witnesses = []
        if need and len(candidates) >= need and comb(len(candidates), need - 1) <= 60:
            confirmed = True
            for extra in combinations(candidates, need - 1):
                augmented = {**pool, role: pool[role] + list(extra)}
                edited = {**state, "pools": {**state["pools"], seat: augmented}}
                n = (bits(augmented[role]) & ~(bits(example) | locks)).bit_count()
                w = _attack(edited, seat, first, dict(low=n, ending=example), only=role)
                if n and not w:
                    confirmed = False
                    break
                witnesses.append(dict(add=extra, attack=w))
        if confirmed:
            total += need
        rows.append(
            dict(
                role=role,
                min=worst,
                max=best,
                need=need,
                ending=example,
                verified=confirmed,
                witnesses=witnesses if confirmed else [],
            )
        )
    return rows, total


def continuity(config):
    state = context(config)
    seat = config.get("targetSeat", "F")
    if seat not in ("F", "S"):
        raise ValueError("Choose a team to stress.")
    first = config.get("attackerFirst", True)
    if type(first) is not bool:
        raise ValueError("Choose a first selection.")
    games = state["games"]
    if len(games) == 5 or len(games[-1]) not in (16, 20):
        raise ValueError("Use turn 17 or a completed draft before the last possible game.")
    branches = live_branches(state)
    if not branches:
        return {
            "reason": "No compatible pair of role-complete finishes. Review the current pools first."
        }
    total = len(branches)
    route = config.get("scope", "all")
    pair = None
    if route != "all":
        if route not in ("river", "side") or len(games[-1]) != 16 or state["first"] != "Cloud9":
            raise ValueError("Choose a shown first-selection finish.")
        from .lab import decision

        plans = decision(config)["result"].get("plans", [])
        pair = next((p["pair"] for p in plans if p["mode"] == route), None)
        if pair is None:
            raise ValueError("This route is unavailable.")
        branches = [(m, t) for m, t in branches if t[1:3] == pair]
        if not branches:
            return {"reason": "No compatible finish alongside this route."}
    locks = bits([*state["locked"], *picks(games[-1][:16])])
    pool = state["pools"][seat]
    report = evaluate_branches(pool, locks, branches)
    report["spent"] = [
        sorted(set(report["original"]).intersection(picks(g)))
        for g in games[:-1] + [games[-1][:16] + list(report["ending"])]
    ]
    report["attack"] = _attack(state, seat, first, report)
    report.update(
        targetSeat=seat,
        attackerFirst=first,
        branches=len(branches),
        allBranches=total,
        scope=route,
        pair=pair,
        budget=3 + int(first),
    )
    available = _candidate_list(state, seat, locks, config.get("edits", {}).get(seat, {}))
    report["rolesTested"], report["legalLower"] = _role_certificates(
        state, seat, first, branches, locks, available, report["budget"]
    )
    if report["low"] <= report["budget"]:
        report["repair"] = repairs(pool, locks, branches, available, report["budget"])
    return report
