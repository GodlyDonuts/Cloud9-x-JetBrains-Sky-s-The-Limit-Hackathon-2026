"""Build a cutoff-safe local scouting report from admitted GRID series."""

from __future__ import annotations

import argparse
from bisect import bisect
from collections import Counter, defaultdict
import csv
from dataclasses import dataclass
from datetime import datetime, timedelta
import json
from math import sqrt
import os
from pathlib import Path
import sys
import tempfile
from typing import Iterable

from .feeds import (
    DRAGON_WINDOW,
    POSITION_FRESHNESS,
    SETUP_LEADS,
    FeedError,
    Game,
    Objective,
    Position,
    Series,
    Team,
    cutoff_at,
    parse_feed,
    read_feed,
    select_feeds,
)


ROOT = Path(__file__).resolve().parents[1]
SCHEMA_VERSION = 1
DEFAULT_SYNTHETIC_CUTOFF = "2026-11-01"
EXAMPLES = 5


def _utc(time: datetime) -> str:
    return time.isoformat().replace("+00:00", "Z")


def _interval(successes: int, opportunities: int) -> list[float] | None:
    if not opportunities:
        return None
    z = 1.959963984540054
    p = successes / opportunities
    multiplier = 1 + z * z / opportunities
    center = (p + z * z / (2 * opportunities)) / multiplier
    error = z * sqrt((p * (1 - p) + z * z / (4 * opportunities)) / opportunities) / multiplier
    return [round(max(0, center - error), 4), round(min(1, center + error), 4)]


@dataclass(frozen=True)
class _GameView:
    series: Series
    game: Game
    team: Team
    rival: Team

    def reference(self) -> dict:
        return {
            "series_id": self.series.id, "game_id": self.game.id, "game_number": self.game.number,
            "series_available_at": _utc(self.series.ended_at), "patch": self.game.patch,
            "side": self.team.side, "event": self.series.event, "rival_id": self.rival.id,
        }


def _cohort(series: Iterable[Series], team_id: str, patch: str | None, roster: set[str] | None) -> list[_GameView]:
    games = []
    for match in series:
        for game in match.games:
            selected = [team for team in game.teams if team.id == team_id]
            if not selected or (patch is not None and game.patch != patch):
                continue
            team = selected[0]
            if roster is not None and {player.id for player in team.players} != roster:
                continue
            rival = next(item for item in game.teams if item.id != team.id)
            games.append(_GameView(match, game, team, rival))
    return games


def _pools(games: list[_GameView]) -> list[dict]:
    by_player = defaultdict(list)
    for item in games:
        for player in item.team.players:
            by_player[player.id].append((item, player))
    pools = []
    for player_id, appearances in sorted(by_player.items()):
        by_pick = defaultdict(list)
        for appearance in appearances:
            by_pick[appearance[1].champion_id].append(appearance)
        picks = []
        for champion_id, observations in by_pick.items():
            picks.append({
                "champion_id": champion_id,
                "champion_name": observations[-1][1].champion_name,
                "observed_games": len(observations),
                "eligible_games": len(appearances),
                "series": len({item.series.id for item, _ in observations}),
                "patches": sorted({item.game.patch for item, _ in observations if item.game.patch is not None}),
                "roles": dict(sorted(Counter(player.role for _, player in observations if player.role).items())),
                "examples": [item.reference() for item, _ in reversed(observations[-EXAMPLES:])],
            })
        pools.append({
            "player_id": player_id,
            "player_name": appearances[-1][1].name,
            "eligible_games": len(appearances),
            "eligible_series": len({item.series.id for item, _ in appearances}),
            "observed_roles": dict(sorted(Counter(player.role for _, player in appearances if player.role).items())),
            "picks": sorted(picks, key=lambda row: (-row["observed_games"], row["champion_id"])),
        })
    return pools


def _first_dragon(item: _GameView) -> tuple[Objective | None, str | None, str | None]:
    game = item.game
    if not game.objective_coverage:
        return None, None, "objective_reversal_or_unknown_game"
    capture = next((event for event in game.objectives if event.kind == "dragon"), None)
    if capture is None:
        return None, None, "no_dragon_event"
    if capture.second is None:
        return None, None, "first_dragon_clock_missing"
    if not DRAGON_WINDOW[0] <= capture.second <= DRAGON_WINDOW[1]:
        return None, None, "first_dragon_outside_window"
    owners = {
        player.id: team.id for team in game.teams for player in team.players
    }
    owner = owners.get(capture.player_id)
    if owner is None:
        return capture, None, "first_dragon_owner_missing"
    return capture, owner, None


