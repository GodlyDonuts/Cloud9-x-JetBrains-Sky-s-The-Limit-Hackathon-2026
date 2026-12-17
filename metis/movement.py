"""The fourth-player study. See docs/MOVEMENT_PROTOCOL.md for the frozen estimand.

Only `pin` states cross this module's input boundary. Dense broadcast estimates are
a separate, optional retrospective overlay and have no path into fitting.
"""

from __future__ import annotations

import csv
import hashlib
import math
import random
from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from itertools import combinations
from pathlib import Path
from statistics import fmean
from typing import Iterable, Sequence

REVISION = "b782a79e2f34342c0f1722f6bb7990790201aa69"
SOURCE = f"https://github.com/ZhengGao-30/lol-setups/tree/{REVISION}/data"
LICENSE = "https://creativecommons.org/licenses/by-sa/4.0/"
ATTRIBUTION = (
    "Adapted by MĒTIS from Allocation Before the Clock. © 2026 Zheng Gao, Zhenyu Liu, Yifan Yang, "
    "Xiaoyu Li. Game manifests from Leaguepedia contributors (CC BY-SA 3.0). Adaptation CC BY-SA 4.0. "
    "Riot Games owns the underlying game data. No endorsement. Noncommercial use requested."
)
DIGESTS = {
    "manifests/core_msi2025.csv": "7b967280f7a6e1b3bc82c1deef6e6321472b7228ce0e559bd23229496a863ea2",
    "manifests/core_worlds2025.csv": "bbfb617cdca8874867401edc136593b19ec849bc97daa58c35826171d7b17a9c",
    "manifests/objective_spawns.csv": "3786e36b7ab58ed37d0b20510ebcca9a6cfe14d9560e6c4a4e33ea8313e13922",
    "tracks/minimap_tracks_2fps.parquet": "a2b589fb61a4354124499d4846d651274a7cfd70d0ebf45f8306387abd763a7b",
    "manifests/vod_manifest.csv": "70712f44a8eac7e30458bef78a1333703a9e3995980e6edd9fb0cebcac0c8a8a",
    "alignment/clock_segments.csv": "9dc266a3545ffa53ce4bd5717953fb73ac9d36ceb5f079d9e6c1cf795986e55d",
    "manifests/building_positions.csv": "771010dce27643821deb57ccf5057576ae94abea1be0c96726d4aaf13838409f",
    "navgraph/nav_nodes.csv": "d6b32949fb02571e12d2353ad391e411bdde401081e9b1228ff4e412a5710404",
}
LOWER = (9860, 4410)
UPPER = (5000, 10470)
CORNERS = ((500, 500), (14300, 14300))
OBJECTIVES = {"DRAGON": "Dragon", "RIFTHERALD": "Herald", "BARON_NASHOR": "Baron"}
MODELS = ("base", "clock", "count", "distance", "formation")
EVENTS = ("MSI 2025", "Worlds 2025")
Point = tuple[float, float]
Frame = tuple[Point | None, ...]
MISSING: Frame = (None,) * 10


def verify(directory: Path) -> None:
    for name, expected in DIGESTS.items():
        path = directory / Path(name).name
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Source mismatch for {path.name}")


def csv_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream)


@dataclass(frozen=True)
class Game:
    event: str
    game: str
    source_id: str
    series: str
    map_no: int
    date: str
    teams: tuple[str, str]


@dataclass(frozen=True)
class Moment:
    game: Game
    objective: str
    number: int
    spawn: float
    cue: Frame
    after: Frame

    @property
    def minute(self):
        return cue_minute(self.spawn)

    @property
    def site(self):
        return LOWER if self.objective == "Dragon" else UPPER

    @property
    def complete(self):
        return None not in self.cue

    @property
    def key(self):
        return f"{self.game.game}-{self.objective}{self.number}"


def cue_minute(spawn: float) -> int:
    return math.floor((spawn - 5) / 60)


def anchors(tracks: Iterable[dict]) -> tuple[dict[tuple[str, int], Frame], dict]:
    """A malformed minute is entirely unusable. Never fill gaps with tracks."""
    frames: dict[tuple[str, int], dict] = defaultdict(dict)
    invalid, offsets, stats = set(), {}, Counter()
    for row in tracks:
        if row["state"] != "pin":
            continue
        stats["pins"] += 1
        second = row["game_s"]
        if not math.isfinite(second) or abs(second - 60 * round(second / 60)) > 2:
            stats["offGrid"] += 1
            continue
        key = row["RiotPlatformGameId"], round(second / 60)
        pid = row["pid"]
        point = row["x"], row["y"]
        stamp = row["k"], second
        frame = frames[key]
        if (
            pid not in range(1, 11)
            or not all(x is not None and math.isfinite(x) and 0 <= x <= 15000 for x in point)
            or pid in frame
            or point in frame.values()
            or stamp != offsets.setdefault(key, stamp)
        ):
            invalid.add(key)
        frame[pid] = point
    kept = {k: tuple(f.get(i) for i in range(1, 11)) for k, f in frames.items() if k not in invalid}
    stats.update(
        {
            "excludedMinutes": len(invalid),
            "minutes": len(kept),
            "complete": sum(None not in f for f in kept.values()),
        }
    )
    return kept, dict(stats)


