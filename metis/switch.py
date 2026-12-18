"""An exact necessary-ban / necessary-pick test. See docs/SWITCH_PROTOCOL.md."""

from collections import defaultdict
from functools import lru_cache
from itertools import chain

from .hinge import cached
from .lab import DEFAULT
from .wave import VARIANTS

OBJECTIVES = ("familiar", "compact", "cover")


def rank(search, blocked, objective):
    outcome, gaps, _ = search.gaps(blocked)
    if not outcome or gaps:
        return None
    if objective == "cover":
        return (0, 0)
    minimum, book, _ = search.minima(blocked)
    if objective == "familiar":
        return (search.count_new(book), len(book))
    if objective == "compact":
        return (len(minimum), search.count_new(minimum))
    raise ValueError("Choose a preparation objective.")


def shared(menus):
    """Empty collections cannot force a name."""
    rows = iter(menus)
    result = set(next(rows, ()))
    for row in rows:
        if not result:
            break
        result.intersection_update(row)
    return result


def required(search, optimal):
    # The same fourth must be available across all ties. Then ALL passing
    # routes must include this champion, regardless of plan/assignment cost.
    tables = [search.gaps(k["mask"])[0] for k in optimal]
    picks = sorted(shared(tables))
    forced = {}
    for x in picks:
        routes = chain.from_iterable(t[x] for t in tables)
        names = shared(search.x.menu[j].pair for j in routes)
        if names:
            forced[x] = sorted(names)
    return picks, forced


def arm(search, first, objective):
    name, quantity, example = first
    trials = []
    for second, count, literal in search.groups(example):
        mask = search.blocked(example, literal)
        outcome, gaps, unseen = search.gaps(mask)
        score = rank(search, mask, objective)
        trials.append(
            dict(
                name=second,
                count=count,
                example=literal,
                mask=mask,
                priority=score,
                open=len(outcome),
                gaps=len(gaps),
                unseen=len(unseen),
            )
        )
    scores = [r["priority"] for r in trials if r["priority"] is not None]
    best = min(scores) if scores else None
    ties = [t for t in trials if best is not None and t["priority"] == best]
    common, forced = required(search, ties)
    optimal = sum(t["count"] for t in ties)
    fallback = min(
        trials, key=lambda t: (not t["open"], t["gaps"], t["unseen"], t["name"])
    )
    return dict(
        name=name,
        count=quantity,
        example=example,
        score=best,
        optimal=optimal,
        covered=sum(t["count"] for t in trials if t["priority"] is not None),
        eligible=sum(t["count"] for t in trials),
        reply=ties[0]["example"] if ties else fallback["example"],
        sole=ties[0]["example"] if optimal == 1 else None,
        groups=[t["name"] for t in ties],
        common=common,
        forced=forced,
    )


def switches(arms):
    ban = defaultdict(list)
    need = defaultdict(list)
    for a in arms:
        if a["sole"]:
            for x in a["common"]:
                ban[x, a["sole"]].append(a)
        for x, names in a["forced"].items():
            for y in names:
                need[x, y].append(a)
    return [
        dict(
            fourth=x,
            champion=y,
            ban=[a["name"] for a in ban[x, y]],
            need=[a["name"] for a in need[x, y]],
            banCount=sum(a["count"] for a in ban[x, y]),
            needCount=sum(a["count"] for a in need[x, y]),
        )
        for x, y in sorted(ban.keys() & need.keys())
    ]


@lru_cache(maxsize=39)
def study(variant="sequential", objective="familiar"):
    h = cached(DEFAULT, variant)
    rows = [arm(h, first, objective) for first in h.groups()]
    return dict(
        variant=variant,
        objective=objective,
        legal=len(h.legal),
        effects=len(rows),
        arms=rows,
        reversals=switches(rows),
        incomplete=[a["name"] for a in rows if not a["optimal"]],
    )


def audit():
    # Keep calls for one model together to avoid rebuilding the larger cache.
    result = []
    for variant in VARIANTS:
        for objective in OBJECTIVES:
            r = study(variant, objective)
            result.append(
                dict(
                    variant=variant,
                    objective=objective,
                    missing=sum(a["count"] for a in r["arms"] if not a["optimal"]),
                    reversals=len(r["reversals"]),
                    kept=any(
                        t["fourth"] == "Wukong"
                        and t["champion"] == "Xin Zhao"
                        and "Jayce" in t["ban"]
                        and "Annie" in t["need"]
                        for t in r["reversals"]
                    ),
                )
            )
    return result


def api(body):
    variant = body.get("variant", "sequential")
    objective = body.get("objective", "familiar")
    if (
        set(body) - {"variant", "objective", "audit"}
        or variant not in VARIANTS
        or objective not in OBJECTIVES
        or type(body.get("audit", False)) is not bool
    ):
        raise ValueError("Choose one wave rule and one preparation objective.")
    if body.get("audit"):
        return dict(audit=audit())
    return study(variant, objective)


if __name__ == "__main__":
    for o in OBJECTIVES:
        r = study("sequential", o)
        print(o, len(r["reversals"]), "reversals")
        for row in r["reversals"]:
            print(
                row["fourth"],
                row["champion"],
                row["banCount"],
                row["needCount"],
                row["need"],
            )
    for r in audit():
        print(*r.values())
