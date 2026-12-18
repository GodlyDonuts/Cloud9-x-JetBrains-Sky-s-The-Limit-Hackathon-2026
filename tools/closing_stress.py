"""Post-hoc checks on the frozen turn-17 study using pinned public snapshots."""

from __future__ import annotations

import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
import csv
from dataclasses import replace
from datetime import timedelta
import gzip
import json
from pathlib import Path
from random import Random

from metis.closing import Chronology, missing
from metis.closing_data import checked, load, opening
from metis.closing_trial import (
    DATA,
    DRAWS,
    SEED,
    case,
    choice,
    coefficients,
    score_rows,
)
from metis.role_transfer import ROLES, object_sha256

FORECAST_DIGEST = "2d2fd27c3e780d426973581a274a8fc987321efdfedc7d8bb755a3f16fbdafbc"
WINDOWS = (14, 28, 42, 56)
METHODS = (
    "role",
    "role_14",
    "role_28",
    "role_56",
    "turn20_42",
    "turn20_all",
    "local_42",
    "role_weighted",
)


def ranked(op, prior_maps):
    """Use only an opening and maps of whole series ready before its cutoff."""
    start = {days: op.cutoff - timedelta(days=days) for days in WINDOWS}
    total_picks, recent_picks = Counter(), Counter()
    total_roles, total_last, recent_last = Counter(), Counter(), Counter()
    local_recent, local_year = Counter(), Counter()
    window_roles = {days: Counter() for days in WINDOWS}
    for g in prior_maps:
        recent = g.at >= start[42]
        local = g.league == op.league
        for picks, roles in zip(g.picks, g.roles):
            total_picks.update(picks)
            pairs = tuple(zip(picks, roles))
            total_roles.update(pairs)
            if recent:
                recent_picks.update(picks)
                if local:
                    local_recent.update(pairs)
            if local and g.at.year == op.cutoff.year:
                local_year.update(pairs)
            for days, counts in window_roles.items():
                if g.at >= start[days]:
                    counts.update(pairs)
        if g.roles[1]:
            key = g.picks[1][-1], g.roles[1][-1]
            total_last[key] += 1
            if recent:
                recent_last[key] += 1

    recent_roles = window_roles[42]
    weights = [
        [5 + 9 * recent_roles[c, r] + total_roles[c, r] for r in ROLES]
        for c in op.second
    ]
    masses = dict(zip(ROLES, missing(weights)))
    desired = min(ROLES, key=lambda r: (-masses[r], r))
    candidates = sorted(total_picks.keys() - op.taken)
    scores = {
        "role": (recent_roles,),
        "role_14": (window_roles[14],),
        "role_28": (window_roles[28],),
        "role_56": (window_roles[56],),
        "turn20_42": (recent_last, total_last),
        "turn20_all": (total_last, recent_last),
        "local_42": (local_recent, local_year, recent_roles),
        "role_weighted": (
            total_roles + Counter({k: 9 * v for k, v in recent_roles.items()}),
            recent_roles,
        ),
    }
    tips = {
        name: sorted(
            candidates,
            key=lambda c: (
                *(-counter[c, desired] for counter in counts),
                -recent_picks[c],
                -total_picks[c],
                c,
            ),
        )[:2]
        for name, counts in scores.items()
    }
    return candidates, desired, tips


def history_at(fixtures, cutoff):
    """Include complete series ready at the cutoff, including equality."""
    end = bisect_right(fixtures, cutoff, key=lambda series: series.ready)
    return fixtures[:end]


def _hidden(game):
    return replace(
        game,
        picks=(
            game.picks[0][:3] + ("hidden18", "hidden19"),
            game.picks[1][:4] + ("hidden20",),
        ),
        roles=((), ()),
        players=((), ()),
    )


def hidden_opening(series, index):
    maps = series.maps[:index] + (_hidden(series.maps[index]),)
    return opening(replace(series, maps=maps), index)


