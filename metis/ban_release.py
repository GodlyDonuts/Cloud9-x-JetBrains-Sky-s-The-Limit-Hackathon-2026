"""Early draft warnings after a ban expires. No results or roles enter the ranker.

This module uses the standard library. The separate fitting tool can learn
weights from past series. A ranking takes only previously published history,
the preceding games and the current six bans.
"""

from __future__ import annotations

from collections import Counter, defaultdict, deque
from dataclasses import dataclass
from datetime import datetime, timedelta
from heapq import heappop, heappush
from math import log1p
from pathlib import Path
from typing import Iterable

from .reserve_forecast import (
    FILES,
    HISTORY_START,
    TEAM_FIELDS,
    PLAYER_FIELDS,
    fixture_for,
    scoped_rows,
)
from .review_budget import crosscheck
from .role_transfer import EMBARGO, file_sha256, group_series, validate_draft

DOMESTIC = ("LCS", "LCK", "LPL", "LEC", "LCP", "CBLOL")
PILOT_SPLIT = datetime(2026, 7, 1)
PILOT_END = datetime(2026, 10, 1)
FIRST, SECOND = 0, 1


@dataclass(frozen=True)
class Opening:
    """Public at turn six. Teams, names, sides and bans are in selection order."""

    ref: str
    at: datetime
    league: str
    patch: str
    number: int
    teams: tuple[str, str]
    names: tuple[str, str]
    sides: tuple[str, str]
    bans: tuple[tuple[str, ...], tuple[str, ...]]


@dataclass(frozen=True)
class Game:
    opening: Opening
    picks: tuple[tuple[str, ...], tuple[str, ...]]
    late_bans: tuple[tuple[str, ...], tuple[str, ...]]


Series = tuple[Game, ...]


def checked_game(fixture, rows, players, locked: set[str]) -> tuple[Game | None, str]:
    draft = validate_draft(fixture, rows, players)
    if not draft or sorted(r["first_pick"] for r in rows) != ["FALSE", "TRUE"]:
        return None, "draft"
    if len(draft.bans) < 10:
        return None, "missing_ban"
    if locked.intersection(draft.bans) or any(p.champion in locked for p in draft.picks):
        return None, "lock"
    f, s = sorted(rows, key=lambda r: r["first_pick"] != "TRUE")

    def field(key):
        return f[key], s[key]

    def slots(key, lo, hi):
        return tuple(tuple(r[f"{key}{i}"] for i in range(lo, hi)) for r in (f, s))

    opening = Opening(
        fixture.game_id,
        fixture.date,
        fixture.league,
        fixture.patch,
        fixture.number,
        field("team_id"),
        field("team_name"),
        field("side"),
        slots("ban", 1, 4),
    )
    return Game(opening, slots("pick", 1, 6), slots("ban", 4, 6)), ""


