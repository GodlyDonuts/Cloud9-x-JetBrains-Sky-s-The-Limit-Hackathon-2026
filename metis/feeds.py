"""Streaming reader for local League of Legends GRID starter event feeds."""

from __future__ import annotations

import csv
from collections import Counter, defaultdict
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from math import isfinite
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
from typing import Any, Iterable, Iterator, TextIO


DRAGON_WINDOW = 300, 900
SETUP_LEADS = 30, 10
POSITION_FRESHNESS = 5
_DRAFT_EVENT_KINDS = {"team-picked-character": "pick", "team-banned-character": "ban"}
_DRAFT_REVERSALS = {"team-!picked-character", "team-!banned-character"}


@dataclass(frozen=True)
class Player:
    id: str
    name: str
    champion_id: str
    champion_name: str
    role: str | None = None


@dataclass(frozen=True)
class Team:
    id: str
    name: str
    side: str
    players: tuple[Player, ...]
    won: bool


@dataclass(frozen=True)
class Position:
    second: int
    x: float
    y: float


@dataclass(frozen=True)
class Objective:
    kind: str
    at: datetime
    second: int | None
    player_id: str | None


@dataclass(frozen=True)
class DraftAction:
    order: int
    kind: str
    team_id: str
    champion_id: str


@dataclass(frozen=True)
class Game:
    id: str
    number: int
    patch: str | None
    started_at: datetime | None
    ended_at: datetime | None
    teams: tuple[Team, ...]
    trajectories: dict[str, tuple[Position, ...]]
    objectives: tuple[Objective, ...]
    draft: tuple[DraftAction, ...] = ()
    objective_coverage: bool = True


@dataclass(frozen=True)
class Series:
    id: str
    started_at: datetime
    ended_at: datetime
    games: tuple[Game, ...]
    event: str
    source: str


@dataclass(frozen=True)
class FeedIssue:
    reason: str
    session: int | None = None


@dataclass(frozen=True)
class FeedResult:
    series: Series | None
    issues: tuple[FeedIssue, ...]


class FeedError(ValueError):
    """An unusable feed or input scope."""


def timestamp(text: Any) -> datetime:
    if not isinstance(text, str):
        raise ValueError("expected a timestamp")
    time = datetime.fromisoformat(text[:-1] + "+00:00" if text.endswith("Z") else text)
    if time.tzinfo is None:
        raise ValueError("expected an explicit timezone")
    return time.astimezone(timezone.utc)


def cutoff_at(text: str) -> datetime:
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        text += "T00:00:00Z"
    return timestamp(text)


def _maybe_time(text: Any) -> datetime | None:
    try:
        return timestamp(text)
    except ValueError:
        return None


def _object(value: Any) -> dict:
    return value if isinstance(value, dict) else {}


def _objects(value: Any) -> Iterable[dict]:
    if isinstance(value, list):
        yield from (item for item in value if isinstance(item, dict))


def _id(obj: dict) -> str | None:
    value = obj.get("id")
    return value if isinstance(value, str) and value else None


def _name(obj: dict, default: str) -> str:
    value = obj.get("name")
    return value if isinstance(value, str) and value else default


def _nonnegative_int(value: Any) -> int | None:
    if type(value) is int and value >= 0:
        return value
    if isinstance(value, str) and value.isascii() and value.isdecimal() and len(value) <= 9:
        return int(value)
    return None


def _positive_int(value: Any) -> int | None:
    return _nonnegative_int(value) or None


def _clock(game: dict) -> int | None:
    clock = _object(game.get("clock"))
    seconds = clock.get("currentSeconds")
    if clock.get("ticksBackwards") is True or game.get("paused") is True:
        return None
    return seconds if type(seconds) is int and 0 <= seconds <= 86_400 else None


def _coordinate(point: dict) -> tuple[float, float] | None:
    x, y = point.get("x"), point.get("y")
    if all(type(value) in (int, float) and abs(value) <= 1e9 and isfinite(value) for value in (x, y)):
        return float(x), float(y)
    return None


def _bounds(game: dict) -> tuple[float, float, float, float] | None:
    bounds = _object(_object(game.get("map")).get("bounds"))
    lower = _coordinate(_object(bounds.get("min")))
    upper = _coordinate(_object(bounds.get("max")))
    if lower is None or upper is None or any(a >= b for a, b in zip(lower, upper)):
        return None
    return (*lower, *upper)


