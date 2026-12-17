"""Fit an opening-pick ranking and check the contribution of prior bans.

Requires local, checksum-verified public data and NumPy / SciPy. The offline
app and its tests have no numerical package requirement.
"""

from __future__ import annotations

import argparse
from array import array
from collections import Counter
from datetime import datetime, timedelta
from math import expm1, isfinite
from pathlib import Path
import json

from metis.ban_release import (
    FEATURES,
    HISTORY,
    History,
    PILOT_SPLIT,
    PILOT_END,
    Series,
    load,
)

BEGIN = datetime(2026, 2, 1)
PENALTY = 20.0


def ordered(series):
    return sorted(series, key=lambda s: (s[0].opening.at, s[0].opening.ref))


def examples(data: list[Series], start: datetime, end: datetime):
    history = History(data)
    for s in ordered(data):
        freeze = s[0].opening.at
        if freeze < start or s[-1].opening.at + timedelta(hours=6) > end or len(s) < 2:
            continue
        history.advance(freeze)
        for i, g in enumerate(s[1:], 1):
            view = history.view(g.opening)
            names = view.candidates(g.opening, s[:i])
            for seat in range(2):
                yield view, s, i, seat, names


def fit(data: list[Series], end=PILOT_SPLIT):
    import numpy as np
    from scipy.optimize import minimize

    values = array("d")
    offset = []
    targets = []
    count = 0
    missing = 0
    for history, series, i, seat, names in examples(data, BEGIN, end):
        picks = series[i].picks[seat][:3]
        index = [j for j, c in enumerate(names) if c in picks]
        missing += 3 - len(index)
        if not index:
            continue
        offset.append(count)
        count += len(names)
        targets.extend(1 / len(index) if j in index else 0.0 for j in range(len(names)))
        for row in history.table(series[i].opening, series[:i], seat, names):
            values.extend(row)
    if len(offset) < 2:
        raise ValueError("Too few earlier games for fitting.")
    starts = np.asarray(offset)
    sizes = np.diff([*offset, count])
    groups = np.repeat(np.arange(len(starts)), sizes)
    matrix = np.frombuffer(values, dtype=np.float64).reshape((count, len(FEATURES)))
    y = np.asarray(targets)

    def fit_to(x):
        n = x.shape[1]
        # Cross-entropy to a uniform draw from the three revealed picks, grouped
        # by decision. Only within-decision score differences matter.
        x = np.ascontiguousarray(x)

        def objective(w):
            scores = x @ w
            scores -= np.maximum.reduceat(scores, starts)[groups]
            probabilities = np.exp(scores)
            denominator = np.add.reduceat(probabilities, starts)
            loss = np.log(denominator).sum() - scores @ y
            grad = x.T @ (probabilities / denominator[groups] - y)
            return loss + PENALTY * 0.5 * (w @ w), grad + PENALTY * w

        model = minimize(
            objective,
            np.zeros(n),
            jac=True,
            method="L-BFGS-B",
            options={"ftol": 1e-13, "gtol": 1e-7, "maxiter": 400},
        )
        if not model.success or np.max(np.abs(model.jac)) > 0.02:
            raise ValueError("Optimizer failed the convergence check.")
        return [round(float(v), 6) for v in model.x]

    width = len(HISTORY)
    early = matrix[:, width : width + 2].sum(axis=1)
    blind = fit_to(np.column_stack((matrix[:, :width], early)))
    blind += [blind[-1]] + [0.0] * (len(FEATURES) - width - 2)
    return {
        "start": BEGIN.date().isoformat(),
        "before": end.date().isoformat(),
        "decisions": len(starts),
        "unrankable_picks": missing,
        "features": list(FEATURES),
        "penalty": PENALTY,
        "coefficients": {
            "history": fit_to(matrix[:, :width]),
            "series": fit_to(matrix),
            "merged": blind,
        },
    }


def rankings(history, opening, past, seat, names, model):
    if model["features"] != list(FEATURES):
        raise ValueError("Feature names do not match the locked model.")
    expected = {"history": len(HISTORY), "merged": len(FEATURES), "series": len(FEATURES)}
    w = model["coefficients"]
    if set(w) != set(expected) or any(
        len(w[k]) != n or not all(map(isfinite, w[k])) for k, n in expected.items()
    ):
        raise ValueError("Missing, invalid or unexpected model coefficients.")
    rows = dict(zip(names, history.table(opening, past, seat, names), strict=True))

    def number(c, index):
        return round(expm1(rows[c][index]))

    def popular(c):
        return (
            number(c, 26 + 1) + number(c, 26 + 2),
            number(c, 26 + 1),
            number(c, 1) + number(c, 2),
        )

    def pick(c):
        return (number(c, 26 + 1), number(c, 26 + 4 + 1), number(c, 1))

    previous = past[-1].opening.bans
    released = set(previous[0] + previous[1])
    scores = {
        key: {c: round(sum(a * b for a, b in zip(row, w)), 6) for c, row in rows.items()}
        for key, w in model["coefficients"].items()
    }
    former_second = set(previous[1])
    methods = {
        "presence": popular,
        "openers": pick,
        "prior_ban": lambda c: (int(c in released), *popular(c)),
        "ban_history": lambda c: (int(c in released), scores["history"][c]),
        "second_history": lambda c: (
            int(c in former_second),
            int(c in released),
            scores["history"][c],
        ),
        "second_presence": lambda c: (int(c in former_second), int(c in released), *popular(c)),
        **{k: d.__getitem__ for k, d in scores.items()},
    }
    ranks = {k: sorted(names, key=fn, reverse=True) for k, fn in methods.items()}
    return ranks, scores, rows


def pilot(directory):
    data, audit, check = load(directory)
    model = fit(data)
    groups = {}
    for history, s, i, seat, names in examples(data, PILOT_SPLIT, PILOT_END):
        opening = s[i].opening
        ranks, _, rows = rankings(history, opening, s[:i], seat, names, model)
        picks = s[i].picks[seat][:3]
        for key in ("pooled", opening.league, ("F", "S")[seat]):
            count = groups.setdefault(key, Counter())
            count["n"] += 1
            count["unsupported"] += sum(c not in rows for c in picks)
            for k, v in ranks.items():
                count[k] += bool(v) and v[0] in picks
                count[k + "_top3"] += sum(c in picks for c in v[:3])
            count["changes"] += ranks["series"][:1] != ranks["history"][:1]
    return {"model": model, "pilot": groups, "coverage": audit, "crosscheck": check}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("report", type=Path)
    parser.add_argument(
        "--fit", action="store_true", help="Refit all domestic games through September"
    )
    opts = parser.parse_args()
    result = fit(load(opts.directory)[0], PILOT_END) if opts.fit else pilot(opts.directory)
    opts.report.write_text(json.dumps(result, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    print(result["decisions"] if opts.fit else result["pilot"]["pooled"])


if __name__ == "__main__":
    main()
