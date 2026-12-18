"""A response may depend only on public champion names through turn 19.

Check both orders of play: a fixed Cloud9 plan surviving every legal last,
and a single Liquid last defeating every plan for the same visible pair.
The predicates need not be negations. Keep their gaps observable.
"""

from collections import defaultdict
from functools import lru_cache
from itertools import combinations
from pathlib import Path
import json

from .draft import completions
from .opposing_grant import Audit, FIRST, GRAGAS, SECOND, summarize
from .salvage import RULES
from .wave import plans, threats

KENNEN = ("Top", "Kennen")
OPTIONS = {"Gragas": (GRAGAS, "Gragas"), "Kennen": (KENNEN, "Wukong")}
VETOES = {"Gragas": ("start", "reset", "anchor"), "Kennen": ("start",)}


def ban_sweep(audit, permission):
    """Enumerate every ban by deleting it from the full replies after Annie.

    For one visible pair and one fourth, intersect (never union) the losing
    last picks over its possible plans. A ban of at most one such last can
    stop the threat only if there are zero or one common losing picks.
    """
    available = audit.bans
    cut = set(audit.state["locked"]) | set(audit.prefix) | {FIRST}
    role, champion = permission
    pools = {**audit.pools, role: sorted([*audit.pools[role], champion])}
    foes = completions(audit.tl, pools, cut)
    own = completions(audit.c9, audit.c9_pools, cut)
    codes = {c: 1 << i for i, c in enumerate(sorted(available))}
    menu = {pair: [] for pair in own}
    for route in plans(own, audit.state, codes):
        menu[route.pair].append(route)
    groups = defaultdict(dict)
    for pair in foes:
        a, b = pair
        groups[a][b] = groups[b][a] = audit.enemy(pair)

    forced = {ban: [] for ban in sorted(available)}
    failures = {ban: [] for ban in forced}
    for fourth in sorted(groups):
        partners = groups[fourth]
        possible = available - {fourth}
        if len(partners) == 1:
            possible -= set(partners)
        strong = possible.copy()
        weak = possible.copy()
        for pair, routes in menu.items():
            if fourth in pair:
                continue
            lasts = partners.keys() - set(pair)
            # No legal last cannot certify a Liquid counter. The draft
            # model also refuses to credit it as a Cloud9 tactical plan.
            visible = possible.difference(pair)
            if not lasts:
                strong -= visible
                continue
            common = lasts.copy()
            for route in routes:
                losses = {c for c in lasts if threats(route, partners[c], False)}
                common &= losses
                if not losses:
                    weak -= visible - (lasts if len(lasts) == 1 else set())
                elif len(losses) == 1 and len(lasts) > 1:
                    weak -= losses
            if not common:
                strong -= visible
            elif len(common) == 1:
                strong -= common
        if not strong <= weak:
            raise AssertionError("A visible response cannot defeat a surviving plan.")
        for ban in strong:
            forced[ban].append(fourth)
        for ban in weak:
            failures[ban].append(fourth)
    return dict(
        checked=len(available),
        forced=sum(bool(v) for v in forced.values()),
        covering=[ban for ban, picks in failures.items() if not picks],
        failures=failures,
        visible=forced,
    )


def card(route):
    return dict(
        mode=route.mode,
        assignment=route.seats[0],
        tools=route.tags,
        pair=route.pair,
    )


def role_cases(audit, permission, fourth):
    """Build the role-restricted replies and audit each legal closing pair."""
    opp = audit.ends(permission)
    by_role = defaultdict(list)
    legal = {}
    for pair, assignments in opp.items():
        if fourth not in pair:
            continue
        last = next(c for c in pair if c != fourth)
        roles = sorted({k for a in assignments for k, c in a.items() if c == fourth})
        for role in roles:
            by_role[role].append(last)
        legal[last] = dict(
            assignments=assignments,
            tools=audit.enemy(pair),
            roles=roles,
            starts={
                role: audit.scout["played"][role][last]
                for role in sorted(
                    {k for a in assignments for k, c in a.items() if c == last}
                )
            },
        )
    menu = {pair: [] for pair in audit.own_ends if fourth not in pair}
    for route in audit.routes:
        if route.pair in menu:
            menu[route.pair].append(route)

    conditions = {**by_role, "Hidden": list(legal)}
    totals = {}
    rows = []
    for pair, routes in sorted(menu.items()):
        failures = {
            last: [threats(route, row["tools"], False) for route in routes]
            for last, row in legal.items()
            if last not in pair
        }
        for last in failures:
            audit.replay(fourth, pair, last)
        cases = {}
        for name, partners in conditions.items():
            lasts = sorted(failures.keys() & set(partners))
            passes = [
                i
                for i in range(len(routes))
                if lasts and not any(failures[c][i] for c in lasts)
            ]
            threats_seen = [c for c in lasts if all(failures[c])]
            cases[name] = dict(lasts=lasts, passes=passes, counters=threats_seen)
        rows.append(
            dict(
                pair=pair,
                routes=list(map(card, routes)),
                cases=cases,
                failures=[
                    [name for name, found in failures.items() if found[i]]
                    for i in range(len(routes))
                ],
            )
        )
    for name, partners in conditions.items():
        totals[name] = dict(
            partners=sorted(partners),
            passes=sum(bool(row["cases"][name]["passes"]) for row in rows),
            blocked=sum(bool(row["cases"][name]["counters"]) for row in rows),
            empty=sum(not row["cases"][name]["lasts"] for row in rows),
        )
    return rows, legal, totals