def _patch(game: dict) -> str | None:
    # titleVersion identifies the game title. version can identify the data model.
    for value in (game.get("titleVersion"), game.get("patch"), game.get("gameVersion")):
        if isinstance(value, str) and value.strip():
            return value.strip()
        value = _object(value)
        for key in ("version", "value", "name"):
            if isinstance(value.get(key), str) and value[key].strip():
                return value[key].strip()
    return None


def _event_game(event: dict, games: list[dict]) -> dict:
    target = _object(event.get("target"))
    if target.get("type") == "game" and _id(target):
        game_id = _id(target)
        return next((game for game in games if _id(game) == game_id), {"id": game_id})
    actor = _object(event.get("actor"))
    if actor.get("type") == "game" and _id(actor):
        game_id = _id(actor)
        return next((game for game in games if _id(game) == game_id), {"id": game_id})
    delta = _object(event.get("seriesStateDelta"))
    changed_ids = {_id(game) for game in _objects(delta.get("games"))} - {None}
    if len(changed_ids) == 1:
        game_id = next(iter(changed_ids))
        return next((game for game in games if _id(game) == game_id), {"id": game_id})
    if len(games) == 1:
        return games[0]
    if len(games) > 1:
        active = [game for game in games if game.get("started") is True and game.get("finished") is False]
        if len(active) == 1:
            return active[0]
    return {}


def _objective_kind(event_type: str) -> str | None:
    action = event_type.rsplit("-", 1)[-1].lower()
    if action == "slaydragon" or (action.startswith("slay") and action.endswith(("dragon", "drake"))):
        return "dragon"
    return {"slaybaron": "baron", "slayriftherald": "herald", "slayvoidgrub": "grub"}.get(action)


def _participants(game: dict) -> Iterable[dict]:
    for team in _objects(game.get("teams")):
        yield from _objects(team.get("players"))


def _draft(game: dict, teams: tuple[Team, ...]) -> tuple[DraftAction, ...]:
    actions = []
    owners = {player.id: team.id for team in teams for player in team.players}
    for item in _objects(game.get("draftActions")):
        order = _nonnegative_int(item.get("sequenceNumber"))
        kind = {"pick": "pick", "picked": "pick", "ban": "ban", "banned": "ban"}.get(
            str(item.get("type", "")).lower()
        )
        drafter = _object(item.get("drafter"))
        team_id = _id(drafter)
        if str(drafter.get("type", "")).lower() == "player":
            team_id = owners.get(team_id)
        champion_id = _id(_object(item.get("draftable")))
        if order is None or kind is None or team_id is None or champion_id is None:
            return ()
        actions.append(DraftAction(order, kind, team_id, champion_id))

    return _validated_draft(actions, teams)


def _validated_draft(actions: list[DraftAction], teams: tuple[Team, ...]) -> tuple[DraftAction, ...]:
    actions.sort(key=lambda action: action.order)
    if len(actions) != 20 or len({action.order for action in actions}) != 20:
        return ()
    if len({action.champion_id for action in actions}) != len(actions):
        return ()
    for team in teams:
        champions = {player.champion_id for player in team.players}
        picks = [action.champion_id for action in actions if action.kind == "pick" and action.team_id == team.id]
        bans = sum(action.kind == "ban" and action.team_id == team.id for action in actions)
        if len(picks) != 5 or bans != 5 or set(picks) != champions:
            return ()
    return tuple(actions)


def _role(player: dict) -> str | None:
    roles = {
        "top": "top", "jungle": "jungle", "mid": "mid", "middle": "mid",
        "bot": "bot", "bottom": "bot", "support": "support",
    }
    fields = player.get("roles")
    values = [player.get("role")]
    if isinstance(fields, list):
        values.extend(fields)
    explicit = set()
    for value in values:
        if isinstance(value, dict):
            value = value.get("name") or value.get("type")
        if isinstance(value, str) and value.strip().lower() in roles:
            explicit.add(roles[value.strip().lower()])
    return next(iter(explicit)) if len(explicit) == 1 else None