def _timed_sample(trajectory: tuple[Position, ...], at: int) -> Position | None:
    end = bisect(trajectory, at, key=lambda position: position.second)
    if not end or trajectory[end - 1].second < at - POSITION_FRESHNESS:
        return None
    return trajectory[end - 1]


def _zone(position: Position) -> str:
    if (position.x - 0.64) ** 2 + (position.y - 0.29) ** 2 <= 0.14 ** 2:
        return "lower_river"
    if position.x <= 0.35 and position.y >= 0.65:
        return "upper_side"
    return "elsewhere"


def _setup(item: _GameView, capture: Objective) -> dict | None:
    assert capture.second is not None
    paths = []
    for player in item.team.players:
        trajectory = item.game.trajectories.get(player.id, ())
        before = _timed_sample(trajectory, capture.second - SETUP_LEADS[0])
        after = _timed_sample(trajectory, capture.second - SETUP_LEADS[1])
        if before is None or after is None:
            return None
        paths.append({
            "player_id": player.id, "champion_name": player.champion_name,
            "before": {"second": before.second, "x": round(before.x, 3), "y": round(before.y, 3), "zone": _zone(before)},
            "after": {"second": after.second, "x": round(after.x, 3), "y": round(after.y, 3), "zone": _zone(after)},
        })
    before_count = sum(path["before"]["zone"] == "lower_river" for path in paths)
    after_count = sum(path["after"]["zone"] == "lower_river" for path in paths)
    upper_side_count = sum(path["after"]["zone"] == "upper_side" for path in paths)
    return {
        **item.reference(), "capture_second": capture.second, "lower_river_before": before_count,
        "lower_river_after": after_count, "upper_side_after": upper_side_count,
        "supports": after_count >= 3 and after_count - before_count >= 2,
        "upper_side_presence": upper_side_count >= 2, "positions": paths,
    }


def _macro(games: list[_GameView], team_id: str) -> dict:
    observed_by_team: Counter[str] = Counter()
    game_missing: Counter[str] = Counter()
    missing_setup: Counter[str] = Counter()
    capture_examples = []
    capture_counterexamples = []
    setup_examples = []
    seen_series = set()
    series_timed = 0
    series_owned = 0
    series_captures = 0
    games_timed = 0
    other_objectives = Counter()
    for item in games:
        first_eligible = item.series.id not in seen_series
        seen_series.add(item.series.id)
        capture, owner, missing = _first_dragon(item)
        if missing:
            game_missing[missing] += 1
        if capture is not None:
            games_timed += 1
            if first_eligible:
                series_timed += 1
        if owner:
            observed_by_team[owner] += 1
            evidence = {**item.reference(), "capture_second": capture.second, "capturing_team_id": owner}
            (capture_examples if owner == team_id else capture_counterexamples).append(evidence)
            if first_eligible:
                series_owned += 1
                series_captures += int(owner == team_id)
        if item.game.objective_coverage:
            kinds = {event.kind for event in item.game.objectives if event.kind != "dragon"}
            other_objectives.update(kinds)
        if not first_eligible:
            continue
        if capture is None:
            missing_setup[missing] += 1
            continue
        setup = _setup(item, capture)
        if setup is None:
            missing_setup["incomplete_fresh_positions"] += 1
            continue
        setup["capturing_team_id"] = owner
        setup_examples.append(setup)

    supports = sum(example["supports"] for example in setup_examples)
    upper_presence = sum(example["upper_side_presence"] for example in setup_examples)
    return {
        "first_dragon": {
            "eligible_games": len(games), "games_with_timed_capture": games_timed,
            "captures_by_team": dict(sorted(observed_by_team.items())), "missing": dict(sorted(game_missing.items())),
            "eligible_series": len(seen_series), "series_with_timed_capture": series_timed,
            "series_with_attributed_capture": series_owned, "series_captured_by_team": series_captures,
            "interval_95": _interval(series_captures, series_owned),
            "examples": list(reversed(capture_examples[-EXAMPLES:])),
            "counterexamples": list(reversed(capture_counterexamples[-EXAMPLES:])),
        },
        "dragon_setup": {
            "eligible_series": len(seen_series), "observed_series": len(setup_examples),
            "supports": supports, "interval_95": _interval(supports, len(setup_examples)),
            "upper_side_presence": upper_presence,
            "upper_side_interval_95": _interval(upper_presence, len(setup_examples)),
            "examples": [example for example in reversed(setup_examples) if example["supports"]][:EXAMPLES],
            "counterexamples": [example for example in reversed(setup_examples) if not example["supports"]][:EXAMPLES],
            "missing": dict(sorted(missing_setup.items())),
        },
        "other_neutral_objectives": {"games_with_event_by_kind": dict(sorted(other_objectives.items())), "eligible_games": len(games)},
        "measurement": {
            "first_dragon_clock_window": list(DRAGON_WINDOW),
            "seconds_before_capture": list(SETUP_LEADS),
            "freshness_tolerance_seconds": POSITION_FRESHNESS,
            "lower_river_center_radius": [0.64, 0.29, 0.14],
            "upper_side_x_max_y_min": [0.35, 0.65],
            "supports_if_lower_river_after_at_least": 3,
            "supports_if_lower_river_increase_at_least": 2,
            "interval_unit": "first eligible game per series",
            "interval_method": "95% Wilson interval over observed opportunities",
        },
    }