def manifests(directory):
    games, source_ids = {}, set()
    for event, file in zip(EVENTS, ("core_msi2025.csv", "core_worlds2025.csv")):
        for m in csv_rows(directory / file):
            game = Game(
                event,
                m["RiotPlatformGameId"],
                m["GameId"],
                m["MatchId"],
                int(float(m["N_GameInMatch"])),
                m["DateTime_UTC"],
                (m["Blue"], m["Red"]),
            )
            if (
                not game.game
                or not game.series
                or not game.date
                or game.source_id in source_ids
                or game.game in games
                or not all(game.teams)
                or game.teams[0] == game.teams[1]
            ):
                raise ValueError("Ambiguous game manifest")
            games[game.game] = game
            source_ids.add(game.source_id)
    cohorts = [[g for g in games.values() if g.event == event] for event in EVENTS]
    if [len(c) for c in cohorts] != [80, 84]:
        raise ValueError("Missing games in manifest")
    if {g.series for g in cohorts[0]} & {g.series for g in cohorts[1]} or max(
        g.date for g in cohorts[0]
    ) >= min(g.date for g in cohorts[1]):
        raise ValueError("Event boundaries overlap")
    return games


def moments(games, spawns, frames):
    """Join by both game identifiers, event and sides before applying schedule rules."""
    seen, result = set(), []
    for s in spawns:
        g = games[s["RiotPlatformGameId"]]
        if g.source_id != s["GameId"] or g.teams != (s["Blue"], s["Red"]) or g.event != s["event"]:
            raise ValueError("Inconsistent spawn manifest")
        kind = OBJECTIVES.get(s["objective"])
        number = int(s["idx"])
        if not kind or (kind == "Dragon" and number < 2):
            continue
        spawn = float(s["spawn_s"])
        t = cue_minute(spawn)
        m = Moment(
            g,
            kind,
            number,
            spawn,
            frames.get((g.game, t), MISSING),
            frames.get((g.game, t + 1), MISSING),
        )
        if m.key in seen:
            raise ValueError("Duplicate objective")
        seen.add(m.key)
        result.append(m)
    return sorted(result, key=lambda m: (m.game.date, m.game.game, m.spawn, m.key))


def load(directory: Path):
    verify(directory)
    import pyarrow.parquet as pq

    games = manifests(directory)
    pins = pq.read_table(
        directory / "minimap_tracks_2fps.parquet",
        columns=["RiotPlatformGameId", "k", "game_s", "pid", "x", "y", "state"],
        filters=[("state", "=", "pin")],
    )
    frames, info = anchors(pins.to_pylist())
    if set(code for code, _ in frames) != set(games):
        raise ValueError("Manifest and track game coverage differ")
    return moments(games, csv_rows(directory / "objective_spawns.csv"), frames), info


def presence(team, site, radius):
    known = sum(p is not None and math.dist(p, site) <= radius for p in team)
    return known, known + sum(p is None for p in team)


def verdict(bounds):
    lo, hi = bounds
    return 1 if lo >= 4 else 0 if hi < 4 else None


def separated(group):
    return max(math.dist(a, b) for a, b in combinations(group, 2))


def features(cue: Frame, site, objective, spawn, number, side, radius):
    """Accept only information at the cue, in a team-relative order."""
    if len(cue) != 10 or None in cue:
        raise ValueError("Incomplete cue")
    t = cue_minute(spawn)
    clock = [
        int(objective == "Herald"),
        int(objective == "Baron"),
        1 - side,
        t,
        spawn - t * 60,
        number if objective == "Dragon" else 0,
    ]
    counts, distances, formation = [], [], []
    for color in (side, 1 - side):
        five = cue[5 * color : 5 * color + 5]
        d = [min(math.dist(p, site), 12000) for p in five]
        ordered = sorted(d)
        counts.append(sum(x <= radius for x in d))
        distances.extend(ordered)
        formation.extend(
            (
                d[1],
                d[4],
                min(12000, math.dist(five[1], five[4])),
                ordered[3] - ordered[2],
                sum(math.dist(CORNERS[color], p) <= 2000 for p in five),
                min(12000, min(separated(four) for four in combinations(five, 4))),
            )
        )
    count = clock + counts + [int(c >= 4) for c in counts]
    distance = count + distances
    return tuple(clock), tuple(count), tuple(distance), tuple(distance + formation)