@dataclass
class _GameStream:
    started_at: datetime | None = None
    ended_at: datetime | None = None
    bounds: tuple[float, float, float, float] | None = None
    inconsistent_bounds: bool = False
    positions: dict[str, dict[int, tuple[float, float]]] = field(default_factory=lambda: defaultdict(dict))
    position_coverage: bool = True
    objectives: list[Objective] = field(default_factory=list)
    objective_coverage: bool = True
    draft_events: list[DraftAction] = field(default_factory=list)
    draft_event_coverage: bool = True

    def record_position(self, player: dict, second: int) -> None:
        player_id = _id(player)
        point = _coordinate(_object(player.get("position")))
        if player_id and point:
            self.positions[player_id][second] = point

    def record_positions(self, event: dict, game: dict, second: int) -> None:
        if game.get("finished") is True:
            return
        kind = event["type"]
        delta = _object(event.get("seriesStateDelta"))
        changed_game = next((item for item in _objects(delta.get("games")) if _id(item) == _id(game)), {})
        moved = {
            _id(player) for player in _participants(changed_game)
            if isinstance(player.get("position"), dict) and player["position"]
        }
        actor = _object(event.get("actor"))
        if kind.startswith("player-moved-") and actor.get("type") == "player" and _id(actor):
            moved.add(_id(actor))
            state = _object(actor.get("state"))
            game_state = _object(state.get("game"))
            point = game_state.get("position") or state.get("position")
            self.record_position({"id": _id(actor), "position": point}, second)
        if not moved:
            return
        for player in _participants(game):
            if _id(player) in moved:
                self.record_position(player, second)

    def record_draft(self, event: dict) -> None:
        kind = event["type"]
        if kind in _DRAFT_REVERSALS:
            self.draft_event_coverage = False
        elif kind in _DRAFT_EVENT_KINDS:
            actor = _object(event.get("actor"))
            target = _object(event.get("target"))
            actor_id = _id(actor) if actor.get("type") == "team" else None
            target_id = _id(target) if target.get("type") == "character" else None
            if actor_id is not None and target_id is not None:
                self.draft_events.append(
                    DraftAction(len(self.draft_events) + 1, _DRAFT_EVENT_KINDS[kind], actor_id, target_id)
                )
            else:
                self.draft_event_coverage = False

    def trajectories(self, players: set[str], anchors: tuple[int, ...]) -> dict[str, tuple[Position, ...]]:
        if self.bounds is None or self.inconsistent_bounds or not anchors or not self.position_coverage:
            return {}
        x_min, y_min, x_max, y_max = self.bounds
        result = {}
        for player_id, positions in self.positions.items():
            if player_id in players:
                result[player_id] = tuple(
                    Position(second, (x - x_min) / (x_max - x_min), (y - y_min) / (y_max - y_min))
                    for second, (x, y) in sorted(positions.items())
                    if x_min <= x <= x_max and y_min <= y <= y_max
                    and any(anchor - POSITION_FRESHNESS <= second <= anchor for anchor in anchors)
                )
        return result


