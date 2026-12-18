"""Check whether the current picks fit the declared benches."""

from itertools import combinations, permutations

from .catalog import ROLES
from .draft import picks


def _hall_witness(names, eligible):
    for size in range(1, len(names) + 1):
        for group in combinations(range(len(names)), size):
            slots = set().union(*(eligible[i] for i in group))
            if len(slots) < size:
                return [names[i] for i in group], [r for r in ROLES if r in slots]
    raise AssertionError("An unsupported lineup must have a Hall witness.")


def _bench(names, pools, scout):
    eligible = [{role for role in ROLES if name in pools[role]} for name in names]
    feasible = [set() for _ in names]
    cost = len(names)
    additions = set()
    placements = []

    # The draft has at most five picks per team. Enumerating injective
    # placements checks at most 120 cases and also exposes every live flex.
    for placement in permutations(ROLES, len(names)):
        missing = tuple(
            sorted(
                (ROLES.index(role), i)
                for i, role in enumerate(placement)
                if role not in eligible[i]
            )
        )
        if len(missing) < cost:
            cost = len(missing)
            additions.clear()
        if not missing:
            if names:
                placements.append(list(placement))
            for roles, role in zip(feasible, placement):
                roles.add(role)
        elif len(missing) == cost:
            additions.add(missing)

    roles, repairs, witness, slots = {}, [], [], []
    if cost == 0:
        roles = {name: [r for r in ROLES if r in choices] for name, choices in zip(names, feasible)}
    else:
        witness, slots = _hall_witness(names, eligible)
        for option in sorted(additions)[:5]:
            repair = []
            for role_index, pick_index in option:
                role, name = ROLES[role_index], names[pick_index]
                repair.append(
                    dict(
                        role=role,
                        champion=name,
                        starts=scout["played"][role][name],
                        player=scout["lineup"][role],
                        team_starts=scout["counts"][name],
                    )
                )
            repairs.append(repair)

    return dict(
        team=scout["team"],
        picks=names,
        supported=cost == 0,
        roles=roles,
        placements=placements,
        cost=cost,
        repairs=repairs,
        repairCount=len(additions),
        witness=witness,
        slots=slots,
    )


def diagnose(state):
    """Return the role evidence for Cloud9 (F) and its opponent (S)."""
    current = state["games"][-1]
    result = {}
    for bench in "FS":
        scout = state["scouts"][bench]
        seat = "F" if scout["team"] == state["first"] else "S"
        result[bench] = _bench(picks(current, seat), state["pools"][bench], scout)
    return result
