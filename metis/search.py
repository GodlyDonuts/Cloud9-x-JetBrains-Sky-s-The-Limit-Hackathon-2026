"""Finite adversarial draft solver. Scores count explicit plan checks, never wins."""
from collections import Counter, defaultdict
from itertools import combinations

from .catalog import CHAMPIONS, LANES, ROLES, TAGS
from .draft import assignments, completions, picks, validate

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
        "A wave holder apart from the rotator",
        "A fast rotation into the play",
        "Enough disengage to survive their start",
        "No tagged duelist to answer the solo",
    ],
}


def features(champions, tags):
    return Counter(t for c in champions for t in tags[c])


def evaluate(mode, ours, enemy, solo=True, clear=True):
    if mode == "river":
        return (ours["start"] >= 2, ours["zone"] >= 1, ours["anchor"] >= 2,
                ours["start"] > enemy["reset"], ours["reach"] > enemy["anchor"])
    return (solo, clear, ours["move"] > 0, ours["reset"] >= enemy["start"],
            enemy["side"] == 0)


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


def jobs(mapping, solo, tags, sequential):
    """Give first credit to the rotation. Concurrent jobs need distinct bodies."""
    group = [c for c in mapping.values() if c != solo]
    movers = [c for c in group if "move" in tags[c]] or [None]
    holders = [c for c in group if "clear" in tags[c]]
    for mover in movers:
        for holder in holders:
            if mover != holder:
                return mover, holder
    return movers[0], holders[0] if sequential and holders else None


def _plans(opened, ends, counts, tags, rejoin=False, sequential=False):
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
                jobs_by_role = [(m, c, *jobs(m, c, tags, sequential)) for m,c in choices]
                mapping, solo, mover, holder = max(jobs_by_role, key=lambda x: (
                    int(x[2] is not None)+int(x[3] is not None),
                    rejoin or "reset" not in tags[x[1]]))
            else:
                if not (ours["zone"] and ours["start"]):
                    continue
                mapping, solo, mover, holder = mappings[0], None, None, None
            on_site = ours.copy()
            if solo:
                on_site["move"] = int(mover is not None)
            if solo and not rejoin and "reset" in tags[solo]:
                on_site["reset"] -= 1
            yield dict(mode=mode, pair=pair, mapping=mapping, solo=solo,
                       flex=len(mappings), support=sum(counts[c] for c in pair),
                       features=on_site, mover=mover, holder=holder, clear=holder is not None)


def thresholds(values):
    """Bit j at level k means reply j scores at least k+1."""
    return tuple(sum(1 << j for j, v in enumerate(values) if v >= k) for k in range(1, 6))


def envelope(x, y, all_replies):
    """Pointwise max in unary encoding. Return minimum and sum in five ORs."""
    floor = total = 0
    for u, v in zip(x, y):
        mask = u | v
        floor += mask == all_replies
        total += mask.bit_count()
    return floor, total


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
    plan["total"] = sum(values.values())
    plan["mask"] = thresholds(values.values())
    return True


def _exposure(plan, opponents):
    pair = set(plan["pair"])
    return [g for g in opponents["games"] if pair.issubset(g["faced"])]


def role_evidence(games, role, champion):
    """Identify weak assumptions without labeling any historical player's lane."""
    catalog = {r: {c for c in CHAMPIONS if r in LANES[c]} for r in ROLES}
    counts = Counter()
    records = []
    for g in games:
        if champion not in g["picks"]:
            continue
        lanes = {r for m in assignments(g["picks"], catalog) for r in ROLES if m[r] == champion}
        if not lanes:
            status = "unmapped"
        elif role not in lanes:
            status = "excluded"
        elif len(lanes) > 1:
            status = "possible"
        else:
            status = "forced"
        counts[status] += 1
        records.append(dict(at=g["at"], game=g["game"], vs=g["vs"], lanes=sorted(lanes)))
    return dict(role=role, champion=champion, counts=counts, records=records)