def _reveal(games: list[_GameView]) -> list[dict]:
    result = []
    for item in games:
        prior_picks = sorted({
            player.champion_name
            for game in item.series.games if game.number < item.game.number
            for team in game.teams for player in team.players
        })
        result.append({
            **item.reference(),
            "roster": [
                {"player_id": player.id, "champion_id": player.champion_id, "champion_name": player.champion_name}
                for player in item.team.players
            ],
            "prior_game_picks": prior_picks,
            "draft": [
                {"order": action.order, "kind": action.kind, "team_id": action.team_id, "champion_id": action.champion_id}
                for action in item.game.draft
            ],
            "won": item.team.won,
        })
    return result


def build_report(
    series: Iterable[Series], *, team_id: str, cutoff: str, patch: str | None = None,
    roster: set[str] | None = None, source: str | None = None, reveal_through: str | None = None,
) -> dict:
    barrier = cutoff_at(cutoff)
    horizon = cutoff_at(reveal_through) if reveal_through is not None else None
    if horizon is not None and horizon <= barrier:
        raise ValueError("reveal horizon must be after cutoff")
    if roster is not None and (len(roster) != 5 or "" in roster):
        raise ValueError("roster requires exactly five distinct player IDs")
    ordered = sorted(series, key=lambda item: (item.ended_at, item.started_at, item.id))
    if len({item.id for item in ordered}) != len(ordered):
        raise ValueError("series IDs must be unique across the report")
    sources = {item.source for item in ordered}
    report_source = source or next(iter(sources), "observed")
    if report_source not in ("synthetic", "observed") or any(origin != report_source for origin in sources):
        raise ValueError("one evidence report requires a single source")
    training_series = [item for item in ordered if item.ended_at < barrier]
    team_games = _cohort(training_series, team_id, None, None)
    before = _cohort(training_series, team_id, patch, roster)
    names = [item.team.name for item in team_games]
    sides = Counter(item.team.side or "unknown" for item in before)
    result = {
        "schema_version": SCHEMA_VERSION,
        "source": report_source,
        "query": {
            "team_id": team_id, "team_name": names[-1] if names else None, "cutoff": _utc(barrier),
            "patch": patch, "roster": sorted(roster) if roster is not None else None,
        },
        "quality": {
            "completed_series_before_cutoff": len(training_series),
            "eligible_series": len({item.series.id for item in before}), "eligible_games": len(before),
            "team_games_before_filters": len(team_games),
            "team_games_without_patch": sum(item.game.patch is None for item in team_games),
            "games_without_patch": sum(item.game.patch is None for item in before),
            "games_with_checked_draft": sum(bool(item.game.draft) for item in before),
            "eligible_side_counts": dict(sorted(sides.items())),
        },
        "pools": _pools(before),
        "macro": _macro(before, team_id),
    }
    if horizon is not None:
        revealed = _cohort(
            (item for item in ordered if item.started_at >= barrier and item.ended_at < horizon),
            team_id, patch, roster,
        )
        result["reveal"] = {
            "through": _utc(horizon),
            "crossing_cutoff_series": sum(item.started_at < barrier <= item.ended_at < horizon for item in ordered),
            "eligible_series": len({item.series.id for item in revealed}),
            "games": _reveal(revealed),
        }
    return result