def shortest(rows, legal):
    """Smallest last-pick menu taking public pairs as input, including no-setup pairs."""
    counters = [set(r["cases"]["Hidden"]["counters"]) for r in rows]
    if not counters or not all(counters):
        return []
    for size in range(1, len(legal) + 1):
        options = [
            combo
            for combo in combinations(sorted(legal), size)
            if all(row.intersection(combo) for row in counters)
        ]
        if options:
            return sorted(
                options,
                key=lambda c: (-sum(max(legal[k]["starts"].values()) for k in c), c),
            )
    raise AssertionError("Every row has a counter but the full menu is incomplete.")


@lru_cache(maxsize=4)
def census(variant):
    audit = Audit(variant)
    return {key: summarize(group) for key, group in audit.search().items()}


@lru_cache(maxsize=1)
def lck():
    projection = json.loads(
        Path(__file__)
        .with_name("open")
        .joinpath("morgan.json")
        .read_text(encoding="utf-8")
    )
    return dict(
        year=projection["year"],
        name=projection["name"],
        games=len(projection["games"]),
        picks=sum(g["champion"] == "Kennen" for g in projection["games"]),
    )


@lru_cache(maxsize=24)
def report(variant, name, veto):
    permission, fourth = OPTIONS[name]
    audit = Audit(variant, enemy_withdraw=((name, veto),) if veto else ())
    rows, legal, totals = role_cases(audit, permission, fourth)
    if not rows or not legal:
        raise AssertionError("Incomplete role scenario.")
    sweep = ban_sweep(audit, permission)
    menu = shortest(rows, legal)
    if bool(menu) != (fourth in sweep["visible"][SECOND]):
        raise AssertionError(
            "The visible-order sweep and the detailed replies disagree."
        )
    if bool(totals["Hidden"]["passes"]) == (fourth in sweep["failures"][SECOND]):
        raise AssertionError("The detailed replies and the fixed-plan sweep disagree.")
    if lck()["name"] != audit.scout["lineup"]["Top"]:
        raise AssertionError("Wrong historical player projection.")
    # A last pick is chosen after seeing the two names, before seeing
    # Cloud9's intended jobs. Among sufficient replies, prefer one with
    # more recent starts. There is no assumed probability model.
    if menu:
        for row in rows:
            reply = set(row["cases"]["Hidden"]["counters"]).intersection(menu[0])
            row["reply"] = min(
                reply, key=lambda name: (-max(legal[name]["starts"].values()), name)
            )
    # The detailed API needs just one witness per ban, not the full matrices.
    return dict(
        variant=variant,
        name=name,
        veto=veto,
        choices=VETOES[name],
        first=FIRST,
        second=SECOND,
        fourth=fourth,
        permission=audit.evidence(permission),
        teamGames=len(audit.scout["games"]),
        priorTop=[
            {k: g[k] for k in ("at", "game", "vs", "patch")}
            for g in audit.scout["games"]
            if list(g["players"]["Top"][:2]) == [audit.scout["lineup"]["Top"], "Gragas"]
        ],
        topGragas=audit.scout["played"]["Top"]["Gragas"],
        lck=lck(),
        rows=rows,
        opponents=legal,
        totals=totals,
        menus=menu,
        checked=sweep["checked"],
        forced=sweep["forced"],
        covering=sweep["covering"],
        example={c: list(v)[:1] for c, v in sweep["visible"].items()},
        tactical=sum(bool(r["routes"]) for r in rows),
        routes=sum(len(r["routes"]) for r in rows),
    )


def api(body):
    variant = body.get("variant")
    if variant not in RULES:
        raise ValueError("Choose one of the four published wave and engage settings.")
    name = body.get("name", "Gragas")
    if not isinstance(name, str) or name not in OPTIONS:
        raise ValueError("Choose an archived Liquid role.")
    veto = body.get("veto", "")
    if not isinstance(veto, str) or veto and veto not in VETOES[name]:
        raise ValueError("Withdraw one listed Liquid ability credit.")
    if body.get("tiers") is True:
        return census(variant)
    return report(variant, name, veto)
