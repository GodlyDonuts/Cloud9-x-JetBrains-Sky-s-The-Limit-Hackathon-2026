"""Retrospective order-statistic checks for the replay, never model inputs.

See docs/ORDER_PROTOCOL.md. Work entirely with two ten-slot V5 anchor arrays.
"""

from collections import Counter
from math import dist
from itertools import product

from .movement import EVENTS, OBJECTIVES, csv_rows

RADII = (2500, 3000, 3500)
CORNERS = tuple(product((0, 15000), repeat=2))


def order(a, b):
    """Strict dominance. A tie at even one rank is inconclusive."""
    if len(a) != 5 or len(b) != 5:
        raise ValueError("Each side needs five distances")
    if all(x < y for x, y in zip(a, b)):
        return 0
    if all(x > y for x, y in zip(a, b)):
        return 1
    return None


def distance_rows(frame, site):
    if len(frame) != 10:
        raise ValueError("Expect ten slots")
    return tuple(
        tuple(dist(p, site) if p is not None else None for p in frame[j : j + 5]) for j in (0, 5)
    )


def lead(values, ordered=True):
    if any(None in side for side in values):
        return None
    return order(*(sorted(s) for s in values)) if ordered else order(*values)


def bounds(early, late, maximum):
    """Bounds on whether the initial trailing team now leads at all ranks.

    Each order statistic is monotone in each argument so independently setting
    all missing slots to opposite endpoints attains both extrema at once.
    """

    def reverses(lo, hi):
        a, b = late[early], late[1 - early]
        return int(
            order(sorted(lo if x is None else x for x in a), sorted(hi if x is None else x for x in b))
            == 1
        )

    return reverses(0, maximum), reverses(maximum, 0)


def notes(directory):
    clocks = {}
    for row in csv_rows(directory / "objective_spawns.csv"):
        if row["event"] not in EVENTS or row["objective"] not in OBJECTIVES:
            continue
        key = f"{row['RiotPlatformGameId']}-{OBJECTIVES[row['objective']]}{row['idx']}"
        if key in clocks:
            raise ValueError("Duplicate spawn clock")
        owner = {"100.0": 0, "200.0": 1, "100": 0, "200": 1, "": None}[row["taken_by"]]
        kill = float(row["kill_s"]) if row["kill_s"] else None
        if kill is None and owner is not None:
            raise ValueError("Objective owner without capture time")
        clocks[key] = (kill, owner)
    return clocks


def clock(key, readout, clocks):
    kill = clocks[key][0]
    return "unknown" if kill is None else "later" if kill > readout else "prior"


def classify(moment, clocks):
    who = lead(distance_rows(moment.cue, moment.site))
    if who is None:
        return None
    after = distance_rows(moment.after, moment.site)
    extreme = max(dist(moment.site, p) for p in CORNERS)
    low, high = bounds(who, after, extreme)
    full = None not in moment.after
    res = dict(
        first=who,
        full=full,
        low=low,
        high=high,
        clock=clock(moment.key, 60 * (moment.minute + 1), clocks),
    )
    if full:
        a, b = sorted(after[who]), sorted(after[1 - who])
        flip = lead(after) == 1 - who
        assert low == high == flip
        res.update(
            flip=flip,
            counts={
                r: ("both" if a[3] <= r else "far")
                if b[3] <= r
                else ("near" if a[3] <= r else "neither")
                for r in RADII
            },
            gap=min(x - y for x, y in zip(a, b)),
        )
    return res


def eligible(moment, check):
    return bool(
        check
        and check.get("flip")
        and check["counts"][3000] == "far"
        and check["clock"] == "later"
        and 60 * (moment.minute + 1) == moment.spawn
    )


def cohort(moments, clocks):
    rows = [(m, classify(m, clocks)) for m in moments if m.complete]
    ordered = [(m, r) for m, r in rows if r]
    full = [(m, r) for m, r in ordered if r["full"]]
    flips = [(m, r) for m, r in full if r["flip"]]

    def totals(seq):
        return dict(
            n=len(seq),
            series=len({m.game.series for m, _ in seq}),
            games=len({m.game.game for m, _ in seq}),
        )

    role = [(m, lead(distance_rows(m.cue, m.site), False)) for m, r in full]
    role = [(m, i) for m, i in role if i is not None]

    def tally(seq, radius):
        counts = Counter(r["counts"][radius] for _, r in seq)
        return {k: counts[k] for k in ("near", "far", "both", "neither")}

    return dict(
        cue=totals(rows),
        ordered=totals(ordered),
        full=totals(full),
        reversals=totals(flips),
        low=sum(r["low"] for _, r in ordered),
        high=sum(r["high"] for _, r in ordered),
        roles=dict(
            ordered=len(role),
            reversals=sum(lead(distance_rows(m.after, m.site), False) == 1 - i for m, i in role),
        ),
        clock={
            k: dict(
                full=sum(r["clock"] == k for _, r in full),
                reversals=sum(r["clock"] == k for _, r in flips),
                split=sum(r["clock"] == k and r["counts"][3000] == "far" for _, r in flips),
            )
            for k in ("later", "prior", "unknown")
        },
        counts={str(r): dict(full=tally(full, r), flips=tally(flips, r)) for r in RADII},
        examples=[m.key for m, r in flips],
        selection=next((m.key for m, r in flips if eligible(m, r)), None),
    )


def summary(moments, clocks):
    return {event: cohort([m for m in moments if m.game.event == event], clocks) for event in EVENTS}
