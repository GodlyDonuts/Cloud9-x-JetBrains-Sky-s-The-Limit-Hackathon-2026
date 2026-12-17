"""Finite adversarial draft solver. Scores count explicit plan checks, never wins."""
from collections import Counter, defaultdict
from itertools import combinations

from .catalog import TAGS
from .draft import completions, picks, validate

CHECKS = {
    "river": [
        "Two ways to start the fight",
        "Area control for the choke",
        "Two bodies to hold river",
        "More entry tools than enemy resets",
        "Enough backline access to beat their front line",
    ],
    "side": [
        "A solo laner who can pressure side",
        "Wave clear in the group of four",
        "A fast rotation into the play",
        "Enough disengage to survive their start",
        "More side threats than their side answers",
    ],
}


def features(champions, tags):
    return Counter(t for c in champions for t in tags[c])


def evaluate(mode, ours, enemy, solo=True, clear=True):
    if mode == "river":
        return (ours["start"] >= 2, ours["zone"] >= 1, ours["anchor"] >= 2,
                ours["start"] > enemy["reset"], ours["reach"] > enemy["anchor"])
    return (solo, clear, ours["move"] > 0, ours["reset"] >= enemy["start"],
            ours["side"] > enemy["side"])


def mixed_value(rows):
    """Exact lower envelope of pure-reply utilities for a hidden two-plan mix."""
    distinct = sorted(set(rows))
    points = {0., 1.}
    for (a, b), (c, d) in combinations(distinct, 2):
        denom = a - b - c + d
        if denom:
            p = (d - b) / denom
            if 0 < p < 1:
                points.add(p)
    value, probability = max((min(a*p + b*(1-p) for a, b in distinct), p) for p in points)
    return dict(value=round(value, 3), river=round(probability, 3))


def _plans(opened, ends, counts, tags):
    for pair, mappings in sorted(ends.items()):
        ours = features(opened + list(pair), tags)
        for mode in CHECKS:
            # A route requires a concrete job. One champion cannot simultaneously
            # hold the side wave and supply the four's clear.
            if mode == "side":
                choices = [(m, m[r]) for m in mappings for r in ("Top", "Mid")
                           if "side" in tags[m[r]]]
                if not choices:
                    continue
                mapping, solo = max(choices, key=lambda x: ours["clear"] - ("clear" in tags[x[1]]))
            else:
                if not (ours["zone"] and ours["start"]):
                    continue
                mapping, solo = mappings[0], None
            yield dict(mode=mode, pair=pair, mapping=mapping, solo=solo,
                       flex=len(mappings), support=sum(counts[c] for c in pair),
                       features=ours, clear=bool(ours["clear"] - (solo and "clear" in tags[solo] or 0)))


def _score(plan, responses, stats):
    values = {}
    for fourth, last in responses.items():
        if fourth in plan["pair"]:
            values[fourth] = 0
            continue
        scores = [sum(evaluate(plan["mode"], plan["features"], stats[fourth, c],
                               clear=plan["clear"])) for c in last if c not in plan["pair"]]
        # A menu that leaves no modeled enemy completion is not evidence of success.
        if not scores:
            return False
        values[fourth] = min(scores)
    plan["values"] = values
    plan["floor"] = min(values.values())
    return True


def _exposure(plan, opponents):
    pair = set(plan["pair"])
    return [g for g in opponents["games"] if pair.issubset(g["faced"])]


def solve(games, pools, scouts, tags=TAGS, pinned=None):
    locked = validate(games)
    prefix = games[-1]
    if len(prefix) != 16:
        raise ValueError("Complete exactly 16 actions to enter the fourth-pick window.")
    ours, enemy = picks(prefix, "F"), picks(prefix, "S")
    denied = locked.union(prefix)
    my_ends = completions(ours, pools["F"], denied)
    their_ends = completions(enemy, pools["S"], denied)
    replies, stats = defaultdict(list), {}
    for x, y in sorted(their_ends):
        stats[x, y] = stats[y, x] = features(enemy + [x, y], tags)
        replies[x].append(y)
        replies[y].append(x)
    summary = dict(ourPairs=len(my_ends), theirPairs=len(their_ends), replies=len(replies))
    if not replies or not my_ends:
        return dict(search=summary, reason="No role-complete finish for " +
                    ("the opponent" if not replies else "Cloud9") + ". Widen the pools or revise the opening.")
    options = [p for p in _plans(ours, my_ends, scouts["F"]["counts"], tags)
               if _score(p, replies, stats)]
    rivers = [p for p in options if p["mode"] == "river"]
    sides = [p for p in options if p["mode"] == "side"]
    summary.update(plans=len(options), pairs=0)
    best = conventional = None
    # Exact enumeration. No probability estimate is needed for the minimax decision.
    for a in rivers:
        for b in sides:
            if a["pair"] == b["pair"]:
                continue
            summary["pairs"] += 1
            if pinned and [list(a["pair"]), list(b["pair"])] != pinned:
                continue
            row = [max(x, y) for x, y in zip(a["values"].values(), b["values"].values())]
            breadth = len(set(a["pair"] + b["pair"]))
            key = (min(row), sum(row), breadth, min(sum(a["values"].values()), sum(b["values"].values())),
                   a["support"] + b["support"])
            if best is None or key > best[0]:
                best = (key, a, b)
            simple = (a["flex"] + b["flex"], a["support"] + b["support"], breadth)
            if conventional is None or simple > conventional[0]:
                conventional = (simple, min(row), a["pair"], b["pair"])
    if not best:
        return dict(search=summary, reason="No distinct pair survives the role and tactical checks. Review pools, tags or the draft.")
    key, a, b = best
    chosen = [a, b]
    for plan in chosen:
        plan["exposure"] = _exposure(plan, scouts["S"])
    responses = []
    for c in replies:
        details = []
        for p in chosen:
            if c in p["pair"]:
                details.append(dict(denied=True, score=0))
                continue
            available = [z for z in replies[c] if z not in p["pair"]]
            def checks(z):
                return evaluate(p["mode"], p["features"], stats[c, z], clear=p["clear"])
            worst = min(available, key=lambda z: (sum(checks(z)), -scouts["S"]["counts"][z], z))
            details.append(dict(denied=False, score=p["values"][c], last=worst, tests=checks(worst),
                                answers=len(available), enemy=their_ends[tuple(sorted((c, worst)))][0]))
        scores = [d["score"] for d in details]
        responses.append(dict(name=c, details=details, floor=max(scores),
                              count=scouts["S"]["fourth"][c], available=scouts["S"]["opportunities"][c],
                              picks=scouts["S"]["counts"][c]))
    responses.sort(key=lambda r: (r["floor"], -r["count"], -r["picks"], r["name"]))
    pure = max(options, key=lambda p: (p["floor"], sum(p["values"].values()), p["support"]))
    rows = list(zip(a["values"].values(), b["values"].values()))
    return dict(search=summary, plans=chosen, responses=responses, floor=key[0],
                mean=round(key[1]/len(rows), 2), fixed=max(a["floor"], b["floor"]),
                bestFixed=dict(value=pure["floor"], mode=pure["mode"], pair=pure["pair"]),
                mixed=mixed_value(rows), flex=dict(value=conventional[1], pairs=conventional[2:]),
                switches=[sum(x > y for x, y in rows), sum(y > x for x, y in rows)])
