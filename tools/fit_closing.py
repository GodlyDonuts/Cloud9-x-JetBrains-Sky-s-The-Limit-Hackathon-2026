"""Train only from historical development leagues. Target loading is absent."""

from __future__ import annotations

import argparse
from datetime import datetime
import json
from pathlib import Path
from time import perf_counter

from metis.closing import Chronology, FEATURES, METHODS
from metis.closing_data import load, opening
from metis.role_transfer import object_sha256

DATES = tuple(datetime(2025, m, 1) for m in (1, 3, 5, 7, 9))
DECAY = 0.4
PENALTY = 12.0


def design(rows, stream=Chronology, features=FEATURES):
    """Flatten variable-sized choice sets. Missing choices remain in evaluation."""
    import numpy as np

    cursor = 0
    total = sum(len(s.maps) for s in rows)
    matrix = np.empty((total * 180, len(features)), dtype=np.float32)
    history = stream(rows)
    records = []
    started = perf_counter()
    for series in rows:
        for i, g in enumerate(series.maps):
            op = opening(series, i)
            board = history.view(op)
            names = board.options
            end = cursor + len(names)
            if end > len(matrix):
                raise ValueError("More options than reserved matrix space.")
            if names:
                matrix[cursor:end] = list(board.matrix())
            controls = board.controls() if g.at.year == 2025 else {}
            records.append(
                dict(
                    ref=g.ref,
                    league=g.league,
                    cutoff=op.cutoff,
                    ready=series.ready,
                    cursor=cursor,
                    end=end,
                    chosen=cursor + names.index(g.picks[1][-1])
                    if g.picks[1][-1] in names
                    else None,
                    controls=controls,
                    choices=names if g.at.year == 2025 else (),
                    answer=g.picks[1][-1],
                )
            )
            cursor = end
            if len(records) % 500 == 0:
                print(
                    f"Designed {len(records)}/{total} in {perf_counter() - started:.1f}s",
                    flush=True,
                )
    return matrix[:cursor], records


def fit(matrix, records, date, init=None, penalty=PENALTY, decay=DECAY):
    """Listwise conditional logit with one observed action per historical set."""
    import numpy as np
    from scipy.optimize import minimize

    active = [r for r in records if r["ready"] <= date and r["chosen"] is not None]
    if not active:
        raise ValueError("At least one resolved earlier training map is required.")
    starts = np.array([r["cursor"] for r in active])
    ends = np.array([r["end"] for r in active])
    observed = np.array([r["chosen"] for r in active])
    # Active groups need not be contiguous. Ineligible groups get zero
    # contribution even when their clock puts them between eligible rows.
    weights = np.array([decay if r["cutoff"].year == 2024 else 1.0 for r in active])
    length = ends - starts
    segment = np.repeat(np.arange(len(active)), length)
    # Filtering groups just once avoids contribution from future rows.
    X = np.concatenate(
        [matrix[a:b] for a, b in zip(starts, ends)], axis=0, dtype=np.float64
    )
    begin = np.r_[0, np.cumsum(length)[:-1]]
    acts = observed - starts + begin

    def loss(w):
        z = X @ w
        maxima = np.maximum.reduceat(z, begin)
        soft = np.exp(z - maxima[segment])
        mass = np.add.reduceat(soft, begin)
        log_loss = weights @ (np.log(mass) + maxima - z[acts])
        grad = soft * (weights / mass)[segment]
        grad[acts] -= weights
        return float(log_loss + penalty * (w @ w) * 0.5), grad @ X + penalty * w

    init = np.zeros(matrix.shape[1]) if init is None else np.asarray(init)
    result = minimize(
        loss,
        init,
        method="L-BFGS-B",
        jac=True,
        options=dict(maxiter=450, ftol=1e-10, gtol=1e-5),
    )
    if not result.success:
        raise RuntimeError(result.message)
    return dict(
        date=date.date().isoformat(),
        fitted=len(active),
        last=max(r["ready"] for r in active).isoformat(),
        steps=result.nit,
        loss=round(float(result.fun), 3),
        weights=[round(float(x), 6) for x in result.x],
    )


def train(directory, out, challenger=False):
    base, a = load(directory, 2024)
    dev, b = load(directory, 2025)
    features = FEATURES
    stream = Chronology
    if challenger:
        from .closing_challenger import EXTENDED, Challenger

        features, stream = EXTENDED, Challenger
    matrix, records = design([*base, *dev], stream, features)
    estimates = []
    for date in DATES:
        started = perf_counter()
        item = fit(
            matrix, records, date, estimates[-1]["weights"] if estimates else None
        )
        estimates.append(item)
        print(
            date.date(),
            item["fitted"],
            item["steps"],
            item["loss"],
            f"{perf_counter() - started:.1f}s",
            flush=True,
        )
    artifact = dict(
        features=features,
        penalty=PENALTY,
        oldWeight=DECAY,
        versions=estimates,
        quality={"2024": a, "2025": b},
    )
    out.mkdir(exist_ok=True, parents=True)
    (out / "weights.json").write_text(
        json.dumps(artifact, indent=2, sort_keys=True) + "\n"
    )
    print("Weights", object_sha256(artifact), flush=True)
    reports = []
    for r in records:
        if r["cutoff"].year != 2025:
            continue
        model = max(
            (w for w in estimates if datetime.fromisoformat(w["date"]) <= r["cutoff"]),
            key=lambda w: w["date"],
        )
        scores = matrix[r["cursor"] : r["end"]].astype("float64") @ model["weights"]
        by_score = sorted(
            zip(r["choices"], scores), key=lambda pair: (-pair[1], pair[0])
        )
        tips = dict(model=[c for c, v in by_score[:2]], **r["controls"])
        reports.append(
            dict(
                ref=r["ref"],
                league=r["league"],
                tips=tips,
                answer=r["answer"],
                version=model["date"],
            )
        )
    for group in sorted({r["league"] for r in reports}) + ["pooled"]:
        sample = [r for r in reports if group == "pooled" or r["league"] == group]
        hits = {m: sum(r["answer"] in r["tips"][m] for r in sample) for m in METHODS}
        print(group, len(sample), hits, flush=True)
    (out / "dev.json").write_text(json.dumps({"rows": reports}, sort_keys=True) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshots", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--challenger", action="store_true")
    options = parser.parse_args()
    train(options.snapshots, options.out, options.challenger)