def load(directory: Path, leagues=DOMESTIC, start=HISTORY_START, end=PILOT_END):
    """Filter by source scope before inspecting picks or bans."""
    for name, digest in FILES.values():
        if file_sha256(directory / name) != digest:
            raise ValueError(f"Wrong snapshot for {name}. See the pinned ChainCC inputs.")
    team_rows = defaultdict(list)
    player_rows = defaultdict(list)
    audit = {league: Counter() for league in sorted(leagues)}
    for r in scoped_rows(
        directory / FILES["teams"][0], leagues, start, end, (*TEAM_FIELDS, "first_pick")
    ):
        team_rows[r["game_id"]].append(r)
    check = crosscheck(team_rows) if "LCS" in leagues and start == HISTORY_START else None
    for r in scoped_rows(directory / FILES["players"][0], leagues, start, end, PLAYER_FIELDS):
        player_rows[r["game_id"]].append(r)
    # Check a metadata-only band on either side. Otherwise a final map on
    # the far side of midnight could silently shorten an admitted series.
    boundaries = defaultdict(set)
    for a, b in ((start - timedelta(hours=8), start), (end, end + timedelta(hours=8))):
        for r in scoped_rows(
            directory / FILES["teams"][0],
            leagues,
            a,
            b,
            ("date", "league", "team_name", "opponent_team_name"),
        ):
            pair = tuple(sorted((r["team_name"], r["opponent_team_name"])))
            boundaries[r["league"], pair].add(datetime.fromisoformat(r["date"]))
    fixtures = [fixture_for(ref, rows) for ref, rows in team_rows.items()]
    valid, invalid = group_series(fixtures)
    archive = []
    for groups in (valid, invalid):
        for s in groups:
            coverage = audit[s.first.league]
            coverage["indexed"] += len(s.games)
            coverage["indexed_later"] += sum(f.number > 1 for f in s.games)
            if groups is invalid or len(s.games) > 5:
                coverage["bad_structure"] += len(s.games)
                continue
            cutoff = boundaries[s.first.league, s.first.pair]
            if not s.in_window(start, end) or any(
                min(abs(g.date - clock) for g in s.games) <= EMBARGO for clock in cutoff
            ):
                coverage["boundary"] += len(s.games)
                continue
            accepted = []
            locked = set()
            for fixture in s.games:
                ref = fixture.game_id
                game, reason = checked_game(fixture, team_rows[ref], player_rows[ref], locked)
                if game is None:
                    coverage["bad_" + reason] += len(s.games)
                    break
                accepted.append(game)
                for team in game.picks:
                    locked.update(team)
            else:
                archive.append(tuple(accepted))
                coverage["games"] += len(s.games)
                coverage["later"] += len(s.games) - 1
                coverage["series"] += 1
    return archive, audit, check


def known_locks(past: Series) -> set[str]:
    return {c for g in past for lineup in g.picks for c in lineup}


def public_state(opening: Opening, past: Series):
    if len(past) + 1 != opening.number:
        raise ValueError("A series needs all preceding games in order.")
    locks, releases = set(), []
    for i, g in enumerate(past):
        if (
            g.opening.number != i + 1
            or set(g.opening.teams) != set(opening.teams)
            or g.opening.league != opening.league
            or g.opening.patch != opening.patch
            or g.opening.at >= opening.at
            or (i and g.opening.at <= past[i - 1].opening.at)
        ):
            raise ValueError("History does not belong to this series.")
        selected = [c for lineup in g.picks for c in lineup]
        vetoed = [c for group in (*g.opening.bans, *g.late_bans) for c in group]
        if (
            len(selected) != 10
            or len(set(selected + vetoed)) != 20
            or len(vetoed) != 10
            or locks.intersection(selected + vetoed)
        ):
            raise ValueError("Invalid prior draft or shared lock.")
        locks.update(selected)
        releases.extend(vetoed)
    banned = set(opening.bans[0] + opening.bans[1])
    if len(banned) != 6 or locks & banned or not all(banned):
        raise ValueError("Six distinct legal opening bans are required.")
    return frozenset(locks), frozenset(banned), frozenset(set(releases) - locks - banned)


class Counts:
    """Rolling counts indexed by event, team and selection seat."""

    def __init__(self, days):
        self.window = timedelta(days=days)
        self.rows = []
        self.data = defaultdict(Counter)

    def add(self, series: Series):
        change = defaultdict(Counter)
        locks = set()
        for g in series:
            o = g.opening
            change["locked"].update(locks)
            for seat, team in enumerate(o.teams):
                early, picks, late = o.bans[seat], g.picks[seat], g.late_bans[seat]
                for scope in (
                    "all",
                    o.league,
                    ("seat", seat),
                    ("team", team),
                    ("seat", team, seat),
                    ("patch", o.patch),
                ):
                    change[scope, "picks"].update(picks)
                    change[scope, "open"].update(picks[:3])
                    change[scope, "veto"].update(early)
                    change[scope, "late"].update(late)
                change[team, "denied"].update(o.bans[1 - seat])
                locks.update(picks)
        for name, counts in change.items():
            self.data[name].update(counts)
        first = series[0].opening
        heappush(self.rows, (first.at, first.ref, change))

    def expire(self, now):
        while self.rows and self.rows[0][0] < now - self.window:
            _, _, change = heappop(self.rows)
            for name, counts in change.items():
                self.data[name].subtract(counts)

    def columns(self, opening, seat):
        club = opening.teams[seat]
        for scope in (
            "all",
            ("seat", seat),
            opening.league,
            ("patch", opening.patch),
            ("team", club),
            ("seat", club, seat),
        ):
            for kind in ("picks", "open", "veto", "late"):
                yield self.data[scope, kind]
        yield self.data[club, "denied"]
        yield self.data["locked"]


