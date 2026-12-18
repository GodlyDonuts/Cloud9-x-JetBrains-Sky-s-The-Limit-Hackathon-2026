"""Exact role allocation under shared Hard Fearless locks."""

from collections import deque
from collections.abc import Iterable, Mapping

from .catalog import ROLES


def reserve(ours: Mapping[str, Iterable[str]], theirs: Mapping[str, Iterable[str]],
            locked: Iterable[str], games: int) -> dict:
    """Solve for all future slots and show the effect of one additional loss.

    Game numbers in the result start at one within the requested future window.
    The declared role pools apply unchanged to every game in that window.
    """
    if type(games) is not int or not 1 <= games <= 5:
        raise ValueError("games must be an integer from 1 to 5")
    roles = [(side, role) for side in ("ours", "theirs") for role in ROLES]
    for side, pools in (("ours", ours), ("theirs", theirs)):
        if not isinstance(pools, Mapping) or set(pools) != set(ROLES):
            raise ValueError(f"{side} must have exactly these role keys: {', '.join(ROLES)}")

    declared = {
        (side, role): _champions(pools[role])
        for side, pools in (("ours", ours), ("theirs", theirs))
        for role in ROLES
    }
    locked = _champions(locked)
    slots = [(game, side, role) for game in range(1, games + 1) for side, role in roles]
    choices = [tuple(sorted(declared[side, role] - locked)) for _, side, role in slots]
    owners = {}
    earliest_failure = None
    for index, (game, _, _) in enumerate(slots):
        if not _augment(index, choices, owners, blocked=None, seen=set()):
            if earliest_failure is None:
                earliest_failure = game

    required = len(slots)
    result = {
        "games": games,
        "required": required,
        "matched": len(owners),
        "feasible": len(owners) == required,
        "earliest_failure": earliest_failure,
        "assignments": [],
        "shortfall": None,
        "critical": [],
        "repairs": _no_repairs(),
    }

    if not result["feasible"]:
        result["shortfall"], result["repairs"] = _explain(
            slots, choices, owners, declared, locked, blocked=None,
            reduce_to_games=earliest_failure - 1,
        )
        return result

    assignments = [{"game": game, "ours": {}, "theirs": {}} for game in range(1, games + 1)]
    for champion, index in sorted(owners.items(), key=lambda item: item[1]):
        game, side, role = slots[index]
        assignments[game - 1][side][role] = champion
    result["assignments"] = assignments

    # Unmatched champions already have a full allocation that avoids them.
    for champion in sorted(owners):
        remaining = owners.copy()
        displaced = remaining.pop(champion)
        if not _augment(displaced, choices, remaining, blocked=champion, seen=set()):
            shortfall, repairs = _explain(
                slots, choices, remaining, declared, locked, blocked=champion,
                reduce_to_games=games - 1,
            )
            result["critical"].append({
                "champion": champion,
                "first_failure": games,
                "shortfall": shortfall,
                "repairs": repairs,
            })
    return result


def _champions(names):
    if isinstance(names, (str, bytes)) or not isinstance(names, Iterable):
        raise ValueError("champion pools and locks must be iterables of nonblank strings")
    result = set()
    for name in names:
        if not isinstance(name, str) or not name or name.strip() != name:
            raise ValueError("champion names must be nonblank strings without outer whitespace")
        result.add(name)
    return result


def _augment(index, choices, owners, blocked, seen):
    """Move owners along an alternating path ending in a free champion."""
    for champion in choices[index]:
        if champion == blocked or champion in seen:
            continue
        seen.add(champion)
        previous = owners.get(champion)
        if previous is None or _augment(previous, choices, owners, blocked, seen):
            owners[champion] = index
            return True
    return False


def _no_repairs():
    return {
        "unlock": [],
        "add_to_pool": [],
        "new_champion_roles": [],
        "reduce_to_games": None,
    }


def _explain(slots, choices, owners, declared, locked, blocked, reduce_to_games):
    assigned = {index: champion for champion, index in owners.items()}
    reached_slots = set(range(len(slots))) - assigned.keys()
    neighbors = set()
    frontier = deque(sorted(reached_slots))
    while frontier:
        index = frontier.popleft()
        for champion in choices[index]:
            if champion == blocked or champion in neighbors:
                continue
            neighbors.add(champion)
            owner = owners.get(champion)
            if owner is not None and owner not in reached_slots:
                reached_slots.add(owner)
                frontier.append(owner)

    shortage = {
        "slots": [
            {"game": game, "side": side, "role": role}
            for game, side, role in (slots[index] for index in sorted(reached_slots))
        ],
        "champions": sorted(neighbors),
        "deficit": len(reached_slots) - len(neighbors),
    }
    repairs = _no_repairs()
    repairs["reduce_to_games"] = reduce_to_games
    # Any one changed champion can cover at most one extra slot.
    if shortage["deficit"] == 1:
        reached_roles = {(side, role) for _, side, role in
                         (slots[index] for index in reached_slots)}
        repairs["unlock"] = sorted(locked.intersection(
            champion for key in reached_roles for champion in declared[key]
        ))
        repairs["new_champion_roles"] = [
            {"side": side, "role": role}
            for (side, role) in declared if (side, role) in reached_roles
        ]
        usable = _champions_reaching_free(choices, assigned, owners, blocked)
        repairs["add_to_pool"] = [
            {"side": side, "role": role, "champion": champion}
            for (side, role) in declared if (side, role) in reached_roles
            for champion in sorted(usable - declared[side, role])
        ]
    return shortage, repairs


def _champions_reaching_free(choices, assigned, owners, blocked):
    """Walk the alternating graph backwards from unassigned champions."""
    incoming = {}
    for index, pool in enumerate(choices):
        for champion in pool:
            if champion != blocked and assigned.get(index) != champion:
                incoming.setdefault(champion, []).append(index)

    reachable = set(incoming) - owners.keys()
    frontier = deque(sorted(reachable))
    while frontier:
        for index in incoming.get(frontier.popleft(), ()):
            champion = assigned.get(index)
            if champion is not None and champion not in reachable:
                reachable.add(champion)
                frontier.append(champion)
    return reachable
