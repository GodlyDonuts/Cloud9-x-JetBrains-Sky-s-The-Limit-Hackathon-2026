"""Project Morgan's 2025 LCK top-lane starts from pinned ChainCC snapshots."""

from __future__ import annotations

import argparse
from datetime import datetime
import json
from pathlib import Path

from metis.catalog import CHAMPIONS
from metis.replication import read_window
from metis.reserve_forecast import scoped_rows
from metis.role_transfer import FILES, ROLES, source_manifest

START = datetime(2025, 1, 1)
END = datetime(2026, 1, 1)
LEAGUE = "LCK"
NAME = "Morgan"
TEAM = "HANJIN BRION"
TEAM_ID = "oe:team:b77b3f6068e20a2b3edc0ecd3dc70d4"
ROLE = "top"
TOP = ROLES.index(ROLE)
MATCH_LIST = "https://gol.gg/players/player-matchlist/2545/"


def exact_starts(directory):
    """Index the exact source handle without relying on casefolded lineups."""
    fields = ("game_id", "year", "playername", "position", "team_name", "champion")
    starts = {}
    for row in scoped_rows(
        directory / FILES["players"][0], {LEAGUE}, START, END, fields
    ):
        if row["playername"].strip().casefold() != NAME.casefold():
            continue
        if (row["playername"], row["position"], row["team_name"], row["year"]) != (
            NAME,
            ROLE,
            TEAM,
            "2025",
        ):
            raise ValueError("Unexpected identity for Morgan in the LCK window.")
        if row["game_id"] in starts or not row["game_id"]:
            raise ValueError("Morgan has duplicate or missing game references.")
        starts[row["game_id"]] = row["champion"]
    return starts


def build(directory):
    source = source_manifest(directory)
    source.pop("protocol_sha256")
    source["adaptation"] = (
        "MĒTIS validates and reconstructs complete series, selects one reported player and role, "
        "and publishes timestamps, opponents and selected champions."
    )
    history, totals = read_window(directory, {LEAGUE}, START, END)
    starts = exact_starts(directory)
    games = []
    series_count = team_games = team_series = 0
    covered_references = set()
    for series in history:
        first = series.first.fixture
        first_names = dict(first.teams)
        if TEAM not in first_names:
            continue
        if first_names[TEAM] != TEAM_ID:
            raise ValueError("Unexpected ChainCC team ID for HANJIN BRION.")
        team_games += len(series.games)
        team_series += 1
        started_series = False
        for draft in series.games:
            fixture = draft.fixture
            reference = fixture.game_id
            exact = reference in starts
            if exact != (draft.lineups[TEAM_ID][TOP] == NAME.casefold()):
                raise ValueError(f"Morgan identity disagreement for {reference}.")
            if not exact:
                continue
            (champion,) = (
                pick.champion
                for pick in draft.picks
                if pick.team == TEAM_ID and pick.role == ROLE
            )
            if champion != starts[reference] or champion not in CHAMPIONS:
                raise ValueError(f"Invalid or unrecognized champion for {reference}.")
            (opponent,) = (team for team in fixture.pair if team != TEAM)
            if reference in covered_references:
                raise ValueError(f"Duplicate start in admitted series for {reference}.")
            covered_references.add(reference)
            started_series = True
            games.append(
                {
                    "at": fixture.date.isoformat(sep=" ", timespec="minutes"),
                    "patch": fixture.patch,
                    "game": fixture.number,
                    "vs": opponent,
                    "series": first.game_id,
                    "reference": reference,
                    "champion": champion,
                }
            )
        series_count += started_series
    if not games:
        raise ValueError("No Morgan starts in admitted series.")
    games.sort(
        key=lambda row: (row["at"], row["series"], row["game"], row["reference"])
    )
    return {
        "team": TEAM,
        "name": NAME,
        "role": "Top",
        "league": LEAGUE,
        "year": START.year,
        "scope": {"start_utc": START.isoformat(), "end_utc_exclusive": END.isoformat()},
        "source": source,
        "identity": {
            "chaincc_team_id": TEAM_ID,
            "method": "Exact ChainCC player handle, listed role and team, with independent roster corroboration.",
            "games_of_legends_player_id": 2545,
            "games_of_legends_2025": MATCH_LIST
            + "season-S15/split-Summer/tournament-ALL/",
            "games_of_legends_2026": MATCH_LIST
            + "season-S16/split-ALL/tournament-ALL/",
        },
        "coverage": {
            **totals[LEAGUE],
            "brion_valid_series": team_series,
            "brion_valid_games": team_games,
            "morgan_source_starts": len(starts),
            "morgan_excluded_starts": len(starts) - len(games),
            "morgan_series": series_count,
            "morgan_games": len(games),
        },
        "games": games,
    }


def encode(report):
    return (
        json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        + "\n"
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "directory", type=Path, help="Directory with the pinned public snapshots"
    )
    args = parser.parse_args(argv)
    try:
        print(encode(build(args.directory)), end="")
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
