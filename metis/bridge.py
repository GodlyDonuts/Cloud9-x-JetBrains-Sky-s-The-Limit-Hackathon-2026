"""Use public picks to identify where a frozen roster assumption needs human review."""

from functools import lru_cache
from itertools import permutations
import json
from pathlib import Path

from .catalog import LANES, ROLES
from .draft import ARCHIVE, completions, picks, scout
from .players import enrich


def minimal_repairs(opened, pool, blocked, overrides, allowed):
    """All least-permissive ways to seat public picks and still finish a five.

    The set of new edges is the unit of comparison. Two placements that
    require the same permission yield just one candidate. An empty tuple
    inside the result means no permission is needed. No results means the
    public picks alone cannot solve the problem.
    """
    if completions(opened, pool, blocked):
        return ((),)
    options = set()
    for mapping in permutations(ROLES, len(opened)):
        needed = tuple(sorted((r, c) for r, c in zip(mapping, opened) if c not in pool[r]))
        if (
            not needed
            or needed in options
            or any(
                r not in allowed.get(c, ()) or overrides.get(r, {}).get(c) is False for r, c in needed
            )
        ):
            continue
        # This particular assignment must leave two different available
        # champions for the two free roles. No unshown edge may be added.
        left, right = (r for r in ROLES if r not in mapping)
        a = set(pool[left]) - blocked
        b = set(pool[right]) - blocked
        if a and b and len(a | b) >= 2:
            options.add(needed)
    minimum = min(map(len, options), default=None)
    return tuple(sorted(x for x in options if len(x) == minimum))


def opening_approvals(state, config):
    """Union of minimum catalog repairs, limited to the visible champions."""
    prefix = state["games"][-1]
    if len(prefix) != 16:
        return []
    blocked = set(state["locked"]).union(prefix)
    suggestions = []
    for team in "FS":
        group = state["scouts"][team]
        opened = picks(prefix, "F" if group["team"] == state["first"] else "S")
        options = minimal_repairs(
            opened, state["pools"][team], blocked, config.get("edits", {}).get(team, {}), LANES
        )
        suggestions.extend(
            dict(
                seat=team,
                role=role,
                champion=c,
                player=group["lineup"][role],
                games=group["played"][role][c],
                choices=len(options),
            )
            for role, c in sorted(set().union(*options))
        )
    return suggestions


FORECAST = Path(__file__).with_name("public") / "reserves.json"
ALIAS = {"top": "Top", "mid": "Mid", "jng": "Jungle", "bot": "Bot", "sup": "Support"}


@lru_cache(maxsize=1)
def slate():
    """Supply the pre-cutoff side of each card only, including older draft context."""
    raw = json.loads(FORECAST.read_text(encoding="utf8"))
    cards = []
    for card in raw["scout_cards"]:
        team = card["team"]
        club = enrich(scout(team, ARCHIVE))
        queue = []
        for item in card["queue"]:
            entry = item["before"]
            name = entry["champion"]
            role = ALIAS[entry["role"]]
            player = entry["player"]
            seen = []
            for g in club["games"]:
                position = g["players"][role]
                if position[0].casefold() != player or position[1] != name:
                    continue
                seen.append(
                    dict(
                        at=g["at"],
                        game=g["game"],
                        patch=g["patch"],
                        seat=g["seat"],
                        vs=g["vs"],
                        order=g["picks"],
                        reference=g["reference"],
                        player=position[0],
                    )
                )
            handle = seen[-1]["player"] if seen else player
            queue.append(dict(**entry, lane=role, handle=handle, prior=seen))
        cards.append(dict(team=team, queue=queue, priorPatches=card["prior_patches"]))
    return dict(
        cutoff=raw["cutoff"],
        registered=raw["registered_candidates"],
        slots=raw["slots_per_team"],
        cards=cards,
        digest=raw["forecast_sha256"],
    )