@dataclass
class _Session:
    start: datetime
    last: datetime
    sequence: int = 0
    ended: bool = False
    final: dict = field(default_factory=dict)
    latest_validity: bool | None = None
    stream: dict[str, _GameStream] = field(default_factory=lambda: defaultdict(_GameStream))
    rolled_back: set[str] = field(default_factory=set)
    issues: set[str] = field(default_factory=set)
    unassigned_objective: bool = False
    unassigned_draft_event: bool = False
    unassigned_movement_reversal: bool = False

    def record(self, event: dict, at: datetime) -> None:
        kind = event["type"]
        state = _object(event.get("seriesState"))
        validity = state.get("valid")
        if type(validity) is bool:
            self.latest_validity = validity
        if event.get("includesFullState") is True:
            if not state:
                self.issues.add("missing_full_state")
            else:
                self.final = state
        games = list(_objects(state.get("games")))
        game = _event_game(event, games)
        game_id = _id(game)
        action_kind = _objective_kind(kind)
        if game_id is None:
            if action_kind and ("-completed-" in kind or "-!completed-" in kind):
                self.unassigned_objective = True
            if kind == "series-!started-game":
                self.issues.add("unresolved_game_rollback")
            if kind in _DRAFT_EVENT_KINDS or kind in _DRAFT_REVERSALS:
                self.unassigned_draft_event = True
            if kind.startswith("player-!moved-"):
                self.unassigned_movement_reversal = True
            return
        info = self.stream[game_id]
        bounds = _bounds(game)
        if bounds is not None:
            if info.bounds is not None and info.bounds != bounds:
                info.inconsistent_bounds = True
            info.bounds = bounds
        if kind == "series-!started-game":
            self.rolled_back.add(game_id)
        elif kind == "series-started-game":
            info.started_at = at
        elif kind == "series-ended-game":
            info.ended_at = at
        info.record_draft(event)
        if kind.startswith("player-!moved-"):
            info.position_coverage = False
        second = _clock(game)
        first_sample = DRAGON_WINDOW[0] - SETUP_LEADS[0] - POSITION_FRESHNESS
        last_sample = DRAGON_WINDOW[1] - SETUP_LEADS[1]
        if second is not None and first_sample <= second <= last_sample:
            info.record_positions(event, game, second)
        if action_kind and "-!completed-" in kind:
            info.objective_coverage = False
        elif action_kind and "-completed-" in kind:
            actor = _object(event.get("actor"))
            actor_id = _id(actor) if actor.get("type") == "player" else None
            objective = Objective(action_kind, at, second, actor_id)
            # Generic and specific dragon events can describe the same capture.
            existing = None
            if action_kind == "dragon":
                existing = next((
                    index for index in range(len(info.objectives) - 1, -1, -1)
                    if info.objectives[index].kind == "dragon" and info.objectives[index].at == at
                    and info.objectives[index].player_id == actor_id
                ), None)
            if existing is None:
                info.objectives.append(objective)
            elif info.objectives[existing].second is None:
                info.objectives[existing] = objective
            elif second is not None and info.objectives[existing].second != second:
                info.objective_coverage = False


def _team(raw: dict) -> Team:
    team_id = _id(raw)
    if team_id is None or type(raw.get("won")) is not bool:
        raise FeedError("invalid_game_team")
    side = str(raw.get("side") or "").lower()
    players = []
    for item in _objects(raw.get("players")):
        status = re.sub(r"[^a-z]", "", str(item.get("participationStatus") or "").lower())
        if status in ("inactive", "notparticipating", "didnotparticipate"):
            continue
        player_id = _id(item)
        character = _object(item.get("character"))
        champion_id = _id(character)
        if player_id is None or champion_id is None:
            continue
        players.append(Player(player_id, _name(item, player_id), champion_id, _name(character, champion_id), _role(item)))
    if len(players) != 5:
        raise FeedError("incomplete_game_roster")
    return Team(team_id, _name(raw, team_id), side, tuple(sorted(players, key=lambda player: player.id)), raw["won"])


def _game(raw: dict, session: _Session, patch: str | None, indexed_number: int | None) -> Game:
    game_id = _id(raw)
    number = indexed_number or _positive_int(raw.get("sequenceNumber")) or _positive_int(raw.get("number"))
    if game_id is None or number is None or raw.get("finished") is not True:
        raise FeedError("unfinished_or_unnumbered_game")
    if raw.get("valid") is False or raw.get("forfeited") is True:
        raise FeedError("invalid_or_forfeited_game")
    teams = tuple(_team(team) for team in _objects(raw.get("teams")))
    if len(teams) != 2 or sum(team.won for team in teams) != 1:
        raise FeedError("missing_game_winner")
    player_ids = {player.id for team in teams for player in team.players}
    if len(player_ids) != 10 or len({p.champion_id for team in teams for p in team.players}) != 10:
        raise FeedError("duplicate_game_player_or_champion")
    info = session.stream[game_id]
    final_bounds = _bounds(raw)
    if info.bounds is None:
        info.bounds = final_bounds
    elif final_bounds is not None and info.bounds != final_bounds:
        info.inconsistent_bounds = True
    first_dragon = next((item for item in info.objectives if item.kind == "dragon"), None)
    anchors = ()
    if first_dragon is not None and first_dragon.second is not None:
        anchors = tuple(first_dragon.second - lead for lead in SETUP_LEADS)
    draft = _draft(raw, teams)
    if not draft and info.draft_event_coverage and not session.unassigned_draft_event:
        draft = _validated_draft(info.draft_events, teams)
    return Game(
        game_id, number, patch or _patch(raw), _maybe_time(raw.get("startedAt")) or info.started_at,
        info.ended_at, tuple(sorted(teams, key=lambda team: team.id)),
        info.trajectories(player_ids, anchors) if not session.unassigned_movement_reversal else {},
        tuple(info.objectives), draft, info.objective_coverage and not session.unassigned_objective,
    )


