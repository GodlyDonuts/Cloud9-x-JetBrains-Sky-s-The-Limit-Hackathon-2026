"""Extract a small, adversarial ban problem from the full draft search.

An edge is a *single* Liquid pair. Neither champion can be taken by a
Cloud9 river route, and every such route fails against that pair. A vertex
cover is necessary. Sufficiency is checked separately in the full game.
"""

from dataclasses import replace
from functools import lru_cache
from itertools import combinations

from .catalog import ROLES
from .relay import Exercise, FLEX, Rules, VARIANTS, exercise
from .wave import threats

FIRST = "Ambessa"
FOLLOW = "Kennen"
OPEN = "Taliyah"
REPLY = "Ezreal"


def minimum_covers(edges):
    """All minimal-size ways to touch every link. Empty edges need no bans."""
    if not edges:
        return [()]
    vertices = sorted(set().union(*edges))
    for k in range(1, len(vertices) + 1):
        answers = [
            names
            for names in combinations(vertices, k)
            if all(not set(names).isdisjoint(pair) for pair in edges)
        ]
        if answers:
            return answers


def obstruction(branch, removed=(FIRST, FOLLOW)):
    """Option-independent witnesses after two Liquid threats are off the board."""
    unavailable = branch.mask_of(removed)
    options = [
        r for r in branch.routes if r.mode == "river" and not r.denied & unavailable
    ]
    if not options:
        raise ValueError("No remaining river candidates to test.")
    possible_picks = set().union(*(r.pair for r in options))
    pairs = []
    for first, lasts in sorted(branch.lasts.items()):
        for last, enemy in sorted(lasts.items()):
            if (
                last <= first
                or first in removed
                or last in removed
                or first in possible_picks
                or last in possible_picks
            ):
                continue
            if all(threats(r, enemy, False) for r in options):
                pairs.append((first, last))
    assignments = []
    for edge in pairs:
        assignments.append(
            [
                dict((role, m[role]) for role in ROLES)
                for m in branch.study.replies[branch.third][edge]
            ]
        )
    return dict(
        removed=list(removed),
        edges=pairs,
        seats=assignments,
        covers=minimum_covers(pairs),
        pairs=sorted({r.pair for r in options}),
        routes=len(options),
        top=sorted({seat["mapping"]["Top"] for r in options for seat in r.seats}),
        starts=max(len(r.tags["start"]) for r in options),
        reach=max(len(r.tags["reach"]) for r in options),
    )


def sheet(study):
    """A fixed-schedule graph and the stronger adaptive ban test."""
    branch = study.branch(OPEN, REPLY)
    policy = branch.policy()
    board = obstruction(branch)
    first = policy.options([FIRST])
    vertices = set().union(*board["edges"])
    actions = {name: policy.options([FIRST, name, FOLLOW]) for name in sorted(vertices)}
    return {
        **board,
        "first": first,
        "reply": actions,
        "all": policy.holds(),
        "prefix": study.prefix,
        "bans": [v for v in branch.free if v != FIRST],
    }


@lru_cache(maxsize=1)
def opening():
    return {
        key: sheet(exercise(VARIANTS[key]))
        for key in (
            "zyra",
            "jungle",
            "top",
            "flex",
            "early",
            "early-gragas",
            "early-ksante",
        )
    }


def rewind():
    """Replace exactly the third C9 ban. Keep turns six through twelve fixed."""
    unchanged = Exercise()
    options = sorted((set(unchanged.free) | {unchanged.prefix[4]}) - {OPEN, REPLY})
    report = {}
    for name in options:
        # A banned champion cannot be used as a permission or later ban.
        study = Exercise(
            Rules(early=(4, name), edits=tuple(r for r in FLEX if r[2] != name))
        )
        policy = study.branch(OPEN, REPLY).policy()
        report[name] = dict(
            guarantee=policy.holds(),
            after=None if name == FIRST else policy.options([FIRST]),
        )
    return report


def pivots():
    """Retain Neeko. Replace Viktor with each supported Quid mid, one at a time."""
    rule = VARIANTS["early"]
    base = Exercise(rule)
    choices = sorted(({base.prefix[8]} | set(base.free)) & set(base.pools["S"]["Mid"]))
    outcomes = {}
    for m in choices:
        alt = Exercise(replace(rule, mid=m))
        if OPEN not in alt.openers:
            outcomes[m] = None
            continue
        policy = alt.branch(OPEN, REPLY).policy()
        outcomes[m] = dict(guarantee=policy.holds(), after=policy.options([FIRST]))
    return outcomes
