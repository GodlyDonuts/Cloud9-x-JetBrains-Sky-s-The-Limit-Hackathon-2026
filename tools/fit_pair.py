"""Choose a model on 2025 development leagues. Never read a 2026 file."""

from __future__ import annotations

import argparse
from datetime import datetime
from itertools import combinations
import json
from math import fsum
from pathlib import Path
from time import perf_counter

from metis.closing_data import load
from metis.new_pair import FEATURES, METHODS, FixtureQuery, History
from metis.role_transfer import object_sha256, file_sha256

DATE = datetime(2025, 7, 1)
LAST = datetime(2026, 1, 1)
SHORT = (
    "team weight",
    "season picks",
    "recent team",
    "last five",
    "role separation",
    "recent role separation",
    "open together",
    "recent field",
    "recent pair",
    "local pair",
    "short pair",
    "recent rivals",
)
PLAN = Path(__file__).resolve().parents[1] / "docs" / "PAIR_FIT.md"


def design(snapshots):
    import numpy as np

    prior, _ = load(snapshots, 2024)
    train, _ = load(snapshots)
    history = History([*prior, *train])
    matrix = []
    cards = []
    seen = 0
    for fixture in train:
        game = fixture.maps[0]
        for team, other in (game.teams, game.teams[::-1]):
            board = history.view(FixtureQuery(fixture.cutoff, game.league, team, other))
            menu = board.options
            x = np.array(list(board.matrix()), dtype=np.float64).reshape(
                -1, len(FEATURES)
            )
            baselines = board.baselines()
            # Keep the outcome join below the opening and feature construction.
            realized = {
                ab
                for g in fixture.maps
                for ab in combinations(sorted(g.picks[g.teams.index(team)]), 2)
            }
            positive = [i for i, pair in enumerate(menu) if pair in realized]
            control = {
                k: int(any(p in realized for p in items))
                for k, items in baselines.items()
            }
            matrix.append(x)
            cards.append(
                dict(
                    start=seen,
                    stop=seen + len(x),
                    at=fixture.cutoff,
                    ready=fixture.ready,
                    positive=positive,
                    controls=control,
                    league=game.league,
                )
            )
            seen += len(x)
    return np.concatenate(matrix), cards


def estimate(x, cards, cutoff, short, penalty, by_count):
    import numpy as np
    from scipy.optimize import minimize

    selected = [g for g in cards if g["ready"] <= cutoff and g["positive"]]
    if not selected:
        raise ValueError("No resolved positive group.")
    ids = [FEATURES.index(f) for f in SHORT] if short else list(range(len(FEATURES)))
    size = np.array([g["stop"] - g["start"] for g in selected])
    begin = np.r_[0, np.cumsum(size)[:-1]]
    section = np.repeat(np.arange(len(begin)), size)
    block = np.concatenate([x[g["start"] : g["stop"]] for g in selected])
    block = np.ascontiguousarray(block[:, ids])
    weights = np.array([len(g["positive"]) if by_count else 1.0 for g in selected])
    # Scale to the same total mass so that both penalties stay comparable.
    weights = weights * (len(selected) / weights.sum())
    y = np.zeros(len(block))
    for start, g, mass in zip(begin, selected, weights, strict=True):
        y[start + np.asarray(g["positive"])] = mass / len(g["positive"])
    target = block.T @ y

    def loss(w):
        z = block @ w
        maxima = np.maximum.reduceat(z, begin)
        soft = np.exp(z - maxima[section])
        total = np.add.reduceat(soft, begin)
        value = (
            weights @ (maxima + np.log(total)) - target @ w + penalty * (w @ w) * 0.5
        )
        normalized = soft * (weights / total)[section]
        return float(value), block.T @ normalized - target + penalty * w

    result = minimize(
        loss,
        np.zeros(len(ids)),
        jac=True,
        method="L-BFGS-B",
        options=dict(ftol=1e-10, gtol=1e-5, maxiter=500),
    )
    if not result.success:
        raise RuntimeError(result.message)
    w = np.zeros(len(FEATURES))
    w[ids] = result.x
    return dict(
        fitted=len(selected),
        cutoff=cutoff.isoformat(),
        last=max(g["ready"] for g in selected).isoformat(),
        inputs=len(ids),
        penalty=penalty,
        byCount=by_count,
        loss=round(float(result.fun), 5),
        weights=[round(float(v), 7) for v in w],
    )


def hits(x, card, w):
    # Stable descending order preserves the sorted pair tiebreak.
    if not card["positive"]:
        return False
    scores = [
        fsum(float(u) * v for u, v in zip(row, w, strict=True))
        for row in x[card["start"] : card["stop"]]
    ]
    picks = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)[:2]
    return any(i in card["positive"] for i in picks)


def choose(directory):
    x, cards = design(directory)
    active = [c for c in cards if c["at"] >= DATE]
    names = sorted({g["league"] for g in cards})
    baseline = {k: sum(g["controls"][k] for g in active) for k in METHODS[1:]}
    print(
        "Candidate pairs",
        len(x),
        "opportunities",
        len(cards),
        "later",
        len(active),
        "with positives",
        sum(bool(g["positive"]) for g in active),
        "controls",
        baseline,
        flush=True,
    )
    candidates = []
    for short in (True, False):
        for penalty in (3, 30):
            for by_count in (False, True):
                fit = estimate(x, cards, DATE, short, penalty, by_count)
                w = fit.pop("weights")
                counts = {
                    league: sum(hits(x, g, w) for g in active if g["league"] == league)
                    for league in names
                }
                fit.update(hits=sum(counts.values()), leagues=counts)
                print(fit["inputs"], penalty, by_count, fit["hits"], counts, flush=True)
                candidates.append(fit)
    best = max(
        candidates,
        key=lambda c: (c["hits"], -c["inputs"], c["penalty"], not c["byCount"]),
    )
    model = estimate(
        x, cards, LAST, best["inputs"] == len(SHORT), best["penalty"], best["byCount"]
    )
    return dict(
        plan=file_sha256(PLAN),
        columns=FEATURES,
        selection=best,
        model=model,
        rows=len(cards),
        candidates=len(x),
        later=len(active),
        controls=baseline,
        alternatives=candidates,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshots", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Use a new fit file.")
    clock = perf_counter()
    result = choose(args.snapshots)
    with args.output.open("x", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        f.write("\n")
    print("Digest", object_sha256(result), "seconds", round(perf_counter() - clock, 2))
