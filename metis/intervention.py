"""Turn 16. Can Cloud9 spend one ban to remove a second practice dependency?

For a fixed finish, list all unordered enemy completions that score below
a target. An overlap can be taken on S4 and denies the fixed finish. A ban
protects the target exactly when it hits every such pair, does not remove
our finish, and leaves at least one modeled opposing completion.
"""

from collections import Counter, defaultdict
from itertools import combinations
from .catalog import ROLES
from .draft import completions, picks, validate
from .lab import context
from .search import _plans, evaluate, features


def encode(pairs):
    """One bit per enemy pair. A ban clears all its incident bits."""
    members = defaultdict(int)
    for i, pair in enumerate(pairs):
        for c in pair:
            members[c] |= 1 << i
    return members, (1 << len(pairs)) - 1


def summary(state, target, fixed=None, fourth=None):
    games, pools, scouts, tags = (state[k] for k in ("games", "pools", "scouts", "tags"))
    if len(games[-1]) != 16 or state["first"] != "Cloud9":
        raise ValueError("Use the first-selection, turn-16 decision.")
    if type(target) is not int or not 1 <= target <= 5:
        raise ValueError("Choose a target of one to five checks.")
    locks = validate(games)
    prefix, incumbent = games[-1][:15], games[-1][15]
    denied = locks.union(prefix)
    mine, theirs = picks(prefix, "F"), picks(prefix, "S")
    own = completions(mine, pools["F"], denied)
    enemy = completions(theirs, pools["S"], denied)
    scope = {c for team in pools.values() for role in team.values() for c in role}
    bans = sorted((scope - denied) | {incumbent})
    if not own or not enemy:
        return {"reason": "No role-complete comparison before the last ban."}
    if len(own) * len(enemy) > 1_500_000 or len(own) > 1400:
        return {"reason": "Narrow the pools before comparing last bans."}
    pairs = sorted(enemy)
    incident, full = encode(pairs)
    resources = [features(theirs + list(p), tags) for p in pairs]
    available = {c: full ^ incident[c] for c in bans}
    ranking = {c: None for c in bans}
    matches = {c: 0 for c in bans}
    critical = None
    counts = scouts["F"]["counts"]
    records = scouts["F"]["played"]
    n = 0

    def quality(p, idx):
        if set(p["pair"]).intersection(pairs[idx]):
            return None
        return evaluate(p["mode"], p["features"], resources[idx], clear=p["clear"])

    for plan in _plans(mine, own, counts, tags, state["rejoin"], state["sequential"]):
        if fixed and (plan["mode"], plan["pair"]) != fixed:
            continue
        n += 1
        failed = [0] * 5
        for j in range(len(pairs)):
            score = sum(quality(plan, j) or ())
            for level in range(score, 5):
                failed[level] |= 1 << j
        prior = min(records[role][name] for role, name in plan["mapping"].items())
        necessary = None
        for ban in bans:
            remaining = available[ban]
            if not remaining or ban in plan["pair"]:
                continue
            value = next((k for k, mask in enumerate(failed) if mask & remaining), 5)
            if value >= target:
                matches[ban] += 1
                if necessary is None:
                    necessary = set.intersection(*(set(m.items()) for m in own[plan["pair"]]))
                critical = necessary if critical is None else critical.intersection(necessary)
            rank = (value, prior, plan["support"], sum(1 for m in failed if not m))
            if ranking[ban] is None or rank > ranking[ban][0]:
                ranking[ban] = (rank, plan)

    together = Counter(
        pair for game in scouts["S"]["games"] for pair in combinations(sorted(game["picks"]), 2)
    )

    def threat_order(idx, score):
        # Only break utility ties. Prefer a pair actually observed together,
        # then require as much prior use of both champions as possible.
        x, y = pairs[idx]
        return (score, -together[x, y], -min(scouts["S"]["counts"][x], scouts["S"]["counts"][y]), idx)

    def explain(plan, idx):
        checks = quality(plan, idx)
        pair = pairs[idx]
        history = [g for g in scouts["S"]["games"] if set(pair).issubset(g["picks"])]
        return dict(
            pair=pair,
            score=sum(checks or ()),
            checks=checks,
            enemy=enemy[pair][0],
            seen=len(history),
            lastSeen=[
                dict(
                    at=g["at"], game=g["game"], vs=g["vs"], order=[g["picks"].index(c) + 1 for c in pair]
                )
                for g in history[-3:]
            ],
        )

    def describe(c):
        item = ranking[c]
        data = dict(ban=c, qualifying=matches[c], opposingPairs=available[c].bit_count())
        if not item:
            return dict(data, reason="No supported comparison")
        rank, p = item
        data.update(
            value=rank[0],
            mode=p["mode"],
            pair=p["pair"],
            mapping=p["mapping"],
            solo=p["solo"],
            mover=p["mover"],
            holder=p["holder"],
        )
        if not rank[0]:
            return dict(data, reason="No secure fixed pair")
        # Retain a witness before and after the change, including the newly
        # unbanned champion. Cache neither a future pick nor a future lane.
        bad = []
        danger = None
        liberated = None
        challenge = None
        for j, pair in enumerate(pairs):
            score = sum(quality(p, j) or ())
            if score < target:
                bad.append(j)
            if c in pair:
                continue
            order = threat_order(j, score)
            if fourth in pair and (challenge is None or order < challenge):
                challenge = order
            if danger is None or order < danger:
                danger = order
            if c != incumbent and incumbent in pair and (liberated is None or order < liberated):
                liberated = order
        data["weak"] = len(bad)
        data["breakers"] = [explain(p, i) for i in bad[:4]]
        data["worst"] = explain(p, danger[-1])
        if challenge is not None:
            data["challenge"] = explain(p, challenge[-1])
            data["challenge"]["pair"] = (fourth, next(x for x in pairs[challenge[-1]] if x != fourth))
        data["released"] = explain(p, liberated[-1]) if liberated else None
        return data

    rows = sorted(
        [describe(c) for c in bans],
        key=lambda r: (-r.get("value", -1), -r["qualifying"], r["ban"] != incumbent, r["ban"]),
    )
    return dict(
        current=incumbent,
        target=target,
        rows=rows,
        eligible=len(bans),
        pairs=len(pairs),
        prepared=n,
        successes=sum(v > 0 for v in matches.values()),
        previous=next(r for r in rows if r["ban"] == incumbent),
        mandatory=[
            dict(
                role=role,
                champion=c,
                player=scouts["F"]["lineup"][role],
                count=records[role][c],
                opened=c in mine,
            )
            for role, c in sorted(
                critical or (), key=lambda item: (records[item[0]][item[1]], ROLES.index(item[0]))
            )
        ],
    )