@dataclass(frozen=True)
class Row:
    key: str
    series: str
    side: int
    x: tuple
    y: int | None


def observations(cohort: list[Moment], radius: int, full: bool = False):
    return [
        Row(
            m.key,
            m.game.series,
            side,
            features(m.cue, m.site, m.objective, m.spawn, m.number, side, radius),
            verdict(presence(m.after[5 * side : 5 * side + 5], m.site, radius)),
        )
        for m in cohort
        if m.complete and (not full or None not in m.after)
        for side in (0, 1)
    ]


def sigmoid(x):
    z = math.exp(-abs(x))
    return 1 / (1 + z) if x >= 0 else z / (1 + z)


def solve(matrix, rhs):
    """Positive definite Newton system with a Cholesky factor."""
    n = len(rhs)
    lower = [[0.0] * n for _ in range(n)]
    y = []
    for i in range(n):
        for j in range(i + 1):
            s = matrix[i][j] - math.fsum(lower[i][k] * lower[j][k] for k in range(j))
            lower[i][j] = math.sqrt(s) if i == j else s / lower[j][j]
        y.append((rhs[i] - math.fsum(a * b for a, b in zip(lower[i], y))) / lower[i][i])
    answer = [0.0] * n
    for i in reversed(range(n)):
        answer[i] = (y[i] - math.fsum(lower[j][i] * answer[j] for j in range(i + 1, n))) / lower[i][i]
    return answer


def scaled(row, means, sigmas):
    return (1.0,) + tuple((x - mu) / sigma for x, mu, sigma in zip(row, means, sigmas, strict=True))


def dot(a, b):
    return math.fsum(x * y for x, y in zip(a, b, strict=True))


def fit(matrix: Sequence[Sequence[float]], targets: Sequence[int]):
    if not matrix or len(matrix) != len(targets) or set(targets) != {0, 1}:
        raise ValueError("Expected both labeled classes in training")
    cols = list(zip(*matrix, strict=True))
    means = tuple(map(fmean, cols))
    sigmas = tuple(math.sqrt(fmean((x - m) ** 2 for x in col)) or 1.0 for col, m in zip(cols, means))
    rows = [scaled(row, means, sigmas) for row in matrix]
    design = list(zip(*rows))
    n = len(design)
    beta = [0.0] * n
    for _ in range(100):
        p = [sigmoid(dot(row, beta)) for row in rows]
        residual = [t - y for t, y in zip(targets, p)]
        weight = [y * (1 - y) for y in p]
        gradient, curvature = [], []
        for i, col in enumerate(design):
            gradient.append(dot(col, residual) - (8 * beta[i] if i else 0))
            wcol = [w * x for w, x in zip(weight, col)]
            curvature.append([dot(wcol, design[j]) + (8 if i == j and i else 0) for j in range(i + 1)])
        step = solve(curvature, gradient)
        beta = [b + s for b, s in zip(beta, step)]
        if max(map(abs, step)) < 1e-9:
            return lambda row: sigmoid(dot(scaled(row, means, sigmas), beta))
    raise ArithmeticError("Logistic fit did not converge")


def predictions(training, evaluation):
    train = [r for r in training if r.y is not None]
    y = [r.y for r in train]
    base = (1 + sum(y)) / (2 + len(y))
    models = [fit([r.x[i] for r in train], y) for i in range(4)]
    return [(base, *(model(x) for model, x in zip(models, row.x))) for row in evaluation]


def brief(cohort):
    def counts(seq):
        complete = [m for m in seq if m.complete]
        return {
            "eligible": len(seq),
            "cue": len(complete),
            "both": sum(None not in m.after for m in complete),
        }

    complete = [m for m in cohort if m.complete]
    return {
        **counts(cohort),
        "games": len({m.game.game for m in cohort}),
        "dates": [min(m.game.date for m in cohort), max(m.game.date for m in cohort)],
        "objects": {
            kind: counts([m for m in cohort if m.objective == kind]) for kind in OBJECTIVES.values()
        },
        "extraCues": len(complete) - len({(m.game.game, m.minute) for m in complete}),
    }


def summary(rows):
    observed = [r for r in rows if r.y is not None]
    return {
        "labeled": len(observed),
        "series": len({r.series for r in observed}),
        "games": len({r.key.split("-")[0] for r in observed}),
        "four": sum(r.y for r in observed),
        "unknown": len(rows) - len(observed),
    }


