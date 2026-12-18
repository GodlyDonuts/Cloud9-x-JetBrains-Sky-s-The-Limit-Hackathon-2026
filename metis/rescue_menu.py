"""Translate the optional June role grant into a short draft instruction.

Prepare fixed assignments before Liquid picks fourth. On seeing that pick,
choose one assignment without seeing their last. Require success for every
remaining last pick and an actual legal response for the opponent.
"""

from .catalog import ROLES
from .draft import validate
from .whole_book import hitting_sets, ids


def signature(pair, job):
    return (
        tuple(pair),
        job["mode"],
        tuple(job["mapping"][role] for role in ROLES),
        job["solo"],
        job["holder"],
        job["mover"],
    )


def attach_menus(audit, extra, sessions, *, first, second, fourth):
    """Find every inclusion-minimal cover, also fixing the chosen timing drill.

    A card is one lineup, role mapping and set of map jobs. One bit per card.
    The terminal tests are *intersected* within a fourth, never optimized
    separately. The partial result deliberately preserves missing fourths.
    """
    rows = audit.branches(second, extra)
    cards = {}
    index = {}
    clauses = {}
    scout = audit.base.s["scouts"]["F"]
    for pick, choices in rows.items():
        clause = 0
        for route, tests in choices:
            if not tests or any(tests.values()):
                continue
            for job in route.seats:
                key = signature(route.pair, job)
                if key not in index:
                    i = index[key] = len(index)
                    cards[i] = dict(
                        pair=route.pair,
                        assignment=job,
                        tools=route.tags,
                        starts={
                            r: scout["played"][r][job["mapping"][r]] for r in ROLES
                        },
                        together=sum(
                            set(route.pair).issubset(g["picks"]) for g in scout["games"]
                        ),
                        answers={},
                    )
                i = index[key]
                clause |= 1 << i
                cards[i]["answers"][pick] = sorted(tests)
        clauses[pick] = clause

    frontier = hitting_sets(clauses.values())
    shortest = min((mask.bit_count() for mask in frontier), default=None)
    report = dict(
        minimum=shortest,
        choices=len(cards),
        alternatives=sum(mask.bit_count() == shortest for mask in frontier),
        missing=sorted(pick for pick, clause in clauses.items() if not clause),
    )
    if not frontier:
        if sessions:
            raise AssertionError("Do not send an uncovered branch to practice.")
        return report

    for session in sessions:
        play = session["play"]
        pin = index[signature(play["pair"], play["assignments"][0])]
        bit = 1 << pin
        if not clauses[fourth] & bit:
            raise AssertionError("Timing drill cannot answer the target fourth.")
        # Pinning a specific drill may require an extra card. Re-solve the
        # residual clauses to retain every shortest extension of this drill.
        residual = hitting_sets(c for c in clauses.values() if not c & bit)
        chosen = cards[pin]["assignment"]["mapping"]

        def rank(mask):
            other = [cards[i] for i in ids(mask)]
            return (
                len(other),
                sum(0 in a["starts"].values() for a in other),
                sum(
                    a["assignment"]["mapping"][role] != chosen[role]
                    for a in other
                    for role in ROLES
                ),
                -sum(len(a["answers"]) for a in other),
                -sum(sum(a["starts"].values()) for a in other),
                ids(mask),
            )

        best = min(residual, key=rank)
        order = [pin, *ids(best)]
        assigned = {i: {} for i in order}
        for pick, clause in clauses.items():
            # Save the pinned drill for the named trigger if possible.
            priority = order if pick == fourth else [*order[1:], pin]
            i = next(i for i in priority if clause & (1 << i))
            lasts = cards[i]["answers"][pick]
            for last in lasts:
                suffix = [first, second, pick, *cards[i]["pair"], last]
                validate(audit.state["games"][:-1] + [audit.base.prefix + suffix])
            assigned[i][pick] = lasts

        session["menu"] = dict(
            minimum=len(order),
            alternatives=sum(m.bit_count() == best.bit_count() for m in residual),
            terminals=sum(
                len(lasts) for rows in assigned.values() for lasts in rows.values()
            ),
            cards=[
                dict(
                    **{k: v for k, v in cards[i].items() if k != "answers"},
                    use=assigned[i],
                    covers=sorted(cards[i]["answers"]),
                    necessary=sorted(
                        pick
                        for pick, clause in clauses.items()
                        if (clause & (bit | best)) == (1 << i)
                    ),
                )
                for i in order
            ],
        )
    return report