def _best_of(value: Any) -> int | None:
    if type(value) is int:
        return value if value in (1, 3, 5, 7, 9) else None
    normalized = re.sub(r"[^a-z0-9]", "", str(value).lower())
    match = re.fullmatch(r"(?:bo|bestof)([13579])(?:bo\1)?", normalized)
    return int(match[1]) if match else None


def _finalize(
    session: _Session, series_id: str, event: str, source: str, patches: dict[str, str | None] | None,
    game_numbers: dict[str, int],
) -> Series:
    if session.issues:
        raise FeedError(sorted(session.issues)[0])
    if not session.ended:
        raise FeedError("missing_feed_end")
    final = session.final
    if final.get("valid") is not True or session.latest_validity is False:
        raise FeedError("invalid_session")
    if final.get("finished") is not True or final.get("forfeited") is True:
        raise FeedError("unfinished_or_forfeited_series")
    if _id(final) != series_id:
        raise FeedError("mismatched_series_id")
    best_of = _best_of(final.get("format"))
    if best_of is None:
        raise FeedError("unknown_series_format")
    raw_games = list(_objects(final.get("games")))
    if not raw_games:
        raise FeedError("missing_games")
    game_ids = {_id(raw) for raw in raw_games}
    if None in game_ids or len(game_ids) != len(raw_games) or game_ids & session.rolled_back:
        raise FeedError("duplicate_or_rolled_back_final_game")
    if patches is not None and game_ids != set(patches):
        raise FeedError("game_index_mismatch")
    games = tuple(sorted(
        (_game(game, session, (patches or {}).get(_id(game)), game_numbers.get(_id(game))) for game in raw_games),
        key=lambda game: game.number,
    ))
    if len(games) > best_of or [game.number for game in games] != list(range(1, len(games) + 1)):
        raise FeedError("missing_or_out_of_order_game_number")
    start = _maybe_time(final.get("startedAt")) or session.start
    if start > session.last:
        raise FeedError("impossible_series_timing")
    last_game_end = start
    for game in games:
        if game.started_at is not None and not last_game_end <= game.started_at <= session.last:
            raise FeedError("impossible_game_timing")
        if game.ended_at is not None and not (game.started_at or last_game_end) <= game.ended_at <= session.last:
            raise FeedError("impossible_game_timing")
        last_game_end = game.ended_at or game.started_at or last_game_end
    score = Counter()
    final_teams = list(_objects(final.get("teams")))
    expected_teams = {_id(team) for team in final_teams}
    if len(final_teams) != 2 or len(expected_teams) != 2 or None in expected_teams:
        raise FeedError("invalid_series_teams")
    wins_needed = best_of // 2 + 1
    for game in games:
        if {team.id for team in game.teams} != expected_teams:
            raise FeedError("changed_series_teams")
        if max(score.values(), default=0) >= wins_needed:
            raise FeedError("game_after_series_clinched")
        score.update(team.id for team in game.teams if team.won)
    if max(score.values()) != wins_needed:
        raise FeedError("series_score_incomplete")
    for team in final_teams:
        if type(team.get("score")) is not int or score[_id(team)] != team["score"]:
            raise FeedError("series_score_mismatch")
        if type(team.get("won")) is not bool or (team["score"] == wins_needed) != team["won"]:
            raise FeedError("series_winner_mismatch")
    return Series(series_id, start, session.last, games, event, source)


