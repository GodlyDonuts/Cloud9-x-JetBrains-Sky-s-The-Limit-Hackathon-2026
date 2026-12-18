"""Paired scoring for the preregistered two-name turn-17 replay.

Order is deliberate. The freeze writes proposals and evidence without labels.
Only the later reveal matches them to the three draft actions that followed.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime
import json
from pathlib import Path
from random import Random

from .closing import Chronology, FEATURES, METHODS
from .closing_data import (
    FILES,
    TARGETS,
    CALENDAR,
    METADATA,
    load,
    opening,
    inventory,
    table,
)
from .role_transfer import ROLES, file_sha256, object_sha256

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "metis" / "open"
PROTOCOL = ROOT / "docs" / "CLOSING_PROTOCOL.md"
DESIGN = "2bd9d546afcbdd5060e8de492a1294729fce1587482df4d4a638404df02fc849"
DRAWS = 20000
SEED = 17702025
CONTROLS = METHODS[1:]


def choice(model, cutoff):
    versions = [
        v for v in model["versions"] if datetime.fromisoformat(v["date"]) <= cutoff
    ]
    current = max(versions, key=lambda x: x["date"])
    if datetime.fromisoformat(current["last"]) > datetime.fromisoformat(
        current["date"]
    ):
        raise ValueError("Fitted after the declared time.")
    return current


def case(board, version):
    """No labels, including player assignments, are passed into this function."""
    op = board.op
    tips = board.forecast(version["weights"])
    proposals = sorted({n for shortlist in tips.values() for n in shortlist})
    imported = []
    for name in board.options:
        together, source = board.transfer(name)
        if not together and source >= 2:
            imported.append(name)
    examples = {}
    for name in proposals:
        together, source = board.transfer(name)
        examples[name] = [
            board.annual.team[board.team, name],
            board.recent.picked[name],
            together,
            source,
            board.old.last[name],
        ]
    role = board.role_mix()
    return dict(
        ref=op.ref,
        first=op.first,
        second=op.second,
        teams=op.names,
        league=op.league,
        patch=op.patch,
        game=op.number,
        cutoff=op.cutoff.isoformat(),
        bans=op.bans,
        locked=sorted(op.locked),
        candidates=len(board.options),
        pool=object_sha256(board.options),
        version=version["date"],
        role=ROLES[max(range(len(role)), key=role.__getitem__)],
        tips=tips,
        evidence=examples,
        transfer=imported,
    )


def freeze(directory, model):
    """Produce suggestions in fixture order without opening a scoring path."""
    base, _ = load(directory, 2024)
    dev, _ = load(directory)
    target, quality = load(directory, targets=True)
    calendar, summary = inventory(directory)
    history = Chronology([*base, *dev, *target])
    rows = []
    accepted = set()
    for group in target:
        if group.best_of == 1:
            continue
        selected = choice(model, group.cutoff)
        for i in range(len(group.maps)):
            board = history.view(opening(group, i))
            rows.append({**case(board, selected), "series": group.maps[0].ref})
        accepted.add(group.maps[0].ref)
    quarantine = []
    seats = table(directory, 2025, TARGETS, "teams", METADATA)
    for ref, (s, t, bo) in calendar.items():
        if bo == 1 or ref in accepted:
            continue
        for g in s.games:
            quarantine.append(
                dict(
                    league=g.league,
                    cutoff=t.isoformat(),
                    series=ref,
                    ref=g.game_id,
                    teams=[
                        r["team_name"]
                        for r in sorted(seats[g.game_id], key=lambda v: v["side"])
                    ],
                    game=g.number,
                )
            )
    if len(rows) + len(quarantine) != 435:
        raise ValueError("The complete test inventory changed.")
    return dict(
        methods=METHODS,
        sources=FILES,
        calendar=CALENDAR,
        index=summary["index"],
        protocol=DESIGN,
        fitted=object_sha256(model),
        audit=quality,
        rows=rows,
        quarantine=quarantine,
    )


def outcomes(directory, proposals):
    """Attach only now the held-out actions and the final position if available."""
    base, _ = load(directory, 2024)
    dev, _ = load(directory)
    target, _ = load(directory, targets=True)
    history = Chronology([*base, *dev, *target])
    rows = []
    cursor = iter(proposals["rows"])
    for group in target:
        if group.best_of == 1:
            continue
        for i, g in enumerate(group.maps):
            entry = next(cursor)
            op = opening(group, i)
            board = history.view(op)
            if op.ref != entry["ref"] or object_sha256(board.options) != entry["pool"]:
                raise ValueError("Opening or historical pool drifted.")
            f, s = g.picks
            answer = s[-1]
            prior, abroad = board.transfer(answer)
            rows.append(
                dict(
                    ref=op.ref,
                    end=[*f[3:], answer],
                    role=g.roles[1][-1] if g.roles[1] else None,
                    available=answer in board.options,
                    earlier=prior,
                    foreign=abroad,
                )
            )
    if next(cursor, None) is not None:
        raise ValueError("Unexpected proposal map.")
    return rows


def score_rows(proposals, labels):
    """Quarantined fixtures remain in every primary denominator as misses."""
    if [r["ref"] for r in proposals["rows"]] != [r["ref"] for r in labels]:
        raise ValueError("Labels must match proposal order.")
    combined = []
    for r, out in zip(proposals["rows"], labels):
        if len(out["end"]) != 3:
            raise ValueError("A held-out finish needs exactly three picks.")
        answer = out["end"][-1]
        record = dict(
            league=r["league"],
            series=r["series"],
            opponent=r["teams"][1],
            game=r["game"],
            ref=r["ref"],
            cutoff=r["cutoff"],
            valid=True,
            available=out["available"],
            unseen=not out["earlier"],
            transfer=not out["earlier"] and out["foreign"] >= 2,
        )
        for method in METHODS:
            tips = r["tips"][method]
            if len(set(tips)) != len(tips) or len(tips) > 2:
                raise ValueError("A shortlist contains repeated or excess names.")
            tagged = [name for name in tips if name in r["transfer"]]
            record[method] = dict(
                hit=int(answer in tips),
                first=int(answer in tips[:1]),
                slots=len(tips),
                taken=sum(n in out["end"][:2] for n in tips),
                signals=len(tagged),
                matched=int(answer in tagged),
            )
        combined.append(record)
    for r in proposals["quarantine"]:
        combined.append(
            dict(
                ref=r["ref"],
                league=r["league"],
                cutoff=r["cutoff"],
                series=r["series"],
                opponent=r["teams"][1],
                game=r["game"],
                valid=False,
                available=None,
                unseen=False,
                transfer=False,
                **{
                    m: dict.fromkeys(
                        ["hit", "first", "slots", "taken", "signals", "matched"], 0
                    )
                    for m in METHODS
                },
            )
        )
    if len({r["ref"] for r in combined}) != len(combined):
        raise ValueError("Duplicate game reference.")
    return sorted(combined, key=lambda r: (r["cutoff"], r["series"], r["game"]))


def aggregate(rows):
    result = dict(
        n=len(rows),
        series=len({r["series"] for r in rows}),
        quarantined=sum(not r["valid"] for r in rows),
        missing=sum(r["available"] is False for r in rows),
        newToTeam=sum(r["unseen"] for r in rows),
        withForeign=sum(r["transfer"] for r in rows),
    )
    for method in METHODS:
        values = {
            k: sum(r[method][k] for r in rows)
            for k in ["hit", "first", "slots", "taken", "signals", "matched"]
        }
        values["false"] = values["signals"] - values["matched"]
        values["hitNew"] = sum(r[method]["hit"] for r in rows if r["unseen"])
        values["hitForeign"] = sum(r[method]["hit"] for r in rows if r["transfer"])
        result[method] = values
    return result


def paired(rows, *, draws=DRAWS):
    """One-sided 98.75% percentile bounds from paired, league-stratified series draws."""
    groups = defaultdict(dict)
    for r in rows:
        v = groups[r["league"]].setdefault(r["series"], [0, 0, 0, 0, 0])
        v[0] += 1
        for i, m in enumerate(CONTROLS, 1):
            v[i] += r["model"]["hit"] - r[m]["hit"]
    strata = [list(groups[league].values()) for league in TARGETS]
    if any(not group for group in strata):
        raise ValueError("Both leagues are required for uncertainty estimates.")
    rng = Random(SEED)
    deltas = [[] for m in CONTROLS]
    for _ in range(draws):
        n = a = b = c = d = 0
        for group in strata:
            for _ in group:
                g, u, v, w, z = group[rng.randrange(len(group))]
                n += g
                a += u
                b += v
                c += w
                d += z
        for values, delta in zip(deltas, (a, b, c, d)):
            values.append(delta / n)
    k = max(0, draws // 80 - 1)
    return {m: sorted(v)[k] for m, v in zip(CONTROLS, deltas)}


def report(proposals, labels, *, draws=DRAWS):
    rows = score_rows(proposals, labels)
    all_games = aggregate(rows)
    later = aggregate([r for r in rows if r["game"] > 1])
    leagues = {}
    by_game = {}
    for k in TARGETS:
        chosen = [r for r in rows if r["league"] == k]
        leagues[k] = aggregate(chosen)
        by_game[k] = {
            str(n): aggregate([r for r in chosen if r["game"] == n])
            for n in range(1, 6)
        }
    bounds = paired(rows, draws=draws)
    comparisons = {}
    for m in CONTROLS:

        def net(block):
            return block["model"]["hit"] - block[m]["hit"]

        excluded = []
        for team in sorted({r["opponent"] for r in rows}):
            kept = [r for r in rows if r["opponent"] != team]
            if kept:
                excluded.append(
                    (
                        sum(r["model"]["hit"] - r[m]["hit"] for r in kept) / len(kept),
                        team,
                    )
                )
        if not excluded:
            raise ValueError("Need multiple opponents to test dependence.")
        worst, team = min(excluded)
        margin = net(all_games)
        decisions = dict(
            minimum=20 * margin >= all_games["n"],
            direction=all(net(b) > 0 for b in [later, *leagues.values()]),
            interval=bounds[m] > 0,
        )
        comparisons[m] = dict(
            extra=margin,
            gain=margin / all_games["n"],
            lower=bounds[m],
            worstLeaveOut=worst,
            excluded=team,
            checks=decisions,
            passes=all(decisions.values()),
        )
    return dict(
        pooled=all_games,
        later=later,
        leagues=leagues,
        byGame=by_game,
        scheduled={m: all_games[m]["hit"] / (all_games["n"] + 3) for m in METHODS},
        comparisons=comparisons,
        passes=all(v["passes"] for v in comparisons.values()),
        draws=draws,
        seed=SEED,
    )


WEIGHTS = "af6950c404546aaef86382e1e7c0852738f6f12ad1b8507b0db7c2214ea0516c"


def coefficients():
    if file_sha256(PROTOCOL) != DESIGN:
        raise ValueError("Registered test rules have changed.")
    model = json.loads((DATA / "closing-weights.json").read_bytes())
    if object_sha256(model) != WEIGHTS or tuple(model["features"]) != FEATURES:
        raise ValueError("Fitted model or feature order changed.")
    return model


def main():
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshots", type=Path)
    parser.add_argument("result", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--forecast", action="store_true")
    mode.add_argument("--reveal", type=Path, metavar="FORECAST")
    parser.add_argument(
        "--expected", help="SHA-256 of the precommitted forecast object"
    )
    options = parser.parse_args()
    if options.result.exists():
        parser.error("Use a new path to preserve earlier results.")
    model = coefficients()
    if options.forecast:
        if options.expected:
            parser.error("--expected is for reveal only.")
        product = freeze(options.snapshots, model)
        print(
            "Predictions",
            len(product["rows"]),
            "quarantined",
            len(product["quarantine"]),
        )
    else:
        proposals = json.loads(options.reveal.read_bytes())
        if (
            object_sha256(proposals) != options.expected
            or proposals["fitted"] != WEIGHTS
            or proposals["protocol"] != DESIGN
        ):
            raise ValueError(
                "Pass the frozen prediction digest and exact matching forecast."
            )
        labels = outcomes(options.snapshots, proposals)
        evaluation = report(proposals, labels)
        product = dict(forecasts=options.expected, labels=labels, summary=evaluation)
        for k in ("pooled", "later"):
            group = evaluation[k]
            print(k, group["n"], {m: group[m]["hit"] for m in METHODS})
        print("Met all registered criteria", evaluation["passes"])
    options.result.parent.mkdir(exist_ok=True, parents=True)
    with options.result.open("x", encoding="utf-8") as stream:
        json.dump(
            product, stream, sort_keys=True, ensure_ascii=False, separators=(",", ":")
        )
        stream.write("\n")
    print("Object SHA-256", object_sha256(product))


if __name__ == "__main__":
    main()