def pairs(cohort, radius):
    tied = split = numeric = lead = flip = 0
    for m in cohort:
        if not (m.complete and None not in m.after):
            continue
        a, b, c, d = [
            presence(f[s : s + 5], m.site, radius)[0] for f in (m.cue, m.after) for s in (0, 5)
        ]
        if a == b:
            tied += 1
            split += (c >= 4) != (d >= 4)
            numeric += c != d
        else:
            lead += 1
            flip += (a - b) * (c - d) < 0
    return {"tied": tied, "split": split, "different": numeric, "lead": lead, "flips": flip}


def bootstrap(series, sample_count=4000):
    """Pair within a held-out series. The same draws are used for each contrast."""
    rng = random.Random(91725)
    gains = [[row[i] - row[-1] for i in range(4)] for row in series]
    draws = [[] for _ in range(4)]
    for _ in range(sample_count):
        sample = rng.choices(gains, k=len(gains))
        for column, estimates in zip(zip(*sample), draws):
            estimates.append(fmean(column))
    return {
        name: [round(sorted(seq)[math.floor(q * (len(seq) - 1))], 9) for q in (0.025, 0.975)]
        for name, seq in zip(MODELS, draws)
    }


def score(rows, pred, unknown=None, intervals=False):
    group = defaultdict(list)
    pooled = []
    for row, ps in zip(rows, pred, strict=True):
        y = unknown if row.y is None else row.y
        if y is None:
            continue
        loss = tuple((p - y) ** 2 for p in ps)
        group[row.series].append(loss)
        pooled.append(loss)
    if not pooled:
        raise ValueError("No labels")
    series = [tuple(map(fmean, zip(*group[k]))) for k in sorted(group)]
    brier = [fmean(v) for v in zip(*series)]
    answer = {
        "seriesLoss": dict(zip(MODELS, (round(v, 9) for v in brier))),
        "pooledLoss": dict(zip(MODELS, (round(fmean(col), 9) for col in zip(*pooled)))),
        "gain": dict(zip(MODELS[:-1], (round(v - brier[-1], 9) for v in brier[:-1]))),
    }
    if intervals:
        answer["intervals"] = bootstrap(series)
    return answer


def calibration(rows, pred):
    out = {}
    for i, model in enumerate(MODELS):
        bins = [[] for _ in range(4)]
        for r, p in zip(rows, pred, strict=True):
            if r.y is not None:
                bins[min(int(4 * p[i]), 3)].append((p[i], r.y))
        out[model] = [
            {
                "n": len(b),
                "p": round(fmean(p for p, _ in b), 6) if b else None,
                "positive": sum(y for _, y in b),
            }
            for b in bins
        ]
    return out


def gates(primary, checks):
    sample = primary["test"]
    gain = primary["gain"]
    interval = primary["intervals"]
    passes = {
        "support": sample["labeled"] >= 150 and sample["series"] >= 20 and sample["four"] >= 25,
        "minimumGain": all(gain[k] >= 0.005 for k in MODELS[:3]),
        "lowerBound": interval["count"][0] > 0,
        "stable": all(c["gain"]["count"] > 0 for c in checks),
    }
    passed = all(passes.values())
    return {
        "checks": passes,
        "historicalCue": passed,
        "rolesAndShape": passed and gain["distance"] >= 0.003 and interval["distance"][0] > 0,
    }


def study(moments, info):
    train, test = [[m for m in moments if m.game.event == event] for event in EVENTS]
    if {m.game.series for m in train} & {m.game.series for m in test} or max(
        m.game.date for m in train
    ) >= min(m.game.date for m in test):
        raise ValueError("Training must strictly precede every test series")

    def run(radius, full=False, primary=False):
        tr, te = [observations(c, radius, full) for c in (train, test)]
        pred = predictions(tr, te)
        result = {
            "radius": radius,
            "allTen": full,
            "fit": summary(tr),
            "test": summary(te),
            **score(te, pred, intervals=primary),
        }
        if primary:
            result["calibration"] = calibration(te, pred)
            result["extremes"] = [score(te, pred, u) for u in (0, 1)]
            # Also stress-test the fitted coefficients. The primary rule never
            # treats missing outcomes as zero, even if most pins are observed.
            result["refitExtremes"] = [
                score(te, predictions([r if r.y is not None else replace(r, y=u) for r in tr], te), u)
                for u in (0, 1)
            ]
            result["byCount"] = [summary([r for r in te if min(r.x[1][6], 4) == n]) for n in range(5)]
        return result

    primary = run(3000, primary=True)
    checks = [run(2500), run(3500), run(3000, True)]
    return {
        "source": SOURCE,
        "revision": REVISION,
        "license": LICENSE,
        "credits": ATTRIBUTION,
        "digests": DIGESTS,
        "pins": info,
        "samples": [{**brief(c), "pairs": pairs(c, 3000)} for c in (train, test)],
        "primary": primary,
        "variants": checks,
        **gates(primary, checks),
    }