def role_dependencies(their_ends, replies, scouts):
    # A role is required only if it occurs in ALL enemy assignments for ALL
    # modeled last picks. No inspection of C9's future choice is allowed here.
    critical = {}
    for c, last in replies.items():
        common = set.intersection(*(set(m.items()) for z in last
                                    for m in their_ends[tuple(sorted((c, z)))]))
        for role, champ in sorted(common):
            key = (role, champ)
            if key not in critical:
                critical[key] = role_evidence(scouts["S"]["games"], role, champ)
                critical[key]["replies"] = []
            critical[key]["replies"].append(c)
    return list(critical.values())


def certificate(options, responses):
    """Can one tactic match the selected response vector with any substitutions?

    A missing bit is a witness against *every* same-tactic submenu. If every
    bit is covered, find a smallest repertoire with exact branch-and-bound.
    Ties prefer the more familiar pair, then deterministic generation order.
    """
    full = (1 << len(responses)) - 1
    best_at = [max(p["values"][r["name"]] for p in options) for r in responses]
    misses = [dict(name=r["name"], target=r["floor"], best=v)
              for r, v in zip(responses, best_at) if v < r["floor"]]
    if misses:
        return dict(gaps=misses, replacements=[])
    # Discard subsets. Replacing a covered set by a superset never costs more.
    masks = {}
    for p in sorted(options, key=lambda x: -x["support"]):
        mask = sum(1 << i for i, r in enumerate(responses)
                   if p["values"][r["name"]] >= r["floor"])
        if mask == full:
            return dict(gaps=[], replacements=[p["pair"]])
        if not mask or any(mask | m == m for m in masks):
            continue
        for m in list(masks):
            if m | mask == mask:
                del masks[m]
        masks[mask] = p["pair"]
    candidates = {1 << i: [m for m in masks if m & (1 << i)] for i in range(len(responses))}
    seen = {}
    best = list(masks)

    def visit(open_bits, solution):
        nonlocal best
        if not open_bits:
            if len(solution) < len(best):
                best = solution
            return
        if len(solution) + 1 >= len(best) or seen.get(open_bits, len(best)) <= len(solution):
            return
        seen[open_bits] = len(solution)
        next_bit = min((bit for bit in candidates if bit & open_bits),
                       key=lambda bit: len(candidates[bit]))
        for m in sorted(candidates[next_bit], key=lambda x: -(x & open_bits).bit_count()):
            visit(open_bits & ~m, solution + [m])

    visit(full, [])
    return dict(gaps=[], replacements=[masks[m] for m in best])


