"""Cross-check the complete fifth-pair frontier with the standalone Kotlin replay.

python3 -m tools.check_reuse | java -jar reuse.jar > result.tsv
python3 -m tools.check_reuse result.tsv
"""

import argparse
from pathlib import Path

from metis.fifth import OWN, AWAY, domain, check_roles
from metis.relay import exercise, fifth_rules
from tools.profile_fifth import BOOK
from tools.verify_fifth import Audit, BAN, FOUR, K, swaps

OPENINGS = sorted(FOUR, key=lambda rows: (set(rows) != set(BOOK[:4]), rows))
LINES = {
    "film": ("Gnar", "Jax", BAN[0], K, BAN[1], "Skarner"),
    "edit": ("Gnar", "Jax", BAN[0], "Kennen", BAN[1], "Skarner"),
}


def inputs():
    study = exercise(fifth_rules(1))
    check_roles(study)
    yield from domain(study).items()
    yield "free", sorted(set(study.free) - {"Annie"})
    yield "owner", OWN
    yield "liquid", AWAY
    yield "bans", BAN
    for job in ("start", "zone", "reset", "anchor", "reach"):
        yield job, sorted(n for n, roles in study.tags.items() if job in roles)
    for index, rows in enumerate(OPENINGS):
        yield f"book-{index}", [name for pair in rows for name in pair]
    for label, moves in LINES.items():
        yield f"line-{label}", moves


def follows(a, moves):
    """All pairs that pass this one line with Annie's start credit removed."""
    third, *bans, fourth = moves
    last = a.ends[third, fourth].difference(bans)
    results = set()
    for pair, (start, reach) in a.profile.items():
        remaining = last.difference(pair)
        if start < 3 or not remaining or not set(moves).isdisjoint(pair):
            continue
        if all(
            start - 1 > resets or reach > anchors
            for resets, anchors in (a.foes[third, fourth, n] for n in remaining)
        ):
            results.add(pair)
    return results


def verify(path):
    from tools.verify_fifth import reuse

    rows = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        key, *names = line.split("\t")
        if key in rows or len(names) != len(set(names)):
            raise ValueError(f"Repeated result for {key}")
        rows[key] = names
    a = Audit(1)
    counts = tuple(map(int, rows.pop("coverage")))
    if counts != (len(a.cards), len(a.ends), 502320, 171000):
        raise ValueError(f"Review coverage counts {counts}")
    print(
        f"{counts[0]} pairs · {counts[1]} orders · {counts[2]:,} histories · {counts[3]:,} positions"
    )
    for index, opening in enumerate(OPENINGS):
        old = swaps(a, opening)
        new = reuse(a, opening)
        tested = set(rows.pop(f"book-{index}"))
        if tested != {"|".join(pair) for pair in old | new}:
            raise ValueError(f"Checker disagreement for opening {opening}")
        print(f"{len(old)} disjoint + {len(new)} reusing a champion · {sorted(new)}")
    for label, moves in LINES.items():
        tested = set(rows.pop("line-" + label))
        available = follows(a, moves)
        if tested != {"|".join(pair) for pair in available}:
            raise ValueError(f"Checker disagreement on {label}")
        old, new = swaps(a, OPENINGS[0]), reuse(a, OPENINGS[0])
        if not available.isdisjoint(OPENINGS[0]):
            raise ValueError(f"An original pair still covers {label}")
        print(
            f"Annie follows · {label} · {len(old & available)} disjoint + {len(new & available)} reusing a champion"
        )
    if rows:
        raise ValueError("Unexpected rows in checker output")
    print("Independent Kotlin replay agrees with the Python certificates.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("result", type=Path, nargs="?")
    args = parser.parse_args()
    if args.result:
        verify(args.result)
    else:
        for key, names in inputs():
            print(key, *names, sep="\t")