SYNTHETIC_TEAM = "meridian"

_SYNTHETIC_ROSTERS = {
    SYNTHETIC_TEAM: (
        ("Aster", "top", ("Ornn", "Gnar", "K'Sante")),
        ("Bramble", "jungle", ("Sejuani", "Maokai", "Vi")),
        ("Comet", "mid", ("Ahri", "Azir", "Taliyah")),
        ("Dune", "bot", ("Jinx", "Kai'Sa", "Xayah")),
        ("Echo", "support", ("Rakan", "Nautilus", "Rell")),
    ),
    "halcyon": (
        ("Frost", "top", ("Sion", "Rumble", "Gwen")),
        ("Gale", "jungle", ("Lee Sin", "Wukong", "Poppy")),
        ("Haze", "mid", ("Orianna", "Sylas", "Akali")),
        ("Indigo", "bot", ("Varus", "Aphelios", "Ezreal")),
        ("Juniper", "support", ("Braum", "Leona", "Renata Glasc")),
    ),
}


def _synthetic_teams(variant: int, winner: str) -> list[dict]:
    result = []
    for team_id, players in _SYNTHETIC_ROSTERS.items():
        roster = []
        for name, role, champions in players:
            champion = champions[variant % len(champions)]
            roster.append({
                "id": name.lower(), "name": name, "roles": [{"name": role}], "participationStatus": "active",
                "character": {"id": "synthetic-" + champion.lower().replace(" ", "-"), "name": champion},
            })
        blue = (team_id == SYNTHETIC_TEAM) == (variant % 2 == 0)
        result.append({
            "id": team_id, "name": team_id.title(), "side": "blue" if blue else "red",
            "players": roster, "won": team_id == winner,
        })
    return result


def _synthetic_draft(teams: list[dict]) -> list[dict]:
    blue, red = sorted(teams, key=lambda team: team["side"])
    bans = iter((
        "Akshan", "Alistar", "Anivia", "Annie", "Ashe", "Aurelion Sol",
        "Aurora", "Draven", "Ekko", "Fizz",
    ))
    picks = {team["id"]: iter(team["players"]) for team in teams}
    actions = []
    for kind, order in (("ban", "BRBRBR"), ("pick", "BRRBBR"), ("ban", "RBRB"), ("pick", "RBBR")):
        for side in order:
            team = blue if side == "B" else red
            champion = (
                "synthetic-" + next(bans).lower().replace(" ", "-")
                if kind == "ban" else next(picks[team["id"]])["character"]["id"]
            )
            actions.append({
                "sequenceNumber": str(len(actions) + 1), "type": kind,
                "drafter": {"id": team["id"]}, "draftable": {"id": champion},
            })
    return actions