def fixed_rehearsal(config):
    """Keep the exact best fixed pair on the board, including tie breaks.

    Recheck its floor by enumerating unordered enemy pairs. A selected
    fourth pick focuses the scrim but never changes the global guarantee.
    """
    from .lab import decision

    state = decision(config)
    best = state.get("result", {}).get("bestFixed")
    if not best or not best["value"]:
        raise ValueError("No positive fixed finish to rehearse under these pools.")
    fourth = config.get("focusFourth")
    report = summary(state, best["value"], (best["mode"], best["pair"]), fourth)
    row = report.get("previous")
    if not row or row.get("value") != best["value"]:
        raise ValueError("Could not verify the fixed finish under the current last ban.")
    if fourth is not None and "challenge" not in row:
        raise ValueError("Choose a fourth pick inside the current role pools.")
    return dict(row=row, current=row["ban"], target=best["value"])


def intervention(config):
    state = context(config)
    result = summary(state, config["target"])
    if "rows" not in result:
        return result
    # Keep our player approvals fixed. Only lower their team experience gate.
    expanded = context({**config, "opponentMinimum": 1})
    varied = summary(expanded, config["target"]) if state["opponentMinimum"] != 1 else result
    runs = {r["ban"]: r for r in varied.get("rows", [])}
    robust = []
    for original in result["rows"]:
        other = runs.get(original["ban"])
        # Track the intersection separately. A ban leaving zero opposing pairs
        # is unsupported in the narrow study. Widening can restore a comparison.
        original["expanded"] = other.get("value") if other else None
        if other and other["qualifying"] and original["qualifying"]:
            robust.append(original["ban"])
    result["wider"] = dict(
        teamMinimum=1,
        enabled=state["opponentMinimum"] > 1,
        eligible=varied.get("eligible"),
        pairs=varied.get("pairs"),
        successful=robust,
        solutions=[
            {k: v for k, v in r.items() if k != "expanded"}
            for r in varied.get("rows", [])
            if r["qualifying"]
        ],
        mandatory=varied.get("mandatory", []),
        reason=varied.get("reason"),
    )
    return result


def closest_five(scout, mapping):
    """Prior starts by the same player on the same champion in the same role."""
    evidence = []
    for g in scout["games"]:
        same = [
            (r, c)
            for r, c in mapping.items()
            if g.get("players", {}).get(r, [])[:2] == [scout["lineup"][r], c]
        ]
        if same:
            evidence.append(
                dict(
                    at=g["at"],
                    vs=g["vs"],
                    game=g["game"],
                    matched=sorted(same),
                    patch=g["patch"],
                    ref=g["reference"],
                )
            )
    return max(evidence, key=lambda g: (len(g["matched"]), g["at"]), default=None)


def ability_test(config):
    """Change exactly one tag. Do not import the realized finish into either run."""
    state = context(config)
    champion = config["champion"]
    tag = config["tag"]
    if champion not in state["tags"] or tag not in {
        "start",
        "zone",
        "anchor",
        "side",
        "move",
        "clear",
        "reset",
        "reach",
    }:
        raise ValueError("Unknown kit assumption.")
    target = config["target"]
    tags = state["tags"][champion]
    enabled = tag in tags
    changed = [t for t in tags if t != tag] if enabled else [*tags, tag]
    current = summary(state, target)
    edited = summary({**state, "tags": {**state["tags"], champion: changed}}, target)
    if "rows" not in current or "rows" not in edited:
        return dict(reason="The comparison needs role-complete pools.")

    def result(r):
        choice = r["previous"]
        available = r["successes"]
        return dict(
            successes=available,
            eligible=r["eligible"],
            row=choice,
            closest=closest_five(state["scouts"]["F"], choice["mapping"])
            if "mapping" in choice
            else None,
        )

    return dict(
        tag=tag,
        champion=champion,
        before=enabled,
        after=changed,
        baseline=result(current),
        alternate=result(edited),
    )
