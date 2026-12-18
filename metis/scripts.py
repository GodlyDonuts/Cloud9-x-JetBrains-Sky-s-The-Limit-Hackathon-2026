"""Can Liquid write down picks 17 and 20 before seeing Cloud9's pair?

A stricter, exploratory test on June's selected opening. No role-legal
Cloud9 pair may steal the scripted closer, even a pair that fails both map
jobs. A positive test is a denial under the declared assumptions only.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from functools import lru_cache, reduce
from itertools import combinations, product
from operator import or_
import json

from .draft import validate
from .patches import roster
from .wave import COMBINED, DEFAULT, OTHER, load, threats

FIRST = "Annie"
VARIANTS = (
    "default",
    "sequential",
    "yunara_clear",
    "ambessa_start",
    "jax_start",
    "both_top_starts",
    *COMBINED,
)


def union(items):
    return reduce(or_, items, 0)


def minimum(coverage, prior):
    """Exact set cover on ban effects. No padding by repeated masks.

    All scripts with a shared coverage mask are mutually interchangeable
    for cardinality. Keep them for the novelty and champion-count ties.
    The search is scoped to the small June table, never a user-built universe.
    """

    groups = defaultdict(list)
    for script, mask in sorted(coverage.items()):
        if mask:
            groups[mask].append(script)
    target = union(groups)
    if not target:
        return (), 0, 0, 0

    def costs(book):
        fresh = {tuple(sorted(pair)) for pair in book if not prior[pair]}
        return len(fresh), len(set().union(*book))

    for length in range(1, len(groups) + 1):
        winners = [
            tuple(sorted(book))
            for masks in combinations(groups, length)
            if union(masks) == target
            for book in product(*(groups[mask] for mask in masks))
        ]
        if winners:
            best = min(winners, key=lambda book: (*costs(book), book))
            return (
                best,
                len(winners),
                min(costs(b)[0] for b in winners),
                min(costs(b)[1] for b in winners),
            )
    raise AssertionError("A union of finite masks must have a cover.")


def observations(x, fourth, last):
    """A team co-start accepts either order. No inference about player readiness."""
    return [
        dict(
            at=g["at"],
            vs=g["vs"],
            game=g["game"],
            seat=g["seat"],
            positions=[g["picks"].index(c) + 1 for c in (fourth, last)],
        )
        for g in x.s["scouts"]["S"]["games"]
        if fourth in g["picks"] and last in g["picks"]
    ]


def _matrix(x, bans):
    # Intersect the sets of legal defeating last picks BEFORE selecting the
    # terminal. A different defeating last for each C9 answer is insufficient.
    coverage = defaultdict(int)
    fixed = {}
    for j, ban in enumerate(bans):
        blocked = x.codes[FIRST] | x.codes[ban]
        valid = []
        for fourth in sorted(x.matrix[FIRST][ban]):
            # An empty fourth-pick response in the wave study is necessary.
            available = x.partners[fourth] & ~blocked
            used = blocked | x.codes[fourth]
            pairs = [
                x.codes[a] | x.codes[b]
                for a, b in x.us
                if not used & (x.codes[a] | x.codes[b])
            ]
            if not pairs:
                continue
            available &= ~union(pairs)
            for _, denied, _, bad in x.routes[fourth]:
                if not denied & blocked:
                    available &= bad
            for last in x.decode(available):
                valid.append((fourth, last))
                coverage[fourth, last] |= 1 << j
        fixed[ban] = valid
    return dict(coverage), fixed


def counts(x, ban, fourth, last, expand=False):
    """Independent test of a single proposed script using concrete lines."""
    actual = x.neutral[1] if ban == OTHER else ban
    pool = x.s["pools"]
    roles = x.them[tuple(sorted((fourth, last)))][0]
    enemy = x.enemy[fourth, last]
    blocked = {FIRST, actual, fourth}
    candidates = {p: [] for p in x.us if blocked.isdisjoint(p)}
    for plan in x.menu:
        if plan.pair in candidates:
            candidates[plan.pair].append(plan)
    rows = []
    for pair, plans in sorted(candidates.items()):
        stolen = last in pair
        passing = not stolen and any(not threats(p, enemy, False) for p in plans)
        if not stolen and expand:
            actions = [*x.prefix, FIRST, actual, fourth, *pair, last]
            validate(x.s["games"][:-1] + [actions])
        row = dict(pair=pair, qualified=bool(plans), stolen=stolen, passes=passing)
        if expand:
            best = max(
                plans,
                key=lambda p: (not threats(p, enemy, False), len(p.tags["reset"])),
                default=None,
            )
            row.update(
                roles=(best.seats[0]["mapping"] if best else x.us[pair][0]),
                tools=best.tags if best else {},
                mode=best.mode if best else None,
                failures=threats(best, enemy, False) if best and not stolen else [],
            )
        rows.append(row)
    stats = {
        field: sum(row[field] for row in rows)
        for field in ("qualified", "passes", "stolen")
    }
    stats.update(roles=len(rows), fourth=fourth, last=last, ban=ban)
    stats["fixed"] = bool(rows) and not stats["passes"] and not stats["stolen"]
    if expand:
        stats.update(
            teams=x.s["scouts"]["S"]["team"],
            actual=actual,
            rows=rows,
            enemy=roles,
            tools=enemy,
            prior=observations(x, fourth, last),
            possible=any(last in champs for champs in pool["F"].values()),
        )
    return stats


@lru_cache(maxsize=len(VARIANTS))
def study(variant):
    x = load(DEFAULT, variant)
    bans = sorted(x.matrix[FIRST])
    free = roster(x.s["patch"]) - x.locked - {FIRST}
    if not free - set(x.names) or not free.issuperset(set(bans) - {OTHER}):
        raise ValueError("This proof requires the June patch roster.")
    weight = {b: 1 if b != OTHER else len(free - set(x.names)) for b in bans}
    if sum(weight.values()) != len(free):
        raise ValueError("The ban effects must partition all legal bans.")
    mask, fixed = _matrix(x, bans)
    prior = {k: observations(x, *k) for k in mask}
    best, solutions, new, names = minimum(mask, prior)
    # Make the main response the broadest covering line. For each exception
    # retain its exact precommitted order and certify a representative.
    book = sorted(best, key=lambda pair: (-mask[pair].bit_count(), pair))

    def details(script):
        fourth, last = script
        effective = [b for b in bans if script in fixed[b]]
        return dict(
            fourth=fourth,
            last=last,
            prior=prior[script],
            effects=len(effective),
            bans=sum(weight[b] for b in effective),
        )

    rows = []
    for ban in bans:
        choice = next((s for s in book if s in fixed[ban]), None)
        outcomes = sorted(
            fixed[ban], key=lambda pair: (pair != choice, not prior[pair], pair)
        )
        proposed = counts(x, ban, *choice) if choice else None
        if proposed and not proposed["fixed"]:
            raise AssertionError("A chosen response loses on direct replay.")
        rows.append(
            dict(
                ban=ban,
                size=weight[ban],
                order=proposed,
                options=[details(o) for o in outcomes],
                adaptive=sorted(x.matrix[FIRST][ban]),
            )
        )

    def count(pred):
        yes = [row for row in rows if pred(row)]
        return dict(effects=len(yes), bans=sum(r["size"] for r in yes))

    return dict(
        id=DEFAULT,
        variant=variant,
        first=FIRST,
        patch=x.s["patch"],
        games=len(x.s["scouts"]["S"]["games"]),
        bans=len(free),
        effects=len(bans),
        candidates=len(x.enemy),
        active=len(mask),
        solutions=solutions,
        fewestNew=new,
        fewestNames=names,
        covered=count(lambda row: row["options"]),
        adaptive=count(lambda row: row["adaptive"]),
        familiar=count(lambda row: any(a["prior"] for a in row["options"])),
        book=[details(p) for p in book],
        rows=rows,
    )


def api(body):
    variant = body.get("variant")
    if variant not in VARIANTS:
        raise ValueError("Choose a wave and engage assumption.")
    table = study(variant)
    ban = body.get("second")
    fourth = body.get("fourth")
    last = body.get("last")
    if ban is None:
        if fourth is not None or last is not None:
            raise ValueError("Set the final Cloud9 ban before testing a pair.")
        return table
    row = next((r for r in table["rows"] if r["ban"] == ban), None)
    if not row:
        raise ValueError("Choose an available final ban.")
    if fourth is None and last is None and row["order"]:
        fourth, last = row["order"]["fourth"], row["order"]["last"]
    x = load(DEFAULT, variant)
    if (
        not isinstance(fourth, str)
        or not isinstance(last, str)
        or (fourth, last) not in x.enemy
        or ban in (fourth, last)
        or FIRST in (fourth, last)
    ):
        raise ValueError("The ordered pair must be legal at the selected ban.")
    result = counts(x, ban, fourth, last, True)
    if result["fixed"] != any(
        o["fourth"] == fourth and o["last"] == last for o in row["options"]
    ):
        raise AssertionError(
            "The set intersection and the direct reply search disagree."
        )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--variant", choices=VARIANTS, default="jax_start")
    parser.add_argument("--second", help="Cloud9's last ban, including the Other class")
    parser.add_argument("--fourth")
    parser.add_argument("--last")
    parser.add_argument("--detail", action="store_true")
    args = vars(parser.parse_args())
    details = args.pop("detail")
    report = api(args)
    print(
        json.dumps(
            {k: v for k, v in report.items() if details or k != "rows"}, indent=2
        )
    )