def _synthetic_envelopes(
    series_id: str, start: datetime, index: int, wins: tuple[str, ...], *,
    missing_positions: bool = False, invalid: bool = False,
) -> Iterable[str]:
    sequence = 0
    patch = "26.20" if index < 4 else "26.21"

    def wrap(at: datetime, kind: str, state: dict | None = None, **fields: dict) -> str:
        nonlocal sequence
        sequence += 1
        envelope = {
            "seriesId": series_id, "sequenceNumber": sequence, "occurredAt": _utc(at),
            "events": [{"type": kind, "seriesState": state or {"id": series_id}, **fields}],
        }
        return json.dumps(envelope)

    yield wrap(start, "grid-started-feed")
    final_games = []
    for number, winner in enumerate(wins, start=1):
        game_start = start + timedelta(minutes=45 * (number - 1), seconds=10)
        game_id = f"{series_id}-{number}"
        teams = _synthetic_teams((index + number - 1) % 3, winner)
        draft = _synthetic_draft(teams)
        game = {
            "id": game_id, "sequenceNumber": number, "titleVersion": {"value": patch},
            "startedAt": _utc(game_start),
            "map": {"bounds": {"min": {"x": 0, "y": 0}, "max": {"x": 15000, "y": 15000}}},
            "draftActions": draft,
        }
        yield wrap(
            game_start, "series-started-game", {"id": series_id, "games": [game]},
            target={"type": "game", "id": game_id},
        )
        capture_second = 390 + 19 * index + 6 * (number - 1)
        capture_team = teams[0 if index % 3 != 1 else 1]
        plan = index % 3
        for lead in (30, 10):
            sampled = []
            for team in teams:
                players = []
                for i, player in enumerate(team["players"]):
                    if missing_positions and i == 4 and lead == 10:
                        continue
                    x, y = 5300 + i * 900, 6800 + i * 600
                    if (lead == 10 and plan == 0 and i < 4) or (plan == 2 and i < 3):
                        x, y = 8900 + i * 400, 3900 + i * 220
                    elif plan == 1 and i < 2:
                        x, y = 2700 + i * 640, 10700 - i * 250
                    players.append({"id": player["id"], "position": {"x": x, "y": y}})
                sampled.append({"id": team["id"], "players": players})
            second = capture_second - lead
            update = {
                "id": game_id, "clock": {"type": "gameClock", "currentSeconds": second}, "teams": sampled,
            }
            yield wrap(
                game_start + timedelta(seconds=second), "game-sampled-players", {"games": [update]},
                seriesStateDelta={"games": [{"id": game_id, "teams": sampled}]},
            )
        yield wrap(
            game_start + timedelta(seconds=capture_second), "player-completed-slayDragon",
            {"games": [{"id": game_id, "clock": {"currentSeconds": capture_second}}]},
            actor={"type": "player", "id": capture_team["players"][1]["id"]},
        )
        yield wrap(
            game_start + timedelta(minutes=17), "player-completed-slayRiftHerald",
            {"games": [{"id": game_id, "clock": {"currentSeconds": 1020}}]},
            actor={"type": "player", "id": teams[1]["players"][1]["id"]},
        )
        box_score = {**game, "started": True, "finished": True, "teams": teams}
        final_games.append(box_score)
        played_through = game_start + timedelta(minutes=31)
        yield wrap(
            played_through, "series-ended-game", {"games": [box_score]}, target={"type": "game", "id": game_id},
        )
    score = Counter(wins)
    yield wrap(
        played_through + timedelta(seconds=1), "grid-ended-feed",
        {
            "id": series_id, "format": "Bo1" if len(wins) == 1 else "Bo3", "valid": not invalid,
            "startedAt": _utc(start), "started": True, "finished": True, "games": final_games,
            "teams": [
                {"id": team_id, "score": score[team_id], "won": score[team_id] == max(score.values())}
                for team_id in _SYNTHETIC_ROSTERS
            ],
        },
        includesFullState=True,
    )


def _synthetic_series() -> tuple[Series, ...]:
    fixtures = [
        ("2026-10-01T19:00:00Z", ("meridian",)),
        ("2026-10-05T19:00:00Z", ("halcyon", "halcyon")),
        ("2026-10-09T19:00:00Z", ("meridian",)),
        ("2026-10-13T19:00:00Z", ("meridian", "halcyon", "meridian")),
        ("2026-10-20T19:00:00Z", ("halcyon",)),
        ("2026-10-26T19:00:00Z", ("meridian",)),
        ("2026-10-31T23:50:00Z", ("meridian",)),
        ("2026-11-02T19:00:00Z", ("halcyon",)),
    ]
    series = []
    for index, (starts, wins) in enumerate(fixtures):
        series_id = f"synthetic-{index + 1}"
        result = parse_feed(
            _synthetic_envelopes(series_id, cutoff_at(starts), index, wins, missing_positions=index == 5),
            series_id=series_id, event="Synthetic practice archive", source="synthetic",
        )
        if result.series is None:
            raise RuntimeError(f"invalid synthetic fixture {series_id}: {result.issues}")
        series.append(result.series)
    return tuple(series)


