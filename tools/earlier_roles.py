"""Build the optional older role evidence, independently of all draft scores.

Usage: python3 -m tools.earlier_roles /path/to/public/snapshots
"""

import argparse
from collections import Counter, defaultdict
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path

from metis.catalog import CHAMPIONS
from metis.closing_data import checked
from metis.clubs import POSITION, ROLES
from metis.reserve_forecast import scoped_rows, PLAYER_FIELDS, TEAM_FIELDS
from .players import DEST

TARGET = DEST / "earlier-roles.json"
EXPECTED = "8084e9a2f310aa67233773bf7ed8a945955b554ab350a8612448d494085ca216"
LIQUID = ("Team Liquid",)
CLOUD = ("Cloud9",)
CROSSWALK = {
    2024: {
        "Frog": ("DRX",),
        "Blaber": CLOUD,
        "Yeon": LIQUID,
        "CoreJJ": LIQUID,
        "Morgan": ("HANJIN BRION",),
        "Josedeodo": ("Estral Esports",),
        "Quid": ("100 Thieves",),
        "FBI": ("NRG",),
        "Ackerman": ("Estral Esports",),
    },
    2025: {
        "Blaber": CLOUD,
        "Loki": CLOUD,
        "Yeon": LIQUID,
        "CoreJJ": LIQUID,
        "Morgan": ("HANJIN BRION",),
        "Josedeodo": ("Isurus", "Isurus Estral"),
        "Quid": ("100 Thieves",),
        "FBI": ("100 Thieves",),
        "Ackerman": ("Isurus", "Isurus Estral"),
    },
}
LEAGUES = {
    2024: ("LCK", "LCS", "LLA", "MSI", "WLDs", "EWC"),
    2025: ("LCK", "LTA N", "LTA S", "LTA", "MSI", "WLDs", "EWC"),
}


def rows_for(directory, year, kind):
    fields = TEAM_FIELDS if kind == "teams" else PLAYER_FIELDS
    return scoped_rows(
        checked(directory, year, kind),
        LEAGUES[year],
        datetime(year, 1, 1),
        datetime(year + 1, 1, 1),
        fields,
    )


def extract(directory, year):
    archive = CROSSWALK[year]
    chosen = set()
    records = defaultdict(list)
    for row in rows_for(directory, year, "players"):
        ref = row["game_id"]
        records[ref].append(row)
        name = row["playername"]
        if name in POSITION:
            if (
                row["team_name"] not in archive.get(name, ())
                or row["position"] != POSITION[name]
            ):
                raise ValueError(f"Review {year} identity for {name} in {ref}")
            chosen.add(ref)
    teams = defaultdict(list)
    for row in rows_for(directory, year, "teams"):
        if row["game_id"] in chosen:
            teams[row["game_id"]].append(row)
    starts = []
    for ref in sorted(chosen):
        pair = teams[ref]
        seats = records[ref]
        if (
            len(pair) != 2
            or len(seats) != 10
            or {t["side"] for t in pair} != {"Blue", "Red"}
            or len({p["champion"] for p in seats}) != 10
            or any(p["champion"] not in CHAMPIONS for p in seats)
            or len(
                {(r["date"], r["league"], r["patch"], r["game_number"]) for r in pair}
            )
            != 1
        ):
            raise ValueError(f"Incomplete sides in {ref}")
        for team in pair:
            side = [p for p in seats if p["team_name"] == team["team_name"]]
            if (
                len(side) != 5
                or {p["position"] for p in side} != set(ROLES)
                or team["opponent_team_name"]
                not in {t["team_name"] for t in pair} - {team["team_name"]}
                or any(
                    p[k] != team[k]
                    for p in side
                    for k in (
                        "side",
                        "league",
                        "patch",
                        "date",
                        "year",
                        "opponent_team_name",
                    )
                )
                or {p["champion"] for p in side}
                != {team[f"pick{i}"] for i in range(1, 6)}
            ):
                raise ValueError(f"Invalid join in {ref}")
            for p in side:
                name = p["playername"]
                if name in archive:
                    starts.append(
                        [
                            p["date"][:10],
                            name,
                            p["champion"],
                            p["league"],
                            p["team_name"],
                            p["opponent_team_name"],
                            int(team["game_number"]),
                            ref,
                        ]
                    )
    if set(r[1] for r in starts) != set(archive):
        raise ValueError("Missing identity in projection.")
    return starts


def projection(directory):
    starts = sorted(r for year in LEAGUES for r in extract(directory, year))
    if len({(r[1], r[-1]) for r in starts}) != len(starts):
        raise ValueError("More than one credited start for the same player on a map")
    return starts


def serialize(rows):
    return (
        "[\n"
        + ",\n".join(
            json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in rows
        )
        + "\n]\n"
    ).encode()


def rebuild(directory):
    if directory.resolve().is_relative_to(DEST.parents[1]):
        raise ValueError("Keep snapshots outside this repository.")
    rows = projection(directory)
    data = serialize(rows)
    digest = sha256(data).hexdigest()
    print(
        digest,
        len(rows),
        len({r[-1] for r in rows}),
        dict(sorted(Counter(r[1] for r in rows).items())),
    )
    if digest != EXPECTED:
        raise ValueError("Older role projection changed, check source matches.")
    TARGET.write_bytes(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    rebuild(parser.parse_args().directory)