def solve(games, pools, scouts, tags=TAGS, rejoin=False, sequential=False):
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
    if len(my_ends) > 1400 or len(my_ends)*len(their_ends) > 1_500_000:
        return dict(search=summary, reason="This manual pool is too broad for a live search. Narrow a role or raise the pick threshold.")
    options = [p for p in _plans(ours, my_ends, scouts["F"]["counts"], tags, rejoin, sequential)
               if _score(p, replies, stats)]
    rivers = [p for p in options if p["mode"] == "river"]
    sides = [p for p in options if p["mode"] == "side"]
    summary.update(plans=len(options), pairs=0)
    best = conventional = None
    all_replies = (1 << len(replies)) - 1
    # Exact enumeration. No probability estimate is needed for the minimax decision.
    for a in rivers:
        for b in sides:
            if a["pair"] == b["pair"]:
                continue
            summary["pairs"] += 1
            floor, total = envelope(a["mask"], b["mask"], all_replies)
            breadth = len(set(a["pair"] + b["pair"]))
            key = (floor, total, breadth, min(a["total"], b["total"]),
                   a["support"] + b["support"])
            if best is None or key > best[0]:
                best = (key, a, b)
            simple = (a["flex"] + b["flex"], a["support"] + b["support"], breadth)
            if conventional is None or simple > conventional[0]:
                conventional = (simple, floor, a["pair"], b["pair"])
    if not best:
        return dict(search=summary, reason="No distinct pair survives the role and tactical checks. Review pools, tags or the draft.")
    key, a, b = best
    chosen = [a, b]
    for plan in chosen:
        plan["exposure"] = _exposure(plan, scouts["S"])
    def describe(p, c):
        if c in p["pair"]:
            return dict(denied=True, score=0)
        available = [z for z in replies[c] if z not in p["pair"]]
        def checks(z):
            return evaluate(p["mode"], p["features"], stats[c, z], clear=p["clear"])
        worst = min(available, key=lambda z: (sum(checks(z)), -scouts["S"]["counts"][z], z))
        return dict(denied=False, score=p["values"][c], last=worst, tests=checks(worst),
                    answers=len(available),
                    alternatives=[dict(last=z, tests=checks(z), score=sum(checks(z)),
                                       enemy=their_ends[tuple(sorted((c, z)))][0])
                                  for z in available],
                    enemy=their_ends[tuple(sorted((c, worst)))][0])

    responses = []
    for c in replies:
        details = [describe(p,c) for p in chosen]
        target = max(d["score"] for d in details)
        # A ban or fourth pick can deny one exact pair without denying the tactic.
        # Keep the strongest *different* reply, including every forced role edge
        # across all assignments that can equal the local target.
        for i,group in enumerate((rivers,sides)):
            detail = details[i]
            detail["bestInTactic"]=max(p["values"][c] for p in group)
            if not detail["denied"] and detail["score"] >= target:
                continue
            alternate = [p for p in group if c not in p["pair"] and p["pair"]!=chosen[i]["pair"]]
            if not alternate:
                continue
            winner = max(alternate, key=lambda p:(p["values"][c],p["support"],p["total"]))
            survivors = [p for p in alternate if p["values"][c]>=target]
            required = set.intersection(*(set(m.items()) for p in survivors
                                          for m in my_ends[p["pair"]])) if survivors else set()
            shifted = sorted((r,name) for r,name in required if name in ours and chosen[i]["mapping"][r]!=name)
            strongest=describe(winner,c)
            detail["rescue"]=dict(pair=winner["pair"],mapping=winner["mapping"],
                 score=strongest["score"],last=strongest["last"],tests=strongest["tests"],
                 count=len(survivors),shifted=shifted,options=[p["pair"] for p in survivors[:12]])
        responses.append(dict(name=c, details=details, floor=target,
                              count=scouts["S"]["fourth"][c], available=scouts["S"]["opportunities"][c],
                              picks=scouts["S"]["counts"][c]))
    responses.sort(key=lambda r: (r["floor"], -r["count"], -r["picks"], r["name"]))
    pure = max(options, key=lambda p: (p["floor"], sum(p["values"].values()), p["support"]))
    rows = list(zip(a["values"].values(), b["values"].values()))
    tactics = {mode: min(max(p["values"][c] for p in group) for c in replies)
               for mode, group in (("river", rivers), ("side", sides))}
    same = same_key = None
    for same_group in (rivers, sides):
        for x, y in combinations(same_group, 2):
            floor, total = envelope(x["mask"], y["mask"], all_replies)
            rank = (floor, total, x["support"] + y["support"])
            if same_key is None or rank > same_key:
                same_key = rank
                same = dict(mode=x["mode"], value=floor, pairs=[x["pair"], y["pair"]])
    if not same or pure["floor"] > same["value"]:
        same = dict(mode=pure["mode"], value=pure["floor"], pairs=[pure["pair"]])
    for plan in chosen:
        del plan["mask"]
        plan["roleSupport"] = [role_evidence(scouts["F"]["games"], r, c)
                               for r, c in plan["mapping"].items()]
    return dict(search=summary, plans=chosen, responses=responses, floor=key[0],
                certificate=[certificate(group, responses) for group in (rivers, sides)],
                tactics=tactics, same=same, dependencies=role_dependencies(their_ends, replies, scouts),
                mean=round(key[1]/len(rows), 2), fixed=max(a["floor"], b["floor"]),
                bestFixed=dict(value=pure["floor"], mode=pure["mode"], pair=pure["pair"]),
                mixed=mixed_value(rows), flex=dict(value=conventional[1], pairs=conventional[2:]),
                switches=[sum(x > y for x, y in rows), sum(y > x for x, y in rows)])