def parse_feed(
    lines: Iterable[str], *, series_id: str, event: str = "", source: str = "observed",
    indexed_sessions: dict[int, dict[str, str | None]] | None = None,
    indexed_game_numbers: dict[int, dict[str, int]] | None = None,
) -> FeedResult:
    """Admit one unambiguous complete session and audit excluded sessions."""
    accepted: list[Series] = []
    issues: list[FeedIssue] = []
    session: _Session | None = None
    session_number = 0

    def close() -> None:
        if session is None:
            return
        try:
            patches = None if indexed_sessions is None else indexed_sessions.get(session_number, {})
            game_numbers = (indexed_game_numbers or {}).get(session_number, {})
            accepted.append(_finalize(session, series_id, event, source, patches, game_numbers))
        except FeedError as error:
            issues.append(FeedIssue(str(error), session_number))

    for line in lines:
        try:
            envelope = _object(json.loads(line))
            at = timestamp(envelope.get("occurredAt"))
            sequence = _positive_int(envelope.get("sequenceNumber"))
            events_value = envelope.get("events")
            if not isinstance(events_value, list) or not events_value:
                raise ValueError("missing events")
            events = list(_objects(events_value))
            if len(events) != len(events_value) or any(not isinstance(e.get("type"), str) for e in events):
                raise ValueError("invalid events")
        except (ValueError, RecursionError):
            return FeedResult(None, (*issues, FeedIssue("malformed_envelope", session_number or None)))
        if envelope.get("seriesId") != series_id:
            return FeedResult(None, (*issues, FeedIssue("mismatched_series_id", session_number or None)))
        starts = [i for i, event_value in enumerate(events) if event_value["type"] == "grid-started-feed"]
        ends = [i for i, event_value in enumerate(events) if event_value["type"] == "grid-ended-feed"]
        if (starts and starts != [0]) or (ends and ends != [len(events) - 1]):
            return FeedResult(None, (*issues, FeedIssue("misplaced_feed_marker", session_number or None)))
        if starts:
            close()
            session_number += 1
            session = _Session(at, at)
        if session is None or session.ended:
            return FeedResult(None, (*issues, FeedIssue("envelope_outside_session", session_number or None)))
        if sequence != session.sequence + 1:
            session.issues.add("sequence_gap_or_duplicate")
        if sequence is not None:
            session.sequence = sequence
        if at < session.last:
            session.issues.add("nonmonotonic_feed_time")
        session.last = at
        for event_value in events:
            session.record(event_value, at)
        session.ended = bool(ends)
    if session is None:
        return FeedResult(None, (FeedIssue("empty_feed"),))
    close()
    if len(accepted) > 1:
        return FeedResult(None, (*issues, FeedIssue("ambiguous_valid_sessions")))
    return FeedResult(accepted[0] if accepted else None, tuple(issues))


@dataclass(frozen=True)
class IndexedFeed:
    id: str
    event: str
    file: Path
    sessions: dict[int, dict[str, str | None]]
    game_numbers: dict[int, dict[str, int]] = field(default_factory=dict)


def _csv_rows(path: Path, required: set[str]) -> Iterable[dict]:
    with path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream, strict=True)
        if not required <= set(reader.fieldnames or ()):
            raise FeedError(f"missing required columns in {path.name}")
        for row in reader:
            if None in row or any(row[key] is None for key in required):
                raise FeedError(f"malformed row in {path.name}")
            yield row


