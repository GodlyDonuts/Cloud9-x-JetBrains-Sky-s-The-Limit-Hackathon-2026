"""Build the compact public draft history used for the LCS replay.

This is the optional offline preparation step. No outcome statistics, private
archives, or current series roster labels are required by the app.
"""

from __future__ import annotations
import argparse
from collections import Counter, defaultdict
from datetime import datetime
import json
from pathlib import Path
from metis.ban_release import DOMESTIC
from metis.closing_data import Game, FixtureSet, load
from metis.draft import ARCHIVE
from metis.players import PLAYERS
from metis.reserve_forecast import (
    FILES,
    TEAM_FIELDS,
    PLAYER_FIELDS,
    fixture_for,
    scoped_rows,
)
from metis.role_transfer import file_sha256, group_series, validate_draft, ROLES

END = datetime(2026, 9, 1)
START = datetime(2026, 1, 1)


def current(directory):
    for filename, digest in FILES.values():
        if file_sha256(directory / filename) != digest:
            raise ValueError("Expected the pinned 2026 public snapshots.")
    teams = defaultdict(list)
    players = defaultdict(list)
    for row in scoped_rows(
        directory / FILES["teams"][0],
        DOMESTIC,
        START,
        datetime(2026, 9, 4),
        (*TEAM_FIELDS, "first_pick"),
    ):
        teams[row["game_id"]].append(row)
    for row in scoped_rows(
        directory / FILES["players"][0],
        DOMESTIC,
        START,
        datetime(2026, 9, 4),
        PLAYER_FIELDS,
    ):
        players[row["game_id"]].append(row)
    combined = []
    stats = Counter()
    table = {PLAYERS[f"{g['series']}/{g['game']}"]["ref"]: g for g in ARCHIVE}
    unique = {}
    groups, bad = group_series([fixture_for(ref, pair) for ref, pair in teams.items()])
    stats["metadata"] = sum(len(s.games) for s in bad if s.first.date < END)
    for series in groups:
        if not series.in_window(START, END):
            continue
        if series.first.league == "LCS" and not all(
            g.game_id in table for g in series.games
        ):
            stats["outside_archive"] += len(series.games)
            continue
        games = []
        locked = set()
        for f in series.games:
            pair = sorted(teams[f.game_id], key=lambda row: row["first_pick"] != "TRUE")
            lines = players[f.game_id]
            if len(pair) != 2 or [r["first_pick"] for r in pair] != ["TRUE", "FALSE"]:
                stats["no_seat"] += len(series.games)
                break
            if not validate_draft(f, pair, lines):
                stats["bad_join"] += len(series.games)
                break
            names = tuple(r["team_name"] for r in pair)
            ids = tuple(r["team_id"] for r in pair)
            if f.league == "LCS":
                archive = table[f.game_id]
                if (
                    archive["first"],
                    archive["second"],
                ) != names or f.number != archive["game"]:
                    raise ValueError("Disputed LCS seats.")
                for key, name in zip(ids, names):
                    if unique.setdefault(name, key) != key:
                        raise ValueError("Ambiguous team id.")

            def extract(key):
                return tuple(
                    tuple(row[f"{key}{n}"] for n in range(1, 6)) for row in pair
                )

            picks, bans = extract("pick"), extract("ban")
            all_names = [n for v in picks + bans for n in v]
            if (
                not all(all_names)
                or len(set(all_names)) != 20
                or locked.intersection(all_names)
            ):
                stats["draft_order"] += len(series.games)
                break
            locked.update(picks[0] + picks[1])
            known = {r["champion"]: r for r in lines}
            roles = tuple(tuple(known[c]["position"] for c in line) for line in picks)
            people = tuple(
                tuple(known[c]["playername"].strip().casefold() for c in line)
                for line in picks
            )
            games.append(
                Game(
                    f.game_id,
                    f.date,
                    f.league,
                    f.patch,
                    f.number,
                    ids,
                    names,
                    picks,
                    bans,
                    roles,
                    people,
                )
            )
        else:
            stats[series.first.league] += len(games)
            combined.append(FixtureSet(series.first.date, tuple(games)))
    return combined, unique, dict(stats)


def project(prior, snapshots):
    dev24, _ = load(prior, 2024)
    dev25, _ = load(prior, 2025)
    current26, clubs, counts = current(snapshots)
    records = dev24 + dev25 + current26
    # Intern labels. Co-start counts only require consistent handles.
    champions = sorted(
        {n for s in records for g in s.maps for p in g.picks + g.bans for n in p}
    )
    lookup = {n: i for i, n in enumerate(champions)}
    handles = {}
    ids = {}
    groups = []
    for s in records:
        rows = []
        for g in s.maps:
            # No need to export player handles. Identity collisions already
            # implicit in the case-folded matching key are documented.
            rows.append(
                [
                    g.at.isoformat(),
                    g.league,
                    g.patch,
                    [ids.setdefault(n, len(ids)) for n in g.teams],
                    [lookup[c] for side in g.picks for c in side],
                    [lookup[c] for side in g.bans for c in side],
                    [ROLES.index(r) for seat in g.roles for r in seat],
                    [
                        handles.setdefault(h, len(handles))
                        for side in g.players
                        for h in side
                    ],
                ]
            )
        groups.append(rows)
    return dict(
        clubs={club: ids[key] for club, key in clubs.items()},
        counts=counts,
        games=sum(len(s.maps) for s in records),
        champions=champions,
        groups=groups,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("prior", "current", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    data = project(args.prior, args.current)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(
            data, stream, separators=(",", ":"), sort_keys=True, ensure_ascii=False
        )
        stream.write("\n")
    print(data["games"], data["counts"], file_sha256(args.output))
