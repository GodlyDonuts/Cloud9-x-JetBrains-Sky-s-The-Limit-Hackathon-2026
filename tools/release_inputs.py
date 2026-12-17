"""Project frozen counts for interactive, outcome-free recomputation on one draft.

Use with the pinned public files from docs/RELEASE.md. The current game's
picks, player roles, second bans and result have no place in this projection.
The whole archive includes later games with their own earlier histories.
"""

from __future__ import annotations

import argparse
from math import expm1
from pathlib import Path

from metis.ban_release import HISTORY, History
from tools.release_audit import (
    EVENTS,
    canonical,
    checksum,
    inputs,
    make_forecasts,
    ordered,
    prediction_bytes,
)

LOCK = "789d83d525d5866e01d836b8891c75095cc9deb5f0d0391c5e28f0823b116772"


def project(directory):
    fitted, domestic, tournaments, coverage = inputs(directory)
    frozen = make_forecasts(fitted, domestic, tournaments, coverage)
    if checksum(prediction_bytes(frozen)) != LOCK:
        raise ValueError("Recompute the locked predictions before exporting inputs.")
    cells = []
    for event in EVENTS:
        current = ordered([s for s in tournaments if s[0].opening.league == event])
        history = History([*domestic, *current])
        for series in current:
            history.advance(series[0].opening.at)
            for i, g in enumerate(series[1:], 1):
                snapshot = history.view(g.opening)
                names = snapshot.candidates(g.opening, series[:i])
                for seat in (0, 1):
                    original = frozen["rows"][len(cells)]
                    if (original["ref"], original["seat"], original["universe"]) != (
                        g.opening.ref,
                        seat,
                        list(names),
                    ):
                        raise ValueError("The replay order changed.")
                    matrix = snapshot.table(g.opening, series[:i], seat, names)
                    cells.append(
                        {
                            "ref": g.opening.ref,
                            "seat": seat,
                            "counts": {
                                name: [round(expm1(x)) for x in row[: len(HISTORY)]]
                                + list(row[len(HISTORY) :])
                                for name, row in zip(names, matrix, strict=True)
                            },
                        }
                    )
    if len(cells) != len(frozen["rows"]):
        raise ValueError("Missing frozen scenarios.")
    return b"[\n" + b",\n".join(canonical(r).rstrip() for r in cells) + b"\n]\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    raw = project(args.directory)
    args.output.write_bytes(raw)
    print(checksum(raw))