def select_feeds(root: Path, team_id: str, series_ids: set[str] | None = None) -> tuple[IndexedFeed, ...]:
    """Scope from the local LoL indexes by stable ID, then resolve feed paths."""
    root = root.resolve()
    # Index entries for both sides of a game are kept together. A changed team at
    # mid-series will be caught by the validator rather than silently spliced.
    ids = set(series_ids or ())
    sessions: dict[str, dict[int, dict[str, str | None]]] = defaultdict(lambda: defaultdict(dict))
    game_numbers: dict[str, dict[int, dict[str, int]]] = defaultdict(lambda: defaultdict(dict))
    duplicate_series = set()
    games_index = (root / "meta" / "games.csv").resolve()
    series_index = (root / "lol" / "series.csv").resolve()
    if not all(path.is_relative_to(root) for path in (games_index, series_index)):
        raise FeedError("LoL index path escapes GRID_ROOT")
    for row in _csv_rows(
        games_index,
        {"title", "series_id", "game_id", "team1_id", "team2_id", "session", "session_valid", "patch"},
    ):
        if row["title"].strip().lower() != "lol":
            continue
        candidate = row["series_id"]
        if series_ids is not None and candidate not in series_ids:
            continue
        if series_ids is None and team_id in (row["team1_id"], row["team2_id"]):
            ids.add(candidate)
        if row["session_valid"].strip().lower() not in ("true", "1"):
            continue
        number = _positive_int(row["session"])
        if number is None or not row["game_id"]:
            continue
        patches = sessions[candidate][number]
        if row["game_id"] in patches:
            duplicate_series.add(candidate)
        patches[row["game_id"]] = row["patch"].strip() or None
        game_number = _positive_int(row.get("game_number"))
        if game_number is not None:
            game_numbers[candidate][number][row["game_id"]] = game_number
    if ids & duplicate_series:
        raise FeedError("duplicate LoL game index entry in selected series")
    selected = {}
    for row in _csv_rows(series_index, {"series_id", "event", "file"}):
        candidate = row["series_id"]
        if candidate not in ids:
            continue
        expected = f"lol/events_{candidate}_grid.jsonl.zst"
        if not re.fullmatch(r"[0-9]+", candidate) or Path(row["file"]) != Path(expected) or candidate in selected:
            raise FeedError("invalid or duplicate LoL series index entry")
        feed = (root / expected).resolve()
        if not feed.is_relative_to(root):
            raise FeedError("LoL feed path escapes GRID_ROOT")
        selected[candidate] = IndexedFeed(
            candidate, row["event"], feed, dict(sessions[candidate]), dict(game_numbers[candidate]),
        )
    if ids != set(selected):
        raise FeedError(f"{len(ids - set(selected))} requested series absent from the LoL index")
    return tuple(selected[key] for key in sorted(selected))


def read_feed(spec: IndexedFeed) -> FeedResult:
    """Read a compressed feed without materializing an extract on disk."""
    try:
        if not spec.file.is_file():
            return FeedResult(None, (FeedIssue("missing_feed_file"),))
        with _open_zstd(spec.file) as stream:
            return parse_feed(
                stream, series_id=spec.id, event=spec.event, indexed_sessions=spec.sessions,
                indexed_game_numbers=spec.game_numbers,
            )
    except (OSError, UnicodeError, EOFError):
        return FeedResult(None, (FeedIssue("unreadable_compressed_feed"),))


class _FrameReader(io.RawIOBase):
    """Stream decoded bytes and verify completion even after valid JSON lines."""

    def __init__(self, source, decoder_factory):
        super().__init__()
        self._source = source
        self._decoder_factory = decoder_factory
        self._decoder = decoder_factory()
        self._compressed_tail = b""
        self._decoded = memoryview(b"")

    def readable(self) -> bool:
        return True

    def readinto(self, buffer) -> int:
        while not self._decoded:
            # A highly compressible input block can expand substantially.
            chunk = self._compressed_tail or self._source.read(1_024)
            if not chunk:
                if not self._decoder.eof:
                    raise EOFError("truncated zstd frame")
                return 0
            if self._decoder.eof:
                self._decoder = self._decoder_factory()
            self._decoded = memoryview(self._decoder.decompress(chunk))
            self._compressed_tail = self._decoder.unused_data
        count = min(len(buffer), len(self._decoded))
        buffer[:count] = self._decoded[:count]
        self._decoded = self._decoded[count:]
        return count


@contextmanager
def _open_zstd(file: Path) -> Iterator[TextIO]:
    try:
        from compression import zstd
    except ImportError:
        try:
            import zstandard as zstd
        except ImportError:
            zstd = None
        decoder_factory = zstd.ZstdDecompressor().decompressobj if zstd is not None else None
    else:
        decoder_factory = zstd.ZstdDecompressor
    if decoder_factory is not None:
        try:
            with file.open("rb") as source, io.TextIOWrapper(
                io.BufferedReader(_FrameReader(source, decoder_factory)), encoding="utf-8",
            ) as stream:
                yield stream
        except zstd.ZstdError as error:
            raise OSError("invalid zstd frame") from error
        return
    executable = shutil.which("zstd")
    if executable is None:
        raise FeedError("compressed feeds require Python 3.14+, the zstandard package, or zstd on PATH")
    with file.open("rb") as source, subprocess.Popen(
        [executable, "-d", "-c", "-q"], stdin=source, stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL, text=True, encoding="utf-8",
    ) as process:
        assert process.stdout is not None
        with process.stdout as stream:
            yield stream
        status = process.wait()
        if status not in (0, -13):
            raise OSError("invalid zstd frame")
