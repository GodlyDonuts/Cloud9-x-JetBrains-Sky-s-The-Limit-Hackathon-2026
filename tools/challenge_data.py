"""Turn the sealed public schedule into two separate historical inputs.

Full action rows live only on the reconstruction and scoring paths. The
pre-series question receives two names of clubs and no target actions.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from metis.closing_data import FixtureSet, Game, load
from metis.reserve_forecast import (
    FILES,
    TEAM_FIELDS,
    PLAYER_FIELDS,
    fixture_for,
    scoped_rows,
)
from metis.role_transfer import file_sha256, validate_draft
from tools.challenge_calendar import inventory
from tools.closing_history import current


@dataclass(frozen=True)
class Series:
    ref: str
    event: str
    board: FixtureSet
    schedule: tuple
    picks_issue: str
    draft_issue: str


def input_files(snapshots):
    for name, expected in FILES.values():
        if file_sha256(snapshots / name) != expected:
            raise ValueError("Expected the pinned 2026 public tables.")


def prior(earlier, snapshots):
    base, _ = load(earlier, 2024)
    dev, _ = load(earlier)
    now, _, _ = current(snapshots)
    history = base + dev + now
    if sum(len(g.maps) for g in history) != 6659:
        raise ValueError("The fixed outside history changed.")
    return history


def _game(slot, teams, players):
    who = (slot["first"], slot["second"])
    ref = slot["ref"]
    rows = sorted(teams, key=lambda x: x["first_pick"] != "TRUE")
    fixture = fixture_for(ref, rows)
    if (
        not fixture.valid
        or tuple(r["team_id"] for r in rows) != who
        or [r["first_pick"] for r in rows] != ["TRUE", "FALSE"]
        or slot["redFirst"] != (rows[0]["side"] == "Red")
        or fixture.date != datetime.fromisoformat(slot["at"])
        or fixture.number != slot["number"]
    ):
        raise ValueError("A verified draft seat or timestamp changed.")

    def read(prefix):
        return tuple(
            tuple(t[f"{prefix}{i}"].strip() for i in range(1, 6)) for t in rows
        )

    picks, bans = read("pick"), read("ban")
    roles = people = ((), ())
    if validate_draft(fixture, teams, players):
        by_name = {r["champion"]: r for r in players}
        if set(by_name) == set(picks[0] + picks[1]):
            roles = tuple(
                tuple(by_name[c]["position"] for c in lineup) for lineup in picks
            )
            people = tuple(
                tuple(by_name[c]["playername"].strip().casefold() for c in lineup)
                for lineup in picks
            )
    return Game(
        ref,
        fixture.date,
        fixture.league,
        fixture.patch,
        fixture.number,
        who,
        tuple(t["team_name"] for t in rows),
        picks,
        bans,
        roles,
        people,
    )


def issues(games):
    locks = set()
    draft = ""
    for game in games:
        picks = game.picks[0] + game.picks[1]
        bans = game.bans[0] + game.bans[1]
        if not all(picks) or len(set(picks)) != 10 or locks.intersection(picks):
            return "incomplete or repeated pick", "incomplete or repeated pick"
        if not draft:
            if not all(bans):
                draft = "missing ban"
            elif len(set(bans + picks)) != 20:
                draft = "repeated action"
            elif locks.intersection(bans):
                draft = "ban of earlier lock"
        locks.update(picks)
    return "", draft


def targets(calendar: Path, snapshots: Path):
    input_files(snapshots)
    fixtures = inventory(calendar, snapshots)
    allowed = {game["ref"] for row in fixtures for game in row["maps"]}

    def projected(kind, fields):
        groups = defaultdict(list)
        for row in scoped_rows(
            snapshots / FILES[kind][0],
            ("LCKC", "NACL"),
            datetime(2026, 1, 1),
            datetime(2027, 1, 1),
            fields,
        ):
            if row["game_id"] in allowed:
                groups[row["game_id"]].append(row)
        return groups

    teams = projected("teams", (*TEAM_FIELDS, "first_pick"))
    players = projected("players", PLAYER_FIELDS)
    results = []
    ready = {}
    for row in fixtures:
        games = tuple(
            _game(slot, teams[slot["ref"]], players.get(slot["ref"], []))
            for slot in row["maps"]
        )
        cutoff = datetime.fromisoformat(row["cutoff"])
        series = FixtureSet(cutoff, games, row["best"])
        if any(g.league != row["league"] for g in games):
            raise ValueError("Target competition mismatch.")
        for team in games[0].teams:
            if (row["league"], team) in ready and ready[row["league"], team] > cutoff:
                raise ValueError("An earlier club fixture is still embargoed.")
            ready[row["league"], team] = series.ready
        results.append(
            Series(row["ref"], row["event"], series, tuple(row["maps"]), *issues(games))
        )
    return results
