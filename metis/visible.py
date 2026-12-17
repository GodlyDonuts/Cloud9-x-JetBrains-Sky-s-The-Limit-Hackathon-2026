"""Audit hypotheses about the visible six under frozen player pools.

Candidate construction consumes only context and earlier series. Historical
lane labels and actual replies are joined in a separate evaluation phase.
"""

from collections import defaultdict
from functools import lru_cache
import json

from .bridge import minimal_repairs
from .catalog import LANES, ROLES
from .draft import ARCHIVE, REPLAYS, cases, completions, history, holdout_cases, picks
from .lab import context
from .players import PLAYERS
from .search import solve

POLICIES = ("strict", "catalog", "league")


def matched_roles(game, team, records):
    """Read a verified scoreboard. Never fill a missing team or infer its role."""
    row = records.get(f"{game['series']}/{game['game']}", {}).get(team)
    if row is None:
        return None
    slot = "F" if team == game["first"] else "S"
    observed = picks(game["actions"], slot)
    if set(row) != set(ROLES) or {row[r][1] for r in row} != set(observed):
        raise ValueError("Earlier role labels do not match the draft.")
    return row


def series_starts(games, records=PLAYERS):
    result = defaultdict(lambda: defaultdict(set))
    for game in games:
        for team in (game["first"], game["second"]):
            for role, values in (matched_roles(game, team, records) or {}).items():
                result[values[1]][role].add(game["series"])
    return {c: {r: len(s) for r, s in counter.items()} for c, counter in result.items()}


@lru_cache(maxsize=96)
def league(before, patch):
    return series_starts(history(before, patch))


def widen(pool, edges):
    amended = {r: list(cs) for r, cs in pool.items()}
    for r, c in sorted(edges):
        if c not in amended[r]:
            amended[r].append(c)
            amended[r].sort()
    return amended


def family(state, config, seat, policy, counts):
    if policy not in POLICIES:
        raise ValueError("Unknown role source.")
    prefix = state["games"][-1]
    blocked = set(state["locked"]).union(prefix)
    group = state["scouts"][seat]
    opened = picks(prefix, "F" if group["team"] == state["first"] else "S")
    pool = state["pools"][seat]
    allowed = {"strict": {}, "catalog": LANES, "league": counts}[policy]
    options = minimal_repairs(opened, pool, blocked, config.get("edits", {}).get(seat, {}), allowed)
    edges = set().union(*options)
    amended = widen(pool, edges)
    joint = set(completions(opened, amended, blocked))
    separate = [set(completions(opened, widen(pool, changes), blocked)) for changes in options]
    common = set.intersection(*separate) if separate else set()
    added = joint - set().union(*separate)
    permissions = [
        dict(
            seat=seat,
            role=r,
            champion=c,
            player=group["lineup"][r],
            prior=group["played"][r][c],
            support=counts.get(c, {}).get(r, 0),
            essential=all((r, c) in group_ for group_ in options),
        )
        for r, c in sorted(edges)
    ]
    # For the display, retain distinct tied menus, including when two menus
    # lead to the same count but differ in the identity of their champions.
    item = dict(
        opened=opened,
        menu=len(joint),
        fourths=len(set().union(*joint)),
        commonFourths=len(set.intersection(*(set().union(*menu) for menu in separate)))
        if separate
        else 0,
        common=len(common),
        combinedOnly=len(added),
        permissions=permissions,
        options=[
            dict(edges=[i for i, edge in enumerate(sorted(edges)) if edge in changes], pairs=len(pairs))
            for changes, pairs in zip(options, separate)
        ],
    )
    return item, amended, joint


def candidate(state, config, policy):
    """Select a menu without passing in any of the withheld actions."""
    if len(state["games"][-1]) != 16 or state["first"] != "Cloud9":
        raise ValueError("Use a first-selection opening through turn 16.")
    counts = league(state["before"], state["patch"] if config.get("patchOnly") else None)
    own, ours, _ = family(state, config, "F", policy, counts)
    enemy, theirs, pairs = family(state, config, "S", policy, counts)
    return dict(policy=policy, F=own, S=enemy, **solve_menu(state, ours, theirs)), pairs


def solve_menu(state, ours, theirs):
    result = solve(
        state["games"],
        {"F": ours, "S": theirs},
        state["scouts"],
        state["tags"],
        state["rejoin"],
        state["sequential"],
    )
    supported = "plans" in result
    return dict(
        supported=supported,
        reason=result.get("reason"),
        floor=result.get("floor"),
        best=result.get("bestFixed"),
        plans=[dict(pair=p["pair"], mode=p["mode"]) for p in result.get("plans", ())],
        names=[r["name"] for r in result.get("responses", ())],
    )


def precedents(games, champion, role):
    found = []
    for g in games:
        for team in (g["first"], g["second"]):
            lanes = matched_roles(g, team, PLAYERS)
            if lanes and lanes[role][1] == champion:
                rival = g["second"] if g["first"] == team else g["first"]
                found.append(
                    dict(
                        team=team,
                        rival=rival,
                        date=g["at"][:10],
                        game=g["game"],
                        patch=g["patch"],
                        actor=lanes[role][0],
                        ref=PLAYERS[f"{g['series']}/{g['game']}"]["ref"],
                    )
                )
    return found