def column_names():
    for days in (56, 14):
        for scope in ("all", "selection", "league", "patch", "club", "club_selection"):
            for kind in ("picks", "open", "veto", "late"):
                yield f"{days}.{scope}.{kind}"
        yield f"{days}.denied"
        yield f"{days}.locked"


HISTORY = tuple(column_names())
SERIES = (
    "own",
    "opposing",
    "own_late",
    "opposing_late",
    "earlier_count",
    "own_switch",
    "opposing_switch",
    "own_first",
    "opposing_first",
    "own_first_switch",
    "opposing_first_switch",
)
FEATURES = HISTORY + SERIES


def series_columns(opening: Opening, past: Series, seat: int):
    """Earlier bans keyed to the organization that spent them, even on a swap."""
    previous = past[-1]
    prior = previous.opening.teams.index(opening.teams[seat])
    own, other = previous.opening.bans[prior], previous.opening.bans[1 - prior]
    early_count = Counter(c for g in past[:-1] for team in g.opening.bans for c in team)
    flip, first = prior != seat, seat == FIRST
    result = {}
    for c in set(own + other + previous.late_bans[0] + previous.late_bans[1]) | set(early_count):
        ours, theirs = c in own, c in other
        result[c] = (
            int(ours),
            int(theirs),
            int(c in previous.late_bans[prior]),
            int(c in previous.late_bans[1 - prior]),
            early_count[c],
            int(ours and flip),
            int(theirs and flip),
            int(ours and first),
            int(theirs and first),
            int(ours and first and flip),
            int(theirs and first and flip),
        )
    return result


EMPTY = (0,) * len(SERIES)


class History:
    """A monotone time cursor. Never train inside the series under review."""

    def __init__(self, series: Iterable[Series]):
        self.waiting = deque(sorted(series, key=lambda s: (s[-1].opening.at, s[0].opening.ref)))
        self.universe = set()
        self.windows = Counts(56), Counts(14)
        self.as_of = datetime.min
        self.latest = datetime.min

    def advance(self, freeze):
        if freeze < self.as_of:
            raise ValueError("Cannot rewind a history cursor.")
        self.as_of = freeze
        while self.waiting:
            s = self.waiting[0]
            last = s[-1].opening.at
            if last.date() >= freeze.date() or last + EMBARGO >= freeze:
                break
            self.waiting.popleft()
            self.latest = last
            for g in s:
                for side in (*g.picks, *g.opening.bans, *g.late_bans):
                    self.universe.update(side)
            for w in self.windows:
                w.add(s)
        for w in self.windows:
            w.expire(freeze)

    def view(self, opening):
        # Export only counters for these seats. The receiving process can
        # neither traverse to future labels nor watch the cursor advance.
        return Snapshot(
            self.as_of,
            self.latest,
            opening.ref,
            frozenset(self.universe),
            tuple(
                tuple(col.copy() for w in self.windows for col in w.columns(opening, seat))
                for seat in (FIRST, SECOND)
            ),
        )


@dataclass(frozen=True, slots=True)
class Snapshot:
    as_of: datetime
    latest: datetime
    reference: str
    universe: frozenset[str]
    columns: tuple

    def candidates(self, opening, past):
        if opening.ref != self.reference:
            raise ValueError("Wrong opening for this snapshot.")
        if not past or self.as_of != past[0].opening.at:
            raise ValueError("Freeze the history at the first game of a later-game test.")
        locks, bans, released = public_state(opening, past)
        return tuple(sorted((self.universe | released) - locks - bans))

    def table(self, opening, past, seat, names):
        columns = self.columns[seat]
        prior = series_columns(opening, past, seat)
        for c in names:
            yield tuple(log1p(col[c]) for col in columns) + prior.get(c, EMPTY)
