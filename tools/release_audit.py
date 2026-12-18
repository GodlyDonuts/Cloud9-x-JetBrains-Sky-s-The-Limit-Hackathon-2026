"""Replay the registered warning rules on two previously set-aside events.

Generate a forecast-only file with freeze. Record its SHA-256 before handing
that file to reveal. The judge build runs both steps without NumPy or SciPy.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
from random import Random

from metis.ban_release import (
    FIRST,
    SECOND,
    HISTORY,
    PILOT_END,
    History,
    Snapshot,
    Opening,
    Series,
    load,
    public_state,
)
from metis.reserve_forecast import FILES
from tools.release_study import ordered, rankings

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "metis" / "open" / "release-weights.json"
PROTOCOL = ROOT / "docs" / "RELEASE_PROTOCOL.md"
WEIGHTS_HASH = "dbf34e2054ba1b1d9dd1b4184b0287bc8ad3b39a3b405ae8957ab3464b4716ee"
PROTOCOL_HASH = "dc2ab562289421fba29cf423d61ded3c2e3d231d825c4cb0e0fe8b327034b44c"
EVENTS = ("DCGI", "WLDs")
END = datetime(2026, 12, 1)
METHODS = (
    "presence",
    "openers",
    "prior_ban",
    "ban_history",
    "second_presence",
    "second_history",
    "history",
    "merged",
    "series",
)
SEED = 6172026
REPEATS = 5000


def canonical(value):
    return (
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
    ).encode()


def checksum(raw):
    return sha256(raw).hexdigest()


def locked_model():
    # Ignore a checkout's line-ending conversion only.
    def verified(path, digest):
        raw = path.read_bytes().replace(b"\r\n", b"\n")
        if checksum(raw) != digest:
            raise ValueError(f"Changed frozen artifact {path.name}.")
        return raw

    verified(PROTOCOL, PROTOCOL_HASH)
    return json.loads(verified(MODEL, WEIGHTS_HASH))


def forecast(history: Snapshot, opening: Opening, past: Series, seat: int, model):
    """Outcome-free boundary. There is no current draft or final roster here."""
    if not isinstance(history, Snapshot):
        raise ValueError("Forecasts require an isolated snapshot.")
    locks, _, _ = public_state(opening, past)
    names = history.candidates(opening, past)
    ranks, scores, features = rankings(history, opening, past, seat, names, model)
    if set(ranks) != set(METHODS) or any(
        set(v) != set(names) or len(v) != len(names) for v in ranks.values()
    ):
        raise ValueError("Unequal choice sets.")
    prior = past[-1].opening
    previous_seat = prior.teams.index(opening.teams[seat])
    early = [sorted(set(group).intersection(names)) for group in prior.bans]
    selected = next(iter(ranks["series"]), None)
    indices = {
        name: order.index(selected) + 1 if selected else None for name, order in ranks.items()
    }
    columns = features.get(selected, ())
    coefs = model["coefficients"]["series"]
    addition = sum(c * w for c, w in zip(columns[len(HISTORY) :], coefs[len(HISTORY) :]))
    return {
        "event": opening.league,
        "at": opening.at.isoformat(),
        "game": opening.number,
        "series": past[0].opening.ref,
        "ref": opening.ref,
        "freeze": history.as_of.isoformat(),
        "latest": history.latest.isoformat(),
        "patch": opening.patch,
        "seat": seat,
        "color": opening.sides[seat],
        "club": opening.names[seat],
        "other": opening.names[1 - seat],
        "swapped": seat != previous_seat,
        "previous_bans": prior.bans,
        "current_bans": opening.bans,
        "released": early,
        "prior_picks": sorted(locks),
        "choices": len(names),
        "prior_late": past[-1].late_bans,
        "universe": list(names),
        "warnings": {k: ranks[k][:3] for k in METHODS},
        "full_choice_rank": indices,
        "series_increment": round(addition, 6) if selected else None,
        "history_rank": ranks["history"],
        "series_rank": ranks["series"],
        "veto_free_rank": sorted(
            names,
            key=lambda c: round(
                scores["series"][c]
                - sum(a * b for a, b in zip(features[c][len(HISTORY) :], coefs[len(HISTORY) :])),
                6,
            ),
            reverse=True,
        ),
    }


def inputs(directory):
    model = locked_model()
    earlier, domestic_coverage, check = load(directory)
    tournaments, coverage, _ = load(directory, EVENTS, PILOT_END, END)
    return (
        model,
        earlier,
        tournaments,
        {
            "international": coverage,
            "domestic": domestic_coverage,
            "order_proxy": check,
        },
    )


def make_forecasts(model, earlier, tournaments, coverage):
    rows = []
    for event in EVENTS:
        current = ordered([s for s in tournaments if s[0].opening.league == event])
        history = History([*earlier, *current])
        for series in current:
            history.advance(series[0].opening.at)
            for i, g in enumerate(series[1:], 1):
                view = history.view(g.opening)
                for seat in (FIRST, SECOND):
                    rows.append(forecast(view, g.opening, series[:i], seat, model))
    if len({(r["ref"], r["seat"]) for r in rows}) != len(rows):
        raise ValueError("Non-unique decision keys.")
    return {
        "format": "metis-opening-warnings-1",
        "protocol": PROTOCOL_HASH,
        "model": WEIGHTS_HASH,
        "snapshots": {filename: digest for filename, digest in FILES.values()},
        "coverage": coverage,
        "rows": rows,
    }


def prediction_bytes(replay):
    # Keep prior drafts from other target rows out of the persisted file.
    keep = ("event", "ref", "seat", "warnings")
    return canonical(
        {
            **{k: v for k, v in replay.items() if k != "rows"},
            "records_sha256": checksum(canonical(replay["rows"])),
            "rows": [{k: r[k] for k in keep} for r in replay["rows"]],
        }
    )


def freeze(directory, path):
    raw = prediction_bytes(make_forecasts(*inputs(directory)))
    path.write_bytes(raw)
    return checksum(raw)


def verify_file(path, expected, recomputed):
    raw = path.read_bytes()
    if not expected or checksum(raw) != expected:
        raise ValueError("The saved forecast bytes do not match the committed checksum.")
    if raw != prediction_bytes(recomputed):
        raise ValueError("The saved forecasts do not match this replay.")


def grade(r, picks, opposing):
    if len(set(picks + opposing)) != 6:
        raise ValueError("A target needs all six opening picks.")
    if set(picks + opposing).intersection(
        (*r["prior_picks"], *r["current_bans"][0], *r["current_bans"][1])
    ):
        raise ValueError("A locked champion was picked.")

    def hit(warning):
        return int(bool(warning) and warning[0] in picks)

    record = {
        k: v
        for k, v in r.items()
        if k not in ("history_rank", "series_rank", "veto_free_rank", "universe")
    }
    record.update(
        picks=picks,
        opposing=opposing,
        hits={k: hit(r["warnings"][k]) for k in METHODS},
        top3={k: len(set(r["warnings"][k]).intersection(picks)) for k in METHODS},
        missing=sum(c not in r["universe"] for c in picks),
        places={
            c: [
                r[k].index(c) + 1 if c in r[k] else None
                for k in ("history_rank", "series_rank", "veto_free_rank")
            ]
            for c in sorted(
                set(picks + opposing)
                | set(r["released"][0] + r["released"][1])
                | {v[0] for v in r["warnings"].values() if v}
            )
        },
    )
    return record


def scores(rows):
    n = len(rows)
    totals = {k: sum(r["hits"][k] for r in rows) for k in METHODS}
    top3 = {k: sum(r["top3"][k] for r in rows) for k in METHODS}
    compare = {}
    for k in METHODS:
        gain = sum(r["hits"]["series"] and not r["hits"][k] for r in rows)
        harm = sum(r["hits"][k] and not r["hits"]["series"] for r in rows)
        compare[k] = {
            "gain": gain,
            "harm": harm,
            "net": gain - harm,
            "changed": sum(r["warnings"][k][:1] != r["warnings"]["series"][:1] for r in rows),
        }
    return {
        "decisions": n,
        "series": len({r["series"] for r in rows}),
        "hits": totals,
        "top3": top3,
        "differences": compare,
        "unsupported_picks": sum(r["missing"] for r in rows),
    }


def opportunities(rows):
    # Both forecasts concern the same six earlier bans. Count the current
    # first seat only and credit only its actual opening picks.
    for r in rows:
        if r["seat"] == FIRST:
            for source, bans in enumerate(r["released"]):
                for champion in bans:
                    yield (r["event"], champion, source, int(champion in r["picks"]))


def rates(entries):
    stats = [[0, 0], [0, 0]]
    for _, _, seat, hit in entries:
        stats[seat][0] += hit
        stats[seat][1] += 1
    a, b = stats
    diff = b[0] / b[1] - a[0] / a[1] if a[1] and b[1] else None
    return {"previous_first": a, "previous_second": b, "gap": diff}


def adjusted(rows):
    entries = list(opportunities(rows))
    groups = defaultdict(list)
    for entry in entries:
        groups[entry[:2]].append(entry)
    weight = covered = paired = 0
    total = 0.0
    for group in groups.values():
        result = rates(group)
        if result["gap"] is not None:
            w = min(result["previous_first"][1], result["previous_second"][1])
            total += w * result["gap"]
            weight += w
            paired += 1
            covered += len(group)
    leave_one_out = []
    for name in sorted({e[1] for e in entries}):
        gap = rates(e for e in entries if e[1] != name)["gap"]
        if gap is not None:
            leave_one_out.append(gap)
    return {
        "matched_strata": paired,
        "strata": len(groups),
        "weight": weight,
        "matched_opportunities": covered,
        "opportunities": len(entries),
        "adjusted_gap": total / weight if weight else None,
        "omit_champion_range": [min(leave_one_out), max(leave_one_out)] if leave_one_out else None,
    }


def bounds(values):
    if not values:
        return None
    v = sorted(values)
    return [v[int(f * (len(v) - 1))] for f in (0.025, 0.975)]


def intervals(rows, repeats=REPEATS):
    # Cluster contributions permit identical paired draws for every estimate.
    series = defaultdict(list)
    for row in rows:
        series[row["event"], row["series"]].append(row)
    strata = []
    for event in EVENTS:
        values = []
        for (league, ref), group in sorted(series.items()):
            if league != event:
                continue
            result = scores(group)
            entry = rates(opportunities(group))
            values.append(
                (
                    len(group),
                    result["differences"]["history"]["net"],
                    result["differences"]["ban_history"]["net"],
                    *entry["previous_first"],
                    *entry["previous_second"],
                )
            )
        strata.append(values)
    rng = Random(SEED)
    history, combo, interpretation = [], [], []
    for _ in range(repeats):
        sample = [rng.choice(g) for g in strata for _ in g]
        if not sample:
            break
        total, vs_history, vs_combo, a, n, b, m = map(sum, zip(*sample))
        history.append(vs_history / total)
        combo.append(vs_combo / total)
        if n and m:
            interpretation.append(b / m - a / n)
    return {
        "replicates": repeats,
        "seed": SEED,
        "history": bounds(history),
        "ban_history": bounds(combo),
        "interpretation": bounds(interpretation),
        "valid_interpretation_draws": len(interpretation),
    }


def decisions(totals, coverage, ci):
    pooled = totals["all"]
    n = pooled["decisions"]
    hits = pooled["hits"]
    valid = pooled["series"] >= 30 and all(
        coverage[e].get("indexed_later", 0) > 0
        and totals[e]["decisions"] * 5 >= 8 * coverage[e]["indexed_later"]
        for e in EVENTS
    )
    checks = {
        "sample": valid,
        "minimum_gain": bool(n) and 100 * (hits["series"] - hits["history"]) >= 4 * n,
        "each_event": all(totals[e]["differences"]["history"]["net"] > 0 for e in EVENTS),
        "lower_bound": bool(ci["history"]) and ci["history"][0] > 0,
        "simple_rules": all(hits["series"] > hits[k] for k in ("presence", "openers", "prior_ban")),
    }
    passed = all(checks.values())
    extra = {
        "primary": passed,
        "minimum_gain": bool(n) and 100 * (hits["series"] - hits["ban_history"]) >= 2 * n,
        "no_reversal": all(totals[e]["differences"]["ban_history"]["net"] >= 0 for e in EVENTS),
        "lower_bound": bool(ci["ban_history"]) and ci["ban_history"][0] > 0,
    }
    return {
        "primary": passed,
        "complexity": all(extra.values()),
        "gates": checks,
        "extra_gates": extra,
    }


def report(frozen, tournaments, digest):
    labels = {game.opening.ref: game.picks for series in tournaments for game in series[1:]}
    rows = []
    for r in frozen["rows"]:
        actual = labels[r["ref"]]
        seat = r["seat"]
        rows.append(grade(r, actual[seat][:3], actual[1 - seat][:3]))
    if {(r["ref"], r["seat"]) for r in rows} != {
        (ref, s) for ref in labels for s in (FIRST, SECOND)
    }:
        raise ValueError("The forecast and label sets differ.")
    groups = {
        "all": rows,
        **{k: [r for r in rows if r["event"] == k] for k in EVENTS},
        **{k: [r for r in rows if r["seat"] == i] for i, k in enumerate(("first", "second"))},
    }
    totals = {k: scores(v) for k, v in groups.items()}
    ci = intervals(rows)
    status = decisions(totals, frozen["coverage"]["international"], ci)

    def find_case(win):
        eligible = [r for r in rows if r["hits"]["series"] == win and r["hits"]["history"] != win]
        if not eligible:
            return None
        r = min(
            eligible,
            key=lambda x: (-x["full_choice_rank"]["history"], x["at"], x["ref"], x["seat"]),
        )
        return [r["ref"], r["seat"]]

    return {
        **{k: v for k, v in frozen.items() if k not in ("format", "rows")},
        "format": "metis-opening-test-1",
        "forecast_sha256": digest,
        "credit": "Adapted by MĒTIS from the ChainCC League of Legends dataset (CC BY 4.0), retrieved 17 December 2026. Validated game sequences, recomputed rankings and aggregated opening choices.",
        "source": "https://chaincc.lol/free/data",
        "license": "https://creativecommons.org/licenses/by/4.0/",
        "counts": totals,
        "intervals": ci,
        "verdict": status,
        "illustrations": {"gain": find_case(1), "loss": find_case(0)},
        "interpretation": {
            k: {
                "all": rates(opportunities(g)),
                "swapped": rates(opportunities(r for r in g if r["swapped"])),
                "retained": rates(opportunities(r for r in g if not r["swapped"])),
                **adjusted(g),
            }
            for k, g in groups.items()
            if k not in ("first", "second")
        },
        "decisions": rows,
    }


def reveal(directory, path, digest):
    model, earlier, tournaments, coverage = inputs(directory)
    frozen = make_forecasts(model, earlier, tournaments, coverage)
    verify_file(path, digest, frozen)
    return report(frozen, tournaments, digest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="stage", required=True)
    for name in ("freeze", "reveal"):
        p = sub.add_parser(name)
        p.add_argument("directory", type=Path)
        p.add_argument("forecasts", type=Path)
        if name == "reveal":
            p.add_argument("digest")
            p.add_argument("report", type=Path)
    opts = parser.parse_args()
    if opts.stage == "freeze":
        print(freeze(opts.directory, opts.forecasts))
        return
    if opts.report.resolve() == opts.forecasts.resolve():
        raise ValueError("Keep the forecast bytes separate.")
    result = reveal(opts.directory, opts.forecasts, opts.digest)
    opts.report.write_bytes(canonical(result))
    print(result["counts"]["all"]["hits"])
    print(result["verdict"])


if __name__ == "__main__":
    main()