def synthetic_report(
    cutoff: str = DEFAULT_SYNTHETIC_CUTOFF, *, team_id: str = SYNTHETIC_TEAM, patch: str | None = None,
    roster: set[str] | None = None, reveal_through: str | None = None,
) -> dict:
    return build_report(
        _synthetic_series(), cutoff=cutoff, team_id=team_id, patch=patch,
        roster=roster, source="synthetic", reveal_through=reveal_through,
    )


def local_report(
    grid_root: Path, *, team_id: str, cutoff: str, patch: str | None = None,
    roster: set[str] | None = None, series_ids: set[str] | None = None,
    reveal_through: str | None = None,
) -> dict:
    root = grid_root.expanduser().resolve()
    if root.is_relative_to(ROOT):
        raise FeedError("GRID_ROOT must be outside this repository")
    if not root.is_dir():
        raise FeedError("GRID_ROOT must point to the local starter checkout")
    specs = select_feeds(root, team_id, series_ids)
    accepted = []
    rejected = Counter()
    excluded_sessions = Counter()
    for spec in specs:
        result = read_feed(spec)
        if result.series is None:
            reasons = {issue.reason for issue in result.issues}
            rejected.update(reasons)
        else:
            accepted.append(result.series)
        excluded_sessions.update(issue.reason for issue in result.issues if issue.session is not None)
    result = build_report(
        accepted, cutoff=cutoff, team_id=team_id, patch=patch,
        roster=roster, source="observed", reveal_through=reveal_through,
    )
    result["audit"] = {
        "scope": "all selected local files, independent of analysis cutoff",
        "files_selected": len(specs), "files_admitted": len(accepted),
        "files_rejected": len(specs) - len(accepted), "rejections_by_reason": dict(sorted(rejected.items())),
        "excluded_sessions_by_reason": dict(sorted(excluded_sessions.items())),
    }
    return result


def _write_report(report: dict, destination: Path | None) -> None:
    payload = json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    if destination is None:
        sys.stdout.write(payload)
        return
    destination = destination.expanduser().resolve()
    if report["source"] == "observed" and destination.is_relative_to(ROOT):
        raise FeedError("observed report output must be outside this repository")
    temporary_name = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=destination.parent, delete=False,
        ) as stream:
            temporary_name = stream.name
            stream.write(payload)
        Path(temporary_name).replace(destination)
    finally:
        if temporary_name is not None:
            Path(temporary_name).unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--synthetic", action="store_true", help="use the deterministic fictional archive")
    mode.add_argument("--grid-root", type=Path, help="path to your external local starter checkout")
    parser.add_argument("--team", help="stable team ID (Meridian by default in synthetic mode)")
    parser.add_argument("--cutoff", help="exclusive series availability cutoff in UTC")
    parser.add_argument("--patch", help="exact patch as recorded in the game index")
    parser.add_argument("--roster", help="five comma-separated player IDs to match as a complete roster")
    parser.add_argument("--series-id", action="append", help="scope to an explicitly selected indexed series ID")
    parser.add_argument("--reveal-through", help="exclusive horizon for an explicitly revealed holdout")
    parser.add_argument("--output", type=Path, help="write JSON to a file, or print it when omitted")
    args = parser.parse_args()
    try:
        roster = {item.strip() for item in args.roster.split(",")} if args.roster is not None else None
        if args.roster is not None and len(args.roster.split(",")) != 5:
            raise ValueError("roster requires exactly five distinct player IDs")
        configured_root = None if args.synthetic else args.grid_root or os.environ.get("GRID_ROOT")
        if configured_root:
            if args.team is None or args.cutoff is None:
                raise ValueError("local mode requires --team and --cutoff")
            report = local_report(
                Path(configured_root), cutoff=args.cutoff, team_id=args.team, patch=args.patch, roster=roster,
                series_ids=set(args.series_id or ()) or None, reveal_through=args.reveal_through,
            )
        else:
            if args.series_id:
                raise ValueError("--series-id requires a local GRID root")
            report = synthetic_report(
                cutoff=args.cutoff or DEFAULT_SYNTHETIC_CUTOFF,
                team_id=args.team or SYNTHETIC_TEAM, patch=args.patch, roster=roster,
                reveal_through=args.reveal_through,
            )
        _write_report(report, args.output)
    except (ValueError, OSError, csv.Error) as error:
        parser.exit(2, f"evidence: {error}\n")


if __name__ == "__main__":
    main()