def split(state, config, method, plan):
    """Two individually feasible placements of a single visible champion."""
    team = plan["S"]
    edges = team["permissions"]
    if (
        not plan["supported"]
        or len(edges) != 2
        or len(team["options"]) != 2
        or len({e["champion"] for e in edges}) != 1
        or plan["F"]["permissions"]
    ):
        return None
    groups = []
    hist = history(state["before"], state["patch"] if config.get("patchOnly") else None)
    prefix = state["games"][-1]
    blocked = set(state["locked"]).union(prefix)
    for e in sorted(edges, key=lambda x: (-x["support"], x["role"])):
        theirs = widen(state["pools"]["S"], [(e["role"], e["champion"])])
        pairs = completions(team["opened"], theirs, blocked)
        view = solve_menu(state, state["pools"]["F"], theirs)
        if not view["supported"]:
            return None
        lasts = defaultdict(list)
        for a, b in sorted(pairs):
            lasts[a].append(b)
            lasts[b].append(a)
        sources = precedents(hist, e["champion"], e["role"])
        # A champion the fixed line needs may be legal on S4 only
        # under a different placement. Taking it denies that exact pair.
        new = set(plan["names"]) - set(view["names"])
        denials = sorted(new.intersection(view["best"]["pair"]))
        groups.append(
            dict(**view, permission=e, pairs=len(pairs), lasts=lasts, history=sources, denials=denials)
        )
    shared = set(groups[0]["names"]) & set(groups[1]["names"])
    if plan["S"]["combinedOnly"] or set(plan["names"]) != set().union(*(b["names"] for b in groups)):
        # A two-way diagram must account for every candidate in the joint menu.
        return None
    return dict(policy=method, champion=edges[0]["champion"], branches=groups, common=sorted(shared))


def previews(config, state=None):
    state = state or context(config)
    methods = {m: candidate(state, config, m)[0] for m in ("catalog", "league")}
    for m in ("league", "catalog"):
        branches = split(state, config, m, methods[m])
        if branches:
            return dict(methods=methods, split=branches)
    return dict(methods=methods, split=None)


def revealed_roles(config):
    state = context(config)
    if not state["historical"] or len(state["games"][-1]) != 16:
        raise ValueError("Reopen the recorded turn-16 window to see assigned lanes.")
    g = REPLAYS[state["id"]]
    return {
        team: {r: x[:2] for r, x in (matched_roles(g, team, PLAYERS) or {}).items()}
        for team in (g["first"], g["second"])
    }


def evaluate(row, pairs, game, records=PLAYERS):
    """Use later picks and roles only after freezing the candidate set."""
    fourth = game["actions"][16]
    final = tuple(sorted((fourth, game["actions"][19])))
    reviewed = []
    for seat, team in [("F", game["first"]), ("S", game["second"])]:
        published = matched_roles(game, team, records)
        for entry in row[seat]["permissions"]:
            actual = None
            if published:
                actual = next(
                    role for role, values in published.items() if values[1] == entry["champion"]
                )
            reviewed.append(
                {**entry, "actual": actual, "correct": actual == entry["role"] if actual else None}
            )
    return dict(
        supported=row["supported"],
        roles=reviewed,
        candidates=len(row["names"]),
        fourthHit=fourth in row["names"],
        pairHit=row["supported"] and final in pairs,
        allCandidates=row["S"]["fourths"],
        ties=any(len(row[s]["options"]) > 1 for s in "FS"),
        opponentTies=len(row["S"]["options"]) > 1,
        pairs=row["S"]["menu"],
        common=row["S"]["common"],
        combinedOnly=row["S"]["combinedOnly"],
    )


def summarize(rows, method):
    records = [x["results"][method] for x in rows]
    supported = [r for r in rows if r["results"][method]["supported"]]
    roles = [a for r in records for a in r["roles"]]
    return dict(
        windows=len(rows),
        series=len({x["series"] for x in rows}),
        supported=len(supported),
        supportedSeries=len({x["series"] for x in supported}),
        retreats=sum(
            r["results"]["strict"]["supported"] and not r["results"][method]["supported"] for r in rows
        ),
        candidates=sum(x["candidates"] for x in records),
        allCandidates=sum(x["allCandidates"] for x in records),
        fourthHits=sum(x["fourthHit"] for x in records),
        pairHits=sum(x["pairHit"] for x in records),
        approvals=len(roles),
        correct=sum(x["correct"] is True for x in roles),
        unlabeled=sum(x["correct"] is None for x in roles),
        ties=sum(x["ties"] for x in records),
        opponentTies=sum(x["opponentTies"] for x in records),
        combinedOnly=sum(x["combinedOnly"] for x in records),
        variablePairs=sum(x["pairs"] - x["common"] for x in records),
    )


@lru_cache(maxsize=1)
def audit():
    windows = sorted(
        cases() + [g for g in holdout_cases() if g["first"] == "Cloud9"], key=lambda g: g["id"]
    )
    frozen = []
    for case in windows:
        config = {"id": case["id"]}
        state = context(config)
        frozen.append((case, {name: candidate(state, config, name) for name in POLICIES}))
    rows = []
    for case, methods in frozen:
        game = REPLAYS[case["id"]]
        rows.append(
            dict(
                id=case["id"],
                date=case["at"][:10],
                opponent=case["opponent"],
                series=case["series"],
                game=case["game"],
                playoffs=case["id"] >= len(ARCHIVE),
                actual=[game["actions"][16], game["actions"][19]],
                results={m: evaluate(row, pairs, game) for m, (row, pairs) in methods.items()},
            )
        )
    groups = {
        "all": rows,
        "regular": [r for r in rows if not r["playoffs"]],
        "playoffs": [r for r in rows if r["playoffs"]],
    }
    return dict(
        totals={group: {m: summarize(data, m) for m in POLICIES} for group, data in groups.items()},
        rows=rows,
    )


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, ensure_ascii=False))
