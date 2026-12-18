"""Draft order, cutoff-safe team evidence and exact role completions."""

import json
from collections import Counter, defaultdict
from itertools import product
from datetime import datetime, timedelta
from pathlib import Path

from .catalog import CHAMPIONS, LANES, ROLES
from .patches import roster

SEATS = "FSFSFSFSSFFSSFSFSFFS"
PICKS = (6, 7, 8, 9, 10, 11, 16, 17, 18, 19)
ARCHIVE = json.loads((Path(__file__).parent / "open/lcs.json").read_text(encoding="utf-8"))


# This track never becomes evidence. Only replay a public prefix and earlier
# locks. The proof and scouting features continue to read ARCHIVE alone.
PLAYOFFS = json.loads((Path(__file__).parent / "open/playoffs.json").read_text(encoding="utf-8"))[
    "games"
]
REPLAYS = ARCHIVE + PLAYOFFS


def holdout_cases():
    return [
        dict(
            id=i + len(ARCHIVE),
            opponent=g["second"] if g["first"] == "Cloud9" else g["first"],
            at=g["at"],
            patch=g["patch"],
            game=g["game"],
            side=team_side(g),
            first=g["first"],
            series=g["series"],
        )
        for i, g in enumerate(PLAYOFFS)
    ]


def picks(actions, seat=None):
    return [c for i, c in enumerate(actions) if i in PICKS and (not seat or SEATS[i] == seat)]


def validate(games):
    """Check shared exclusions even for unfinished drafts. Allow bans to reset."""
    if not isinstance(games, list) or not 1 <= len(games) <= 5:
        raise ValueError("Use one to five games.")
    locked = set()
    for i, game in enumerate(games):
        if not isinstance(game, list) or len(game) > 20 or (i < len(games) - 1 and len(game) != 20):
            raise ValueError("Finish all 20 actions before advancing.")
        if any(c not in CHAMPIONS for c in game):
            raise ValueError("Unknown champion.")
        if len(set(game)) != len(game) or locked.intersection(game):
            raise ValueError("A champion is already picked, banned or series-locked.")
        if i < len(games) - 1:
            locked.update(picks(game))
    return locked


def history(before, patch=None, archive=ARCHIVE):
    # A late start can carry over midnight. Freeze all rows of the series
    # together, with a six-hour buffer for duration and data availability.
    boundary = datetime.fromisoformat(before) - timedelta(hours=6)
    excluded = {
        g["series"]
        for g in archive
        if datetime.fromisoformat(g["at"]) > boundary or (patch and g["patch"] != patch)
    }
    return [g for g in archive if g["series"] not in excluded]


def scout(team, past):
    games = []
    counts, fourth, slots = Counter(), Counter(), Counter()
    for g in past:
        if team not in (g["first"], g["second"]):
            continue
        seat = "F" if g["first"] == team else "S"
        ours = picks(g["actions"], seat)
        faced = picks(g["actions"], "S" if seat == "F" else "F")
        games.append(
            dict(
                at=g["at"],
                game=g["game"],
                patch=g["patch"],
                seat=seat,
                vs=g["second" if seat == "F" else "first"],
                picks=ours,
                faced=faced,
                series=g["series"],
            )
        )
        counts.update(ours)
        if seat == "S":
            fourth[ours[3]] += 1
            slots.update(
                roster(g["patch"])
                - set(g["actions"][:16])
                - {
                    c
                    for h in past
                    if h["series"] == g["series"] and h["game"] < g["game"]
                    for c in picks(h["actions"])
                }
            )
    return dict(team=team, games=games, counts=counts, fourth=fourth, opportunities=slots)


def pool(scouting, opened, minimum=1, edits=None):
    pools = {
        r: {c for c in CHAMPIONS if r in LANES[c] and (scouting["counts"][c] >= minimum or c in opened)}
        for r in ROLES
    }
    for role, changes in (edits or {}).items():
        for name, state in changes.items():
            if name not in CHAMPIONS or role not in ROLES or type(state) is not bool:
                raise ValueError("Invalid role edit.")
            (pools[role].add if state else pools[role].discard)(name)
    return {r: sorted(names) for r, names in pools.items()}


def assignments(opened, pools):
    """Injective mappings. Preserve flex until an actual assignment is needed."""
    if not opened:
        yield {}
        return
    for fixed in assignments(opened[:-1], pools):
        for role in ROLES:
            if role not in fixed and opened[-1] in pools[role]:
                yield {**fixed, role: opened[-1]}


def completions(opened, pools, denied):
    """Collect every feasible two-pick finish, counting distinct role assignments."""
    if len(opened) != 3:
        raise ValueError("The fork starts at three picks each.")
    out = defaultdict(list)
    for assigned in assignments(opened, pools):
        free = [r for r in ROLES if r not in assigned]
        options = [[c for c in pools[r] if c not in denied and c not in opened] for r in free]
        for x, y in product(*options):
            if x != y:
                out[tuple(sorted((x, y)))].append({**assigned, **dict(zip(free, (x, y)))})
    return out


def cases():
    return [
        dict(
            id=i,
            opponent=g["second"],
            at=g["at"],
            patch=g["patch"],
            game=g["game"],
            side=g["side"],
            series=g["series"],
        )
        for i, g in enumerate(ARCHIVE)
        if g["first"] == "Cloud9"
    ]


def team_side(g, team="Cloud9"):
    if team not in (g["first"], g["second"]):
        raise ValueError("Team absent from this game.")
    return g["side"] if g["first"] == team else ("red" if g["side"] == "blue" else "blue")


def second_cases():
    return [
        dict(
            id=i,
            opponent=g["first"],
            at=g["at"],
            patch=g["patch"],
            game=g["game"],
            side=team_side(g),
            series=g["series"],
        )
        for i, g in enumerate(ARCHIVE)
        if g["second"] == "Cloud9"
    ]


def prior_seats(index):
    g = REPLAYS[index]
    return [
        dict(first=x["first"], side=team_side(x))
        for x in REPLAYS
        if x["series"] == g["series"] and x["game"] < g["game"]
    ]


def snapshot(index):
    g = REPLAYS[index]
    prior = [x["actions"] for x in REPLAYS if x["series"] == g["series"] and x["game"] < g["game"]]
    return prior + [g["actions"][:16]]
