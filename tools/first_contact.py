"""Audit role-matched precedents in the public 2026 ChainCC archive.

Use all leagues with valid, role-labelled sides. This is descriptive follow-up
to the Annie exercise. Historical counts inform a separate robustness comparison.
Results never set roster permissions or enter the strategy ranking.
"""

import argparse
from collections import Counter, defaultdict
import hashlib
from pathlib import Path

from metis.clubs import ROLES
from metis.fifth import domain
from metis.relay import exercise, fifth_rules, traits
from metis.reserve_forecast import (
    FILES,
    TEAM_FIELDS,
    PLAYER_FIELDS,
    fixture_for,
    provenance,
)
from metis.role_transfer import csv_rows, validate_draft
from .roster_window import DEST, serialize

TARGET = DEST / "first-contact.json"
EXPECTED = "0428e2468e666b8e188da128c7cb7abaf1d3e8e97475d28e61398729ff566f23"
EARLIER = "2026-06-13"
GOLD = ("goldat10", "goldat15", "golddiffat10", "golddiffat15")


def differences(team, rows, teams, players):
    """Gold gaps by role. Preserve missingness rather than inferring zero."""
    away = next(t for t in teams if t["side"] != team["side"])
    foes = {p["position"]: p for p in players if p["side"] == away["side"]}
    values = []
    for key, diff in zip(GOLD[:2], GOLD[2:]):
        if any(not x[col] for x in teams + players for col in (key, diff)):
            return None
        mine, theirs = int(team[key]), int(away[key])
        delta = [int(rows[r][key]) - int(foes[r][key]) for r in ROLES]
        if (
            mine != sum(int(p[key]) for p in rows.values())
            or theirs != sum(int(p[key]) for p in foes.values())
            or mine - theirs != int(team[diff])
            or theirs - mine != int(away[diff])
            or any(
                d != int(rows[k][diff]) or -d != int(foes[k][diff])
                for k, d in zip(ROLES, delta)
            )
        ):
            return None
        values.append(delta)
    return values


def sides(ref, teams, players):
    """Check both sides even when only one side is ultimately retained."""
    try:
        fixture = fixture_for(ref, teams)
    except (ValueError, IndexError):
        return None
    if not fixture.valid or fixture.date.year != 2026 or not fixture.league:
        return None
    if not validate_draft(fixture, teams, players):
        return None
    if {t["result"] for t in teams} != {"TRUE", "FALSE"}:
        return None
    result = []
    for team in sorted(teams, key=lambda t: t["side"]):
        rows = {p["position"]: p for p in players if p["side"] == team["side"]}
        if len({p["playername"].strip() for p in rows.values()}) != 5:
            return None
        if any(p["result"] != team["result"] for p in rows.values()):
            return None
        result.append(
            dict(
                team=team["team_name"],
                vs=team["opponent_team_name"],
                won=team["result"] == "TRUE",
                gold=differences(team, rows, teams, players),
                roles=[(rows[k]["playername"], rows[k]["champion"]) for k in ROLES],
                other=[
                    next(
                        p["champion"]
                        for p in players
                        if p["position"] == k and p["side"] != team["side"]
                    )
                    for k in ROLES
                ],
            )
        )
    return result


def grouped(rows, fields):
    records = defaultdict(list)
    for row in rows:
        if row["year"] == "2026":
            records[row["game_id"]].append(
                {k: row[k] for k in (*fields, "result", *GOLD)}
            )
    return records


def join(players, teams):
    tables = grouped(teams, TEAM_FIELDS)
    seats = grouped(players, PLAYER_FIELDS)
    complete = project(tables, seats)
    relaxed = {
        ref: [
            row if row["team_id"] else {**row, "team_id": "within-game/" + row["side"]}
            for row in rows
        ]
        for ref, rows in tables.items()
    }
    # Sensitivity only. Use a local side key for validation when a stable
    # ID is missing. Never join these identities across games.
    extra = project(relaxed, seats)
    known = {g["ref"] for g in complete["games"]}
    extra["games"] = [g for g in extra["games"] if g["ref"] not in known]
    complete["inclusive"] = extra
    return complete


