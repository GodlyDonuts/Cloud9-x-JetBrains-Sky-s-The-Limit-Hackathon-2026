"""The 36 obligations after one *particular* repaired ban history.

An entry is a Cloud9 lineup with a fixed role assignment. It may cover
many fourth picks and either map call. Count every supported fourth once.
"""

from collections import defaultdict
from functools import lru_cache
from itertools import combinations
from math import comb

from .catalog import ROLES
from .clubs import evidence
from .relay import MODES, VARIANTS, exercise
from .relay_graph import OPEN, REPLY

BANS = ("Ambessa", "Poppy", "Kennen", "Xin Zhao")


def coverage(branch, bans):
    removed = branch.mask_of(bans)
    options = branch.fourths(removed)
    cells = tuple((name, mode) for name in options for mode in MODES)
    bits = {k: 1 << i for i, k in enumerate(cells)}
    cover = defaultdict(int)
    for f in options:
        for route, live, lost in branch.answers(removed, f):
            if lost:
                continue
            for seat in route.seats:
                roles = tuple(seat["mapping"][role] for role in ROLES)
                cover[roles] |= bits[(f, route.mode)]
    return cells, dict(sorted(cover.items()))


def ledger(branch, blocked):
    """Compress what can still be rehearsed after the four bans.

    Emit one entry per fixed assignment, not one per favorable last pick.
    Tiers group fourths by the number of credits we can remove before a
    plan fails. River tiers are the minimum number of starters, preserving
    the alternative diver test. Side tiers are the maximum enemy entries.
    A hexadecimal word indexes the fourths, in the returned order.
    """
    fourths = branch.fourths(blocked)
    tiers = defaultdict(lambda: defaultdict(int))
    rows = {}
    for index, fourth in enumerate(fourths):
        for route, live, lost in branch.answers(blocked, fourth):
            if lost:
                continue
            enemies = [
                tools
                for name, tools in branch.lasts[fourth].items()
                if branch.codes[name] & live
            ]
            river = route.mode == "river"
            if river:
                need = max(
                    [2]
                    + [
                        len(enemy["reset"]) + 1
                        for enemy in enemies
                        if len(route.tags["reach"]) <= len(enemy["anchor"])
                    ]
                )
            else:
                need = max(len(enemy["start"]) for enemy in enemies)
            supply = route.tags["start" if river else "reset"]
            for seat in route.seats:
                roles = tuple(seat["mapping"][r] for r in ROLES)
                key = roles, route.mode, seat["solo"], seat["holder"], seat["mover"]
                rows[key] = dict(**seat, credits=supply)
                tiers[key][need] |= 1 << index
    return dict(
        fourths=fourths,
        entries=[
            dict(**rows[k], tiers={n: hex(bits) for n, bits in tiers[k].items()})
            for k in sorted(rows)
        ],
    )


def menus(cells, cover, budget, prefer="side"):
    """Lexicographic trade-off. First cover as many of the 36 calls as possible.

    Ties favor the chosen call, then identical five-player switches, few
    jungle picks, then senior top starts. No outcome labels enter the order.
    """
    if prefer not in MODES or budget not in (1, 2, 3):
        raise ValueError("Choose a map plan and one to three lineups.")
    every = (1 << len(cells)) - 1
    wish = sum(1 << i for i, (f, mode) in enumerate(cells) if mode == prefer)
    doubles = {seat: mask & (mask >> 1) & (every // 3) for seat, mask in cover.items()}
    senior = evidence(True)["Frog"]
    counts = {roles: len(senior.get(roles[0], ())) for roles in cover}
    best = -1
    winners = []
    for picks in combinations(cover, budget):
        hits = 0
        for p in picks:
            hits |= cover[p]
        if hits.bit_count() > best:
            best = hits.bit_count()
            winners = []
        if hits.bit_count() == best:
            winners.append((picks, hits))
    if not winners:
        raise ValueError("Insufficient supported lineups for this budget.")

    def rank(option):
        keys, mask = option
        dual = 0
        for k in keys:
            dual |= doubles[k]
        return (
            (mask & wish).bit_count(),
            dual.bit_count(),
            -len({k[1] for k in keys}),
            sum(counts[k] for k in keys),
        )

    keys, mask = max(winners, key=rank)
    return dict(
        budget=budget,
        prefer=prefer,
        tested=comb(len(cover), budget),
        tied=len(winners),
        covered=best,
        dual=rank((keys, mask))[1],
        remaining=[k for i, k in enumerate(cells) if not mask & (1 << i)],
        cards=[
            dict(
                mapping=dict(zip(ROLES, k)),
                topStarts=counts[k],
                **{
                    m: [
                        f
                        for i, (f, mode) in enumerate(cells)
                        if mode == m and cover[k] & (1 << i)
                    ]
                    for m in MODES
                },
            )
            for k in keys
        ],
    )


@lru_cache(maxsize=1)
def practice():
    branch = exercise(VARIANTS["early"]).branch(OPEN, REPLY)
    cells, cover = coverage(branch, BANS)
    return dict(
        bans=BANS,
        cells=len(cells),
        fourths=branch.fourths(branch.mask_of(BANS)),
        lineups=len(cover),
        menus={m: [menus(cells, cover, k, m) for k in (1, 2, 3)] for m in MODES},
    )
