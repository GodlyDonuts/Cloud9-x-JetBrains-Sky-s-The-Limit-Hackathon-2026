"""Does one participant cover two contested jobs in one exchange?

This is a sensitivity analysis on the two relational river checks, after a
legal S5. The first three kit-availability checks stay fixed. The default
solver is unchanged. A private copy gets a fresh ban proof under each rule.
"""

from __future__ import annotations

from copy import copy
from functools import lru_cache

from .playbook import Books
from .pressure import _LOCK, _build, cost, explore, legal_line, opening_key, review_key
from .search import evaluate
from .zerosum import equilibrium

RULES = ("shared", "defense", "first", "respond")


def slots(champions, tags, jobs):
    first, second = jobs
    only_first, only_second, both = [], [], []
    for c in sorted(champions):
        a, b = first in tags[c], second in tags[c]
        if a and b:
            both.append(c)
        elif a:
            only_first.append(c)
        elif b:
            only_second.append(c)
    return dict(primary=only_first, secondary=only_second, both=both)


def counts(first, second, overlap):
    """One representative per distinct feasible split of the shared roles.

    When overlap is positive, assigning each dual-tag participant exactly one
    job weakly dominates leaving them idle for that side. Within a split, the
    contested checks depend only on the aggregate counts.
    """
    return [(first - overlap + k, second - k) for k in range(overlap + 1)]


def table(starts, reach, resets, anchors, us, them):
    return [
        [(entries > denials, access > walls) for denials, walls in counts(resets, anchors, them)]
        for entries, access in counts(starts, reach, us)
    ]


def sequential(matrix, first):
    """Return an attaining pair of pure strategies in the given move order."""
    if first:
        return max((min(row, key=sum) for row in matrix), key=sum)
    return min((max(col, key=sum) for col in zip(*matrix)), key=sum)


@lru_cache(maxsize=2048)
def contest(starts, reach, resets, anchors, us, them, rule):
    if rule == "shared":
        return (starts > resets, reach > anchors)
    if rule not in RULES:
        raise ValueError("Unknown assignment policy.")
    matrix = table(starts, reach, resets, anchors, 0 if rule == "defense" else us, them)
    return sequential(matrix, rule != "respond")


def matrix_inputs(window, p, fourth, last):
    ours = slots((*window.ours, *p["pair"]), window.s["tags"], ("start", "reach"))
    their = slots((*window.theirs, fourth, last), window.s["tags"], ("reset", "anchor"))
    base = p["features"]
    reply = window.responses[fourth][last]
    data = (
        base["start"],
        base["reach"],
        reply["reset"],
        reply["anchor"],
        len(ours["both"]),
        len(their["both"]),
    )
    return ours, their, data


def exchange(window, p, fourth, last):
    if p["mode"] != "river":
        raise ValueError("Choose a river plan.")
    ours, their, args = matrix_inputs(window, p, fourth, last)
    setup = window.checks(p, fourth, last)[:3]
    checks = [[setup + edge for edge in row] for row in table(*args)]
    scores = [[sum(row) for row in cells] for cells in checks]
    return dict(
        ours=ours,
        theirs=their,
        checks=checks,
        scores=scores,
        mix=equilibrium(scores),
        inputs=list(args[:4]),
        outcomes={k: sum(setup) + sum(contest(*args, k)) for k in RULES},
    )


def variant(original, rule):
    if rule == "shared":
        return original
    if rule not in RULES:
        raise ValueError("Unknown assignment policy.")
    trial = copy(original)
    tags = original.s["tags"]
    attack = {c: int("start" in t and "reach" in t) for c, t in tags.items()}
    guard = {c: int("reset" in t and "anchor" in t) for c, t in tags.items()}
    ours = sum(attack[c] for c in trial.ours)
    theirs = sum(guard[c] for c in trial.theirs)

    def judge(p, fourth, last):
        f = p["features"]
        enemy = original.responses[fourth][last]
        tests = evaluate(p["mode"], f, enemy, clear=p["clear"])
        if p["mode"] != "river":
            return tests
        a, b = p["pair"]
        new = contest(
            f["start"],
            f["reach"],
            enemy["reset"],
            enemy["anchor"],
            ours + attack[a] + attack[b],
            theirs + guard[fourth] + guard[last],
            rule,
        )
        return tests[:3] + new

    trial.prepare(original.target, original.contract, judge=judge)
    return trial


def policy(x, menu, bans, fourth, idx):
    line = legal_line(x, menu, bans, fourth)
    answer = line["answers"][idx]
    solver = Books(x)
    if len(x.used) <= 18:
        solver.solve()
    return dict(
        **cost(x, menu),
        worst=answer["score"],
        last=answer.get("last"),
        line=line["score"],
        controls={k: c["force"] for k, c in solver.comparisons.items()},
        minimum=solver.minimum,
    )


def inspect(payload):
    """Require a real, legal trace from the same opening and the same card."""
    with _LOCK:
        result = explore(payload)
        idx = payload.get("index")
        if type(idx) is not int or not 0 <= idx < len(result.get("menu", [])) or "line" not in result:
            raise ValueError("Choose a surviving finish after the opponent’s fourth pick.")
        config = payload.get("config", {})
        x, _, _, wide, _ = _build(
            opening_key(config), result["contract"], result["target"], review_key(payload)
        )
        window = wide if result["expanded"] else x
        menu = tuple(c["id"] for c in result["menu"])
        p = window.plans[menu[idx]]
        a = result["line"]["answers"][idx]
        last = payload.get("last", a.get("last"))
        if not last or last not in [c["last"] for c in a.get("counters", ())]:
            raise ValueError("Choose an available last pick against this pair.")
        fourth = result["fourth"]
        data = exchange(window, p, fourth, last)
        return dict(
            **data,
            pair=p["pair"],
            fourth=fourth,
            last=last,
            bans=result["bans"],
            index=idx,
            target=result["target"],
            bookSize=len(menu),
            rules={k: policy(variant(window, k), menu, result["bans"], fourth, idx) for k in RULES},
        )
