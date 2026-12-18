"""Rebuild the offline closing score archive from pinned public draft inputs."""

from __future__ import annotations

import argparse
from base64 import b85encode
import json
from lzma import FORMAT_RAW, compress
from math import fsum
from pathlib import Path
from time import perf_counter

from metis.anticipate import INDEX, Ranking, boundary, source
from metis.closing import Chronology
from metis.closing_data import load, opening
from metis.closing_margin import FILTER, FORMAT, GROUPS, RECORD, _decode, board_rankings
from metis.closing_trial import DATA, WEIGHTS, case, choice, coefficients
from metis.closing_view import CLOUD9, FORECAST
from metis.draft import REPLAYS, prior_seats, snapshot
from metis.lab import context
from metis.patches import roster
from metis.role_transfer import file_sha256, object_sha256


def verify_board(board, version, expected, values):
    # Verify the original implementation independently of the explanatory path.
    if object_sha256(case(board, version)) != object_sha256(expected):
        raise ValueError(f"The forecast changed for {expected['ref']}.")
    # Recreate the frozen scorer's full ordering, including every score below
    # the two published names. The grouped totals never decide a rank.
    scores = {
        c: fsum(a * b for a, b in zip(version["weights"], features))
        for c, features in zip(board.options, board.matrix())
    }
    scored = sorted(scores.items(), key=lambda row: (-row[1], row[0]))
    if scored != [(c, score) for c, score, _ in values]:
        raise ValueError(f"The full ranking changed for {expected['ref']}.")
    names = [name for name, _, _ in values]
    if (
        len(names) != expected["candidates"]
        or object_sha256(sorted(names)) != expected["pool"]
        or names[:2] != expected["tips"]["model"]
    ):
        raise ValueError(f"The explanation does not match {expected['ref']}.")


def cloud_rows(model, archive):
    records, clubs = source()
    history = Chronology(records)
    engine = Ranking()
    version = model["versions"][-1]
    for record in archive["rows"]:
        index = record["id"]
        games = snapshot(index)
        games[-1] = REPLAYS[index]["actions"][:17]
        state = context(dict(id=index, games=games))
        prior = prior_seats(index)
        op, _ = boundary(state, prior, clubs)
        board = history.view(op)
        allowed = roster(state["patch"])
        board.options = [c for c in board.options if c in allowed]
        values = board_rankings(board, version["weights"])
        verify_board(board, version, record["forecast"]["row"], values)
        if object_sha256(engine.run(state, prior)) != object_sha256(record["forecast"]):
            raise ValueError(f"The local replay changed for c{index}.")
        yield f"c{index}", values


def trial_rows(snapshots, model, forecast):
    base, _ = load(snapshots, 2024)
    dev, _ = load(snapshots)
    target, _ = load(snapshots, targets=True)
    history = Chronology([*base, *dev, *target])
    existing = [
        row
        for group in target
        if group.best_of != 1
        for row in (opening(group, i) for i in range(len(group.maps)))
    ]
    for i, (op, frozen) in enumerate(zip(existing, forecast["rows"], strict=True)):
        version = choice(model, op.cutoff)
        board = history.view(op)
        values = board_rankings(board, version["weights"])
        expected = {k: v for k, v in frozen.items() if k != "series"}
        verify_board(board, version, expected, values)
        yield f"t{i}", values


def encode(rows):
    names = sorted({c for values in rows.values() for c, _, _ in values})
    ids = {c: i for i, c in enumerate(names)}
    data = {}
    for key, values in rows.items():
        raw = b"".join(RECORD.pack(ids[c], score, *parts) for c, score, parts in values)
        # Transpose bytes to group like positions of similar numeric values.
        planes = b"".join(raw[j :: RECORD.size] for j in range(RECORD.size))
        packed = b85encode(compress(planes, format=FORMAT_RAW, filters=[FILTER]))
        data[key] = packed.decode("ascii")
        if _decode(data[key], names) != tuple(values):
            raise ValueError(f"Packed scores changed for {key}.")
    return dict(
        format=FORMAT,
        bindings=dict(
            trial=FORECAST,
            cloud9=CLOUD9,
            history=INDEX,
            weights=WEIGHTS,
            groups=object_sha256(GROUPS),
        ),
        champions=names,
        rows=data,
    )


def check_reference(rows):
    """Require exact candidate order, even across numeric runtime changes."""
    from math import isfinite
    from metis.closing_margin import _archive, _row

    if set(_archive()[1]) != set(rows):
        raise ValueError("The stored fixture inventory changed.")
    count, worst = 0, 0.0
    for key, actual in rows.items():
        for new, old in zip(actual, _row(key), strict=True):
            if new[0] != old[0]:
                raise ValueError(f"Rank changed on {key}.")
            for a, b in zip((new[1], *new[2]), (old[1], *old[2]), strict=True):
                error = abs(a - b)
                if not isfinite(error) or error > 1e-12:
                    raise ValueError(f"Score drift on {key} for {new[0]}.")
                worst = max(worst, error)
            count += 1
    return count, worst


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshots", type=Path)
    parser.add_argument("output", type=Path, nargs="?")
    parser.add_argument(
        "--check", action="store_true", help="Compare all ranks to the bundled archive."
    )
    args = parser.parse_args()
    if args.check == bool(args.output):
        parser.error("Choose either --check or a fresh output path.")
    if args.output and args.output.exists():
        parser.error("Use a new path to preserve the previous archive.")
    start = perf_counter()
    model = coefficients()
    forecast = json.loads((DATA / "closing-forecasts.json").read_bytes())
    archive = json.loads((DATA / "closing-lcs.json").read_bytes())
    if object_sha256(forecast) != FORECAST or object_sha256(archive) != CLOUD9:
        raise ValueError("Use the frozen turn-17 studies.")
    local = dict(cloud_rows(model, archive))
    trial = dict(trial_rows(args.snapshots, model, forecast))
    if len(local) != 78 or len(trial) != 420:
        raise ValueError("The replay inventory changed.")
    if args.check:
        count, maximum = check_reference({**local, **trial})
        print(
            f"{count} exact ranks across {len(local) + len(trial)} drafts. "
            f"Largest absolute score or group change {maximum:.3g}."
        )
        return
    product = encode({**local, **trial})
    with args.output.open("x", encoding="utf-8") as out:
        json.dump(
            product, out, ensure_ascii=False, separators=(",", ":"), sort_keys=True
        )
        out.write("\n")
    print(
        f"Verified {len(local)} Cloud9 and {len(trial)} trial rows in "
        f"{perf_counter() - start:.2f}s"
    )
    print(f"{args.output.stat().st_size} bytes")
    print("SHA-256", file_sha256(args.output))


if __name__ == "__main__":
    main()
