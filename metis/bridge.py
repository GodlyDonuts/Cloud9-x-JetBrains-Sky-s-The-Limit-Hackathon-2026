"""Use public picks to identify where a frozen roster assumption needs human review."""

from functools import lru_cache
from itertools import permutations
import json
from pathlib import Path

from .catalog import LANES, ROLES
from .draft import ARCHIVE, completions, picks, scout
from .players import enrich


def opening_approvals(state, config):
    """Minimum inferred role exceptions restricted to champions already visible.

    An explicit coach veto takes priority. Preserve the unshown pools. Offer the
    union of all minimum-size repairs so a visible flex remains a flex.
    The final match assignment is never a feature.
    """
    prefix = state["games"][-1]
    if len(prefix) != 16:
        return []
    blocked = set(state["locked"]).union(prefix)
    suggestions = []
    for team in "FS":
        group = state["scouts"][team]
        opened = picks(prefix, "F" if group["team"] == state["first"] else "S")
        pool = state["pools"][team]
        if completions(opened, pool, blocked):
            continue
        overrides = config.get("edits", {}).get(team, {})
        options = {}
        for mapping in permutations(ROLES, len(opened)):
            required = tuple((role, c) for role, c in zip(mapping, opened) if c not in pool[role])
            if (
                not required
                or required in options
                or any(
                    role not in LANES[c] or overrides.get(role, {}).get(c) is False
                    for role, c in required
                )
            ):
                continue
            proposed = {r: cs.copy() for r, cs in pool.items()}
            for r, c in required:
                proposed[r].append(c)
            n = len(completions(opened, proposed, blocked))
            if n:
                options[required] = n
        if not options:
            continue
        size = min(map(len, options))
        chosen = sorted(set().union(*(x for x in options if len(x) == size)))
        suggestions.extend(
            dict(
                seat=team,
                role=role,
                champion=c,
                player=group["lineup"][role],
                games=group["played"][role][c],
                choices=sum(len(x) == size for x in options),
            )
            for role, c in chosen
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
