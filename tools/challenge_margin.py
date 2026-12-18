"""Rebuild the score contrasts on the 2026 replication from earlier records."""

from __future__ import annotations

import argparse
import json
from math import isfinite
from pathlib import Path

from metis.challenge_records import FORECAST, games, records
from metis.closing import Chronology
from metis.closing_data import opening
from metis.closing_margin import GROUPS, board_rankings
from metis.closing_trial import WEIGHTS, case, coefficients
from metis.role_transfer import file_sha256, object_sha256
from tools.challenge_data import prior, targets
from tools.closing_margin import encode


def comparison_rows(calendar, snapshots, earlier):
    records()
    groups = targets(calendar, snapshots)
    outside = prior(earlier, snapshots)
    actual = [(s, i) for s in groups for i in range(len(s.board.maps))]
    h = Chronology([*outside, *(s.board for s in groups if not s.draft_issue)])
    version = coefficients()["versions"][-1]
    for (s, i), (key, f, d, _) in zip(actual, games(), strict=True):
        if (
            s.ref != f["ref"]
            or s.draft_issue != f["draftIssue"]
            or s.board.maps[i].ref != d["ref"]
        ):
            raise ValueError("The schedule changed.")
        if s.draft_issue:
            continue
        board = h.view(opening(s.board, i))
        proposed = case(board, version)
        proposed.pop("transfer")
        if (
            object_sha256(proposed) != object_sha256(d["state"])
            or h.games != d["history"]
        ):
            raise ValueError(f"Different evidence in {key}.")
        values = board_rankings(board, version["weights"])
        if [c for c, _, _ in values] != d["order"]:
            raise ValueError(f"Rank changed in {key}.")
        yield key, values


def verify(key, values):
    from metis.closing_margin import _row

    maximum = 0.0
    for left, right in zip(values, _row(key), strict=True):
        if left[0] != right[0]:
            raise ValueError(f"Rank changed in {key}.")
        for x, y in zip((left[1], *left[2]), (right[1], *right[2]), strict=True):
            delta = abs(x - y)
            if not isfinite(delta) or delta > 1e-12:
                raise ValueError(f"Score drift in {key}.")
            maximum = max(maximum, delta)
    return maximum


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("calendar", type=Path)
    parser.add_argument("snapshots", type=Path)
    parser.add_argument("earlier", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output", type=Path)
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.output and args.output.exists():
        parser.error("Use a new output file.")
    rows = dict(comparison_rows(args.calendar, args.snapshots, args.earlier))
    print("Verified", sum(map(len, rows.values())), "ranks in", len(rows), "drafts")
    if len(rows) != 725:
        raise ValueError("Incomplete rank breakdown.")
    if args.check:
        print(
            "Maximum absolute score or group drift",
            max(verify(k, v) for k, v in rows.items()),
        )
        return
    result = encode(rows)
    result["bindings"] = dict(
        forecasts=FORECAST, groups=object_sha256(GROUPS), weights=WEIGHTS
    )
    with args.output.open("x", encoding="utf-8") as out:
        json.dump(
            result, out, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        )
        out.write("\n")
    print("SHA-256", file_sha256(args.output))


if __name__ == "__main__":
    main()
