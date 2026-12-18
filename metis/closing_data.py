"""Chronological observations with an explicit turn-17 information boundary.

Build the independent schedule check without inspecting champions. Forecast
functions receive an Opening, never a target map, its player labels or ending.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
import json
from pathlib import Path

from .replication import fixture_for
from .reserve_forecast import TEAM_FIELDS, PLAYER_FIELDS, scoped_rows
from .role_transfer import (
    EMBARGO,
    FILES as FILES_2025,
    file_sha256,
    group_series,
    object_sha256,
    validate_draft,
)

BASE = ("LCK", "LPL", "LEC", "LCS", "PCS", "VCS", "CBLOL", "MSI", "WLDs")
DEVELOPMENT = ("LCK", "LPL", "LEC", "LTA N")
TARGETS = ("LCP", "LTA S")
CALENDAR = "47b6be098fd9194d4fc956c15c7d89e02c246a6583203bf685b189f3d1c7da48"
FILES = {
    2025: FILES_2025,
    2024: {
        "teams": (
            "chaincc-teams-2024.csv.gz",
            "9b348173d426c1dbb88224ea7b8ef6dfefddc4f45be39d1f138cbae990e5a8d6",
        ),
        "players": (
            "chaincc-players-2024.csv.gz",
            "35c92e02c96d69c946d20a106d67fe9506cc76d4a58fec91a66cb6c56e0f0594",
        ),
    },
}
METADATA = tuple(k for k in TEAM_FIELDS if not k.startswith(("pick", "ban"))) + (
    "first_pick",
)


def checked(directory, year, kind):
    name, expected = FILES[year][kind]
    path = Path(directory) / name
    if file_sha256(path) != expected:
        raise ValueError(f"Wrong snapshot for {name}.")
    return path


def table(directory, year, leagues, kind, fields):
    data = defaultdict(list)
    for row in scoped_rows(
        checked(directory, year, kind),
        leagues,
        datetime(year, 1, 1),
        datetime(year + 1, 1, 1),
        fields,
    ):
        data[row["game_id"]].append(row)
    return data


def _fixtures(rows, year):
    groups = []
    for ref, pair in rows.items():
        # Only the validation routine's year literal depends on its source.
        if any(row["year"] != str(year) for row in pair):
            raise ValueError(f"Year does not agree with timestamp in {ref}.")
        groups.append(fixture_for(ref, pair, year=year))
    return group_series(groups)


def _club(name):
    # The schedule uses both old and new handles for the same LCP slot.
    return "PSG Talon" if name == "TALON (Hong Kong Team)" else name


def match_schedule(rows, schedule):
    """Require unique ordered sides, number and a timestamp within ten hours."""
    book = defaultdict(list)
    ids = set()
    for r in schedule:
        if r["flags"] or any(r["series_game_advantage"]) or not r["start_has_time"]:
            raise ValueError(f"Check format exception in {r['game_id']}.")
        if r["game_id"] in ids:
            raise ValueError("Repeated scheduled game.")
        ids.add(r["game_id"])
        league = {"LTA South": "LTA S", "LCP": "LCP"}[r["league"]]
        at = datetime.fromisoformat(r["scheduled_series_start_utc"].removesuffix("Z"))
        key = (
            league,
            _club(r["first_pick_team"]),
            _club(r["second_pick_team"]),
            r["game_number"],
        )
        book[key].append((at, r))
    matches = {}
    used = set()
    for ref, pair in rows.items():
        if sorted((r["side"], r["first_pick"]) for r in pair) != [
            ("Blue", "TRUE"),
            ("Red", "FALSE"),
        ]:
            raise ValueError(f"Disputed seats in {ref}.")
        first, second = sorted(pair, key=lambda r: r["side"])
        key = (
            first["league"],
            first["team_name"],
            second["team_name"],
            int(first["game_number"]),
        )
        stamp = datetime.fromisoformat(first["date"])
        options = [(t, r) for t, r in book[key] if abs(stamp - t) < timedelta(hours=10)]
        if len(options) != 1 or options[0][1]["game_id"] in used:
            raise ValueError(
                f"Cannot match {ref} to exactly one unused schedule position."
            )
        t, r = options[0]
        matches[ref] = (r["series_id"], t, r["best_of"])
        used.add(r["game_id"])
    missing = [r for r in schedule if r["game_id"] not in used]
    return matches, missing


def inventory(directory):
    """Return admitted series and a fixture-only audit, before reading draft labels."""
    calendar = Path(directory) / "fixtures.json"
    if file_sha256(calendar) != CALENDAR:
        raise ValueError(
            "Schedule has changed. Reconcile before reading any target draft."
        )
    schedule = json.loads(calendar.read_text(encoding="utf8"))
    rows = table(directory, 2025, TARGETS, "teams", METADATA)
    matches, missing = match_schedule(rows, schedule)
    complete, partial = _fixtures(rows, 2025)
    reject = {r["series_id"] for r in missing}
    seen = set()
    accepted = {}
    for series in complete + partial:
        keys = {matches[g.game_id] for g in series.games}
        if len(keys) != 1:
            raise ValueError(
                "Reconstructed group combines distinct scheduled fixtures."
            )
        key, start, best_of = keys.pop()
        if key in seen:
            raise ValueError("Fixture was split by the clock.")
        seen.add(key)
        if key in reject:
            continue
        if series in partial or not best_of // 2 + 1 <= len(series.games) <= best_of:
            raise ValueError("Incomplete fixture.")
        accepted[series.first.game_id] = (
            series,
            min(start, series.first.date),
            best_of,
        )

    def sizes(include):
        return {
            league: sum(
                include(s, best_of)
                for s, _, best_of in accepted.values()
                if s.first.league == league
            )
            for league in TARGETS
        }

    report = dict(
        scheduled=len(schedule),
        source=len(rows),
        matched=len(matches),
        missing=[r["game_id"] for r in missing],
        excluded_series=sorted(reject),
        complete=sizes(lambda s, b: 1),
        singles=sizes(lambda s, b: int(b == 1)),
        fearless=sizes(lambda s, b: len(s.games) if b > 1 else 0),
        later=sizes(lambda s, b: len(s.games) - 1),
        index=object_sha256(
            [
                (s.first.league, at.isoformat(), best_of, [v.game_id for v in s.games])
                for s, at, best_of in accepted.values()
            ]
        ),
    )
    return accepted, report


@dataclass(frozen=True)
class Game:
    ref: str
    at: datetime
    league: str
    patch: str
    number: int
    teams: tuple[str, str]
    names: tuple[str, str]
    picks: tuple[tuple[str, ...], tuple[str, ...]]
    bans: tuple[tuple[str, ...], tuple[str, ...]]
    # Each element describes a pick in the same order as "picks".
    roles: tuple[tuple[str, ...], tuple[str, ...]]
    players: tuple[tuple[str, ...], tuple[str, ...]]


@dataclass(frozen=True)
class FixtureSet:
    cutoff: datetime
    maps: tuple[Game, ...]
    best_of: int | None = None

    @property
    def ready(self):
        return self.maps[-1].at + EMBARGO


@dataclass(frozen=True)
class Opening:
    """The only target object passed to a ranking algorithm."""

    ref: str
    cutoff: datetime
    league: str
    patch: str
    number: int
    teams: tuple[str, str]
    names: tuple[str, str]
    first: tuple[str, ...]
    second: tuple[str, ...]
    bans: tuple[tuple[str, ...], tuple[str, ...]]
    locked: frozenset[str]
    previous_bans: tuple[tuple[str, ...], tuple[str, ...]]

    @property
    def taken(self):
        return self.locked.union(self.first, self.second, *self.bans)


def opening(series: FixtureSet, index: int):
    """Parameter index is zero-based. Earlier picks from both sides are public."""
    if index < 0 or index >= len(series.maps):
        raise IndexError("Choose a map in the fixture.")
    current = series.maps[index]
    previous = series.maps[:index]
    locked = (
        frozenset(name for g in previous for seat in g.picks for name in seat)
        if series.cutoff.year >= 2025
        else frozenset()
    )
    earlier = tuple(
        tuple(name for g in previous for name in g.bans[g.teams.index(team)])
        for team in current.teams
    )
    return Opening(
        current.ref,
        series.cutoff,
        current.league,
        current.patch,
        current.number,
        current.teams,
        current.names,
        current.picks[0][:3],
        current.picks[1][:4],
        current.bans,
        locked,
        earlier,
    )


def _game(f, pair, players, locked):
    """Quarantine ambiguous turns or non-reconstructable action sequences."""
    if sorted((r["side"], r["first_pick"]) for r in pair) != [
        ("Blue", "TRUE"),
        ("Red", "FALSE"),
    ]:
        return None, "selection order"
    sides = sorted(pair, key=lambda row: row["side"])

    def slots(field):
        return tuple(
            tuple(row[f"{field}{i}"].strip() for i in range(1, 6)) for row in sides
        )

    picks, bans = slots("pick"), slots("ban")
    names = [name for group in picks + bans for name in group]
    if not all(names):
        return None, "missing action"
    if len(set(names)) != 20:
        return None, "repeat action"
    if locked.intersection(names):
        return None, "previous lock"
    # Current-game roles are never a selection filter on target forecasts. A
    # bad join still counts for scoring. Exclude its role fields from history.
    roles = people = ((), ())
    if validate_draft(f, pair, players):
        by_champ = {r["champion"]: r for r in players}
        if set(names[:10]) == set(by_champ):
            roles = tuple(
                tuple(by_champ[n]["position"] for n in group) for group in picks
            )
            people = tuple(
                tuple(by_champ[n]["playername"].strip().casefold() for n in group)
                for group in picks
            )
    return Game(
        f.game_id,
        f.date,
        f.league,
        f.patch,
        f.number,
        tuple(r["team_id"] for r in sides),
        tuple(r["team_name"] for r in sides),
        picks,
        bans,
        roles,
        people,
    ), ""


def load(directory: Path, year=2025, *, targets=False):
    """Only explicitly requested target evaluation may inspect the two test leagues."""
    if year not in FILES or (targets and year != 2025):
        raise ValueError("Unknown closing-pick cohort.")
    counts = defaultdict(Counter)
    if targets:
        fixtures, audit = inventory(directory)
        if (
            audit["index"]
            != "3f659c2fdb6c56ca600e15383e81a757ca5b6bbd1c1c949cfc2c7a54f1bcfd42"
        ):
            raise ValueError("Changed fixture index.")
    leagues = TARGETS if targets else DEVELOPMENT if year == 2025 else BASE
    records = table(directory, year, leagues, "teams", (*TEAM_FIELDS, "first_pick"))
    players = table(directory, year, leagues, "players", PLAYER_FIELDS)
    if not targets:
        complete, incomplete = _fixtures(records, year)
        for s in incomplete:
            counts[s.first.league]["bad metadata"] += len(s.games)
        fixtures = {s.first.game_id: (s, s.first.date, None) for s in complete}
    groups = []
    for series, cutoff, best_of in fixtures.values():
        stats = counts[series.first.league]
        stats["maps"] += len(series.games)
        games = []
        locked = set()
        for f in series.games:
            g, reason = _game(f, records[f.game_id], players.get(f.game_id, ()), locked)
            if not g:
                stats[reason] += len(series.games)
                break
            games.append(g)
            if year == 2025:
                locked.update(g.picks[0] + g.picks[1])
        else:
            groups.append(FixtureSet(cutoff, tuple(games), best_of))
            stats["admitted"] += len(games)
            stats["no roles"] += sum(not g.roles[0] for g in games)
            stats["series"] += 1
    return sorted(groups, key=lambda s: (s.cutoff, s.maps[0].ref)), dict(counts)