def _durations(directory):
    durations = {}
    for year in (2024, 2025):
        with gzip.open(checked(directory, year, "teams"), "rt", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                seconds = row["gamelength"]
                if seconds.isdecimal():
                    ref = row["game_id"]
                    durations[ref] = max(durations.get(ref, 0), int(seconds))
    return durations


def replay(directory, forecasts, results, *, boundary=False):
    """Replay extra rankings and verify the frozen controls before scoring."""
    digest = object_sha256(forecasts)
    if digest != FORECAST_DIGEST or results["forecasts"] != digest:
        raise ValueError("Expected the frozen forecasts and their linked reveal.")
    frozen = {row["ref"]: row for row in forecasts["rows"]}
    labels = {row["ref"]: row for row in results["labels"]}
    registered = {row["ref"]: row for row in score_rows(forecasts, results["labels"])}
    base = load(directory, 2024)[0]
    dev = load(directory)[0]
    targets = load(directory, targets=True)[0]
    fixtures = sorted(base + dev + targets, key=lambda s: (s.ready, s.maps[0].ref))
    tests = [s for s in targets if s.best_of > 1]
    representatives = {(s.maps[0].league, s.cutoff.month): s for s in tests}
    durations = _durations(directory) if boundary else {}
    fitted = coefficients() if boundary else None
    timing = Counter()
    played = set()
    groups = defaultdict(list)
    role_outcomes = defaultdict(list)
    role_summary = Counter()
    ranks = {}
    for series in tests:
        prior = history_at(fixtures, series.cutoff)
        prior_maps = [game for fixture in prior for game in fixture.maps]
        if boundary:
            gaps = [series.cutoff - f.maps[-1].at for f in prior]
            adjusted = [
                series.cutoff
                - f.maps[-1].at
                - timedelta(seconds=durations[f.maps[-1].ref])
                for f in prior
            ]
            timing["fixtures"] += 1
            timing["has_prior_start_within_ten_hours"] += any(
                g < timedelta(hours=10) for g in gaps
            )
            timing["has_prior_end_proxy_after_cutoff"] += any(
                g < timedelta() for g in adjusted
            )
            narrower = sum(g < timedelta(hours=6) for g in adjusted)
            timing["has_prior_end_proxy_within_embargo"] += bool(narrower)
            timing["prior_series_within_embargo_total"] += narrower
        needs_full_replay = (
            boundary
            and representatives[series.maps[0].league, series.cutoff.month] is series
        )
        model_history = Chronology(prior) if needs_full_replay else None
        for i, g in enumerate(series.maps):
            op = opening(series, i)
            row, label = frozen[g.ref], labels[g.ref]
            candidates, simple_role, tips = ranked(op, prior_maps)
            if (
                g.ref in played
                or row["series"] != series.maps[0].ref
                or row["game"] != op.number
                or row["league"] != op.league
                or row["patch"] != op.patch
                or row["teams"] != list(op.names)
                or row["cutoff"] != op.cutoff.isoformat()
                or row["first"] != list(op.first)
                or row["second"] != list(op.second)
                or row["bans"] != [list(seat) for seat in op.bans]
                or row["locked"] != sorted(op.locked)
                or row["candidates"] != len(candidates)
                or row["pool"] != object_sha256(candidates)
                or row["tips"]["role"] != tips["role"]
            ):
                raise ValueError(
                    f"Frozen opening, candidate pool or role control differed at {g.ref}."
                )
            played.add(g.ref)
            actual = g.picks[1][-1]
            actual_role = g.roles[1][-1] if g.roles[1] else None
            if (
                label["end"] != [*g.picks[0][3:], actual]
                or label["role"] != actual_role
                or label["available"] != (actual in candidates)
            ):
                raise ValueError(f"Public ending or role differed at {g.ref}.")
            ranks[g.ref] = {
                "actual": actual,
                "tips": {**tips, "model": row["tips"]["model"]},
            }
            if actual_role is not None:
                role_summary["n"] += 1
                model_correct = row["role"] == actual_role
                control_correct = simple_role == actual_role
                role_summary["model_correct"] += model_correct
                role_summary["control_correct"] += control_correct
                agreement = "agree" if row["role"] == simple_role else "disagree"
                groups[agreement].append(registered[g.ref])
                outcome = (
                    "both_correct"
                    if model_correct and control_correct
                    else "model_only_correct"
                    if model_correct
                    else "control_only_correct"
                    if control_correct
                    else "neither_correct"
                )
                role_outcomes[outcome].append(registered[g.ref])
            if boundary:
                check = hidden_opening(series, i)
                if check != op:
                    raise ValueError(f"Hidden fields changed the opening at {g.ref}.")
                timing["unchanged_openings"] += 1
                if model_history is not None:
                    rebuilt = case(
                        model_history.view(check), choice(fitted, check.cutoff)
                    )
                    if object_sha256(
                        dict(rebuilt, series=row["series"])
                    ) != object_sha256(row):
                        raise ValueError(
                            f"Hidden fields changed full frozen replay at {g.ref}."
                        )
                    timing["unchanged_full_forecasts"] += 1

    if played != frozen.keys():
        raise ValueError(
            "Public snapshots did not reproduce the frozen map population."
        )
    if boundary:
        timing["longest_final_map_minutes"] = (
            max(durations[f.maps[-1].ref] for f in fixtures) / 60
        )
    for row in forecasts["quarantine"]:
        ranks[row["ref"]] = {"actual": None, "tips": {}}
    rows = list(registered.values())
    return {
        "analysis": "Post-hoc sensitivity on the frozen public retrospective holdout",
        "forecast_digest": digest,
        "admitted_maps": len(played),
        "quarantined_maps": len(rows) - len(played),
        "comparisons": compare_slices(rows, ranks),
        "opponents": {
            team: paired([r for r in rows if r["opponent"] == team])
            for team in sorted({r["opponent"] for r in rows})
        },
        "worst_opponent_omission": worst_omission(rows),
        "role_agreement": {
            **role_summary,
            **{k: paired(v) for k, v in groups.items()},
            "by_correctness": {k: paired(v) for k, v in role_outcomes.items()},
        },
        "dependence": dependence(rows, forecasts),
        **({"timing": timing} if boundary else {}),
    }


def paired(rows):
    model = sum(r["model"]["hit"] for r in rows)
    control = sum(r["role"]["hit"] for r in rows)
    return {
        "n": len(rows),
        "model": model,
        "role_control": control,
        "net": model - control,
    }


def compare_slices(rows, rankings):
    leagues = sorted({r["league"] for r in rows})
    slices = {"pooled": rows, "later": [r for r in rows if r["game"] > 1]}
    for league in leagues:
        slices[league] = [r for r in rows if r["league"] == league]
    for label, block in [("map", rows), *((f"{k} map", slices[k]) for k in leagues)]:
        for n in sorted({r["game"] for r in block}):
            slices[f"{label} {n}"] = [r for r in block if r["game"] == n]
    return {
        method: {
            group: rank_hits([rankings[r["ref"]] for r in block], method)
            for group, block in slices.items()
        }
        for method in METHODS
    }


def rank_hits(rankings, method):
    counts = dict.fromkeys(
        (
            "model_rank1",
            "model_rank2",
            "control_rank1",
            "control_rank2",
            "both_hit",
            "model_only",
            "control_only",
        ),
        0,
    )
    for row in rankings:
        actual, tips = row["actual"], row["tips"]
        model, control = tips.get("model", ()), tips.get(method, ())
        counts["model_rank1"] += actual in model[:1]
        counts["model_rank2"] += actual in model[1:]
        counts["control_rank1"] += actual in control[:1]
        counts["control_rank2"] += actual in control[1:]
        counts["both_hit"] += actual in model and actual in control
        counts["model_only"] += actual in model and actual not in control
        counts["control_only"] += actual in control and actual not in model
    return {
        "n": len(rankings),
        **counts,
        "model": counts["both_hit"] + counts["model_only"],
        "control": counts["both_hit"] + counts["control_only"],
        "net": counts["model_only"] - counts["control_only"],
    }


def worst_omission(rows):
    omissions = []
    for team in sorted({r["opponent"] for r in rows}):
        remaining = [r for r in rows if r["opponent"] != team]
        if remaining:
            totals = paired(remaining)
            omissions.append(
                {
                    "removed": team,
                    **totals,
                    "gain_pp": 100 * totals["net"] / totals["n"],
                }
            )
    return min(omissions, key=lambda x: (x["gain_pp"], x["removed"]), default=None)


def resample(rows, unit, *, draws=DRAWS, seed=SEED):
    """Draw paired cluster totals, preserving cluster counts within each league."""
    if draws < 1 or not rows:
        raise ValueError("Provide rows and at least one bootstrap draw.")
    strata = defaultdict(dict)
    for row in rows:
        bucket = strata[row["league"]].setdefault(unit(row), [0, 0])
        bucket[0] += 1
        bucket[1] += row["model"]["hit"] - row["role"]["hit"]
    groups = [tuple(strata[k].values()) for k in sorted(strata)]
    rng = Random(seed)
    values = []
    for _ in range(draws):
        n = net = 0
        for group in groups:
            for _ in group:
                size, delta = rng.choice(group)
                n += size
                net += delta
        values.append(100 * net / n)
    values.sort()
    return {
        "clusters": sum(map(len, groups)),
        "draws": draws,
        "seed": seed,
        "p1_25_pp": values[max(0, draws // 80 - 1)],
        "p2_5_pp": values[max(0, draws // 40 - 1)],
        "p97_5_pp": values[max(0, draws * 39 // 40 - 1)],
        "nonpositive_draws": sum(x <= 0 for x in values),
    }


def dependence(rows, forecasts):
    pair = {
        r["ref"]: tuple(sorted(r["teams"]))
        for r in [*forecasts["rows"], *forecasts["quarantine"]]
    }
    return {
        "series": resample(rows, lambda r: r["series"]),
        "last_pick_team": resample(rows, lambda r: r["opponent"]),
        "team_matchup": resample(rows, lambda r: pair[r["ref"]]),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "snapshots", type=Path, help="directory of the five pinned public snapshots"
    )
    parser.add_argument(
        "--forecasts", type=Path, default=DATA / "closing-forecasts.json"
    )
    parser.add_argument("--results", type=Path, default=DATA / "closing-results.json")
    parser.add_argument(
        "--boundary", action="store_true", help="also check timing and hidden fields"
    )
    args = parser.parse_args()
    try:
        result = replay(
            args.snapshots,
            json.loads(args.forecasts.read_bytes()),
            json.loads(args.results.read_bytes()),
            boundary=args.boundary,
        )
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