def project(tables, seats):
    names = set(tables) | set(seats)
    stats = Counter()
    lineups = []
    pairs = defaultdict(Counter)
    examples = defaultdict(list)
    roles = domain(exercise(fifth_rules(16)))
    tags = traits(fifth_rules(0))
    unknown = Counter()
    dates = []
    for ref in sorted(names):
        duo = sides(ref, tables[ref], seats[ref])
        if not duo:
            stats["excluded"] += 1
            continue
        t = tables[ref][0]
        dates.append(t["date"])
        patch = t["patch"] in {"16.11", "26.11"}
        prior = t["date"][:10] < EARLIER
        stats["prior"] += prior
        stats["priorBoard"] += prior and patch
        stats["games"] += 1
        stats["board"] += patch
        for side in duo:
            lineup = [n for _, n in side["roles"]]
            top, jungle, mid, bot, sup = lineup
            pair = top in roles["top"] and jungle in roles["jungle"]
            core = [mid, bot, sup] == ["Annie", "Yunara", "Lulu"]
            if pair:
                counts = pairs[top + "|" + jungle]
                counts["all"] += 1
                counts["patch"] += patch
                counts["prior"] += prior
                counts["priorBoard"] += prior and patch
                counts["priorAnnie"] += prior and mid == "Annie"
                counts["priorCore"] += prior and core
                counts["withAnnie"] += mid == "Annie"
                counts["withLulu"] += sup == "Lulu"
                counts["withCore"] += core
                if prior and (patch or [top, jungle] == ["Jax", "Vi"]):
                    examples[top + "|" + jungle].append(
                        [
                            t["date"][:10],
                            t["league"],
                            side["team"],
                            side["vs"],
                            int(t["game_number"]),
                            ref,
                            t["patch"],
                            side["roles"][0][0],
                            side["roles"][1][0],
                            mid,
                        ]
                    )
            contact = jungle == "Wukong" and (top == "Jayce" or mid == "Annie")
            if not (contact or (pair and core)):
                continue
            unknown.update(n for n in lineup if n not in tags)
            lineups.append(
                dict(
                    ref=ref,
                    at=t["date"],
                    league=t["league"],
                    game=int(t["game_number"]),
                    patch=t["patch"],
                    starts=[n for n in lineup if "start" in tags.get(n, ())],
                    **side,
                )
            )
    return dict(
        scope=dict(
            ids=len(names),
            games=stats["games"],
            excluded=stats["excluded"],
            before=EARLIER,
            prior=stats["prior"],
            priorBoard=stats["priorBoard"],
            board=stats["board"],
            first=min(dates, default="")[:10],
            last=max(dates, default="")[:10],
            unknown=dict(sorted(unknown.items())),
        ),
        pairs=dict(sorted(pairs.items())),
        examples={k: sorted(rows) for k, rows in sorted(examples.items())},
        games=sorted(lineups, key=lambda x: (x["at"], x["ref"])),
    )


def extract(directory):
    provenance(directory)
    return join(*(csv_rows(directory / FILES[k][0]) for k in ("players", "teams")))


def rebuild(directory, write=False):
    if directory.resolve().is_relative_to(DEST.parents[1]):
        raise ValueError("Keep public snapshots outside the repository.")
    report = extract(directory)
    payload = serialize(report)
    digest = hashlib.sha256(payload).hexdigest()
    if EXPECTED and digest != EXPECTED:
        raise ValueError("Changed role evidence. Review before updating.")
    if write:
        TARGET.write_bytes(payload)
    elif TARGET.read_bytes() != payload:
        raise ValueError("Projection changed.")
    print(f"{report['scope']} · {len(report['games'])} games · {digest}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    rebuild(args.directory, args.write)
