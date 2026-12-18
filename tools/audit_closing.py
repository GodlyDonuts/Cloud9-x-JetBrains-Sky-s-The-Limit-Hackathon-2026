"""Independently replay the turn-17 controls against a saved shortlist file."""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import timedelta
from itertools import permutations
import json
from pathlib import Path

from metis import closing_data
from metis.closing_data import FixtureSet, Opening
from metis.role_transfer import ROLES


_WINDOW = timedelta(days=42)
_EMBARGO = timedelta(hours=6)
_ROLE_ORDER = sorted(ROLES)
_ASSIGNMENTS = tuple(
    (assignment[:4], assignment[4]) for assignment in permutations(ROLES)
)
_METHODS = ("model", "field", "team", "role", "comfort")


def _check_prior(prior: list[FixtureSet], op: Opening) -> None:
    seen = set()
    for series in prior:
        if not series.maps:
            raise ValueError("Empty historical fixture.")
        dates = [game.at for game in series.maps]
        if (
            dates != sorted(dates)
            or series.cutoff > dates[0]
            or [game.number for game in series.maps] != list(range(1, len(dates) + 1))
        ):
            raise ValueError("Invalid historical fixture chronology.")
        for game in series.maps:
            if game.ref == op.ref:
                raise ValueError("Opening belongs to a historical fixture.")
            if game.ref in seen:
                raise ValueError("Duplicate historical fixture or map.")
            seen.add(game.ref)
        ready = dates[-1] + _EMBARGO
        if series.ready != ready or ready > op.cutoff:
            raise ValueError("Historical fixture was not ready at the opening cutoff.")


def _excluded(op: Opening) -> set[str]:
    actions = (*op.first, *op.second, *op.bans[0], *op.bans[1])
    if (
        len(op.first) != 3
        or len(op.second) != 4
        or tuple(map(len, op.bans)) != (5, 5)
        or len(set(actions)) != 17
        or not all(actions)
        or op.locked.intersection(actions)
    ):
        raise ValueError("Opening does not represent 17 distinct legal actions.")
    return set(actions) | op.locked


def _missing_role(picks, recent_role, older_role):
    # All assignments use each visible champion once, so its normalizing
    # denominator cancels when comparing role masses. Scale by 10 to keep
    # one-tenth and half-count weights exact, including ties.
    weights = [
        {
            role: 10 * recent_role[name, role] + older_role[name, role] + 5
            for role in ROLES
        }
        for name in picks
    ]
    mass = Counter()
    for occupied, empty in _ASSIGNMENTS:
        product = 1
        for by_role, role in zip(weights, occupied):
            product *= by_role[role]
        mass[empty] += product
    return min(ROLES, key=lambda role: (-mass[role], role))


def controls(prior: list[FixtureSet], op: Opening) -> dict[str, list[str]]:
    """Recompute the four ordered controls using complete, ready fixtures."""
    _check_prior(prior, op)
    excluded = _excluded(op)
    total = Counter()
    recent = Counter()
    team_year = Counter()
    team_recent = Counter()
    recent_role = Counter()
    older_role = Counter()
    team_year_role = Counter()
    opponent = op.teams[1]
    since = op.cutoff - _WINDOW

    for series in prior:
        for game in series.maps:
            in_window = game.at >= since
            this_year = game.at.year == op.cutoff.year
            complete_roles = len(game.roles) == 2 and all(
                sorted(seat) == _ROLE_ORDER for seat in game.roles
            )
            for seat, (team, picks) in enumerate(zip(game.teams, game.picks)):
                total.update(picks)
                if in_window:
                    recent.update(picks)
                if team == opponent:
                    if this_year:
                        team_year.update(picks)
                    if in_window:
                        team_recent.update(picks)
                if complete_roles:
                    observation = tuple(zip(picks, game.roles[seat]))
                    (recent_role if in_window else older_role).update(observation)
                    if team == opponent and this_year:
                        team_year_role.update(observation)

    candidates = total.keys() - excluded
    desired = _missing_role(op.second, recent_role, older_role)

    def rank(*counts):
        return sorted(
            candidates, key=lambda name: tuple(-count[name] for count in counts) + (name,)
        )[:2]

    field = (recent, total)
    in_role = Counter({name: recent_role[name, desired] for name in candidates})
    team_in_role = Counter(
        {name: team_year_role[name, desired] for name in candidates}
    )
    return {
        "field": rank(*field),
        "team": rank(team_year, team_recent, *field),
        "role": rank(in_role, *field),
        "comfort": rank(team_in_role, in_role, *field),
    }


def _project(fixture: FixtureSet, index: int) -> Opening:
    current = fixture.maps[index]
    previous = fixture.maps[:index]
    locks = frozenset(
        pick
        for game in previous
        if fixture.cutoff.year >= 2025
        for seat in game.picks
        for pick in seat
    )
    # Align the earlier bans by team identity when the seats swap.
    bans_by_team = {
        team: tuple(
            name
            for game in previous
            for earlier_team, bans in zip(game.teams, game.bans)
            if earlier_team == team
            for name in bans
        )
        for team in current.teams
    }
    first, second = current.picks
    return Opening(
        current.ref,
        fixture.cutoff,
        current.league,
        current.patch,
        current.number,
        current.teams,
        current.names,
        first[:3],
        second[:4],
        current.bans,
        locks,
        tuple(bans_by_team[team] for team in current.teams),
    )


def verify(directory: Path, predictions: Path, *, cohort: str, stride: int) -> dict:
    """Validate every row, then replay four controls on rows 0, stride, etc."""
    if cohort not in ("development", "targets") or stride < 1:
        raise ValueError("Choose a cohort and a positive stride.")
    rows = json.loads(predictions.read_text(encoding="utf8"))["rows"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected a nonempty rows list.")

    earlier, _ = closing_data.load(directory, 2024, targets=False)
    development, _ = closing_data.load(directory, 2025, targets=False)
    if cohort == "targets":
        targets, _ = closing_data.load(directory, 2025, targets=True)
        forecast_fixtures = [series for series in targets if series.best_of > 1]
    else:
        targets = []
        forecast_fixtures = development

    by_ref = {
        game.ref: (series, index)
        for series in forecast_fixtures
        for index, game in enumerate(series.maps)
    }
    pending = iter(sorted(earlier + development + targets, key=lambda s: s.ready))
    next_series = next(pending, None)
    prior = []
    historical_picks = set()
    seen = set()
    previous_key = None
    sampled = 0
    for slot, row in enumerate(rows):
        if not isinstance(row, dict) or not isinstance(row.get("ref"), str):
            raise ValueError(f"Forecast row {slot + 1} is missing a map reference.")
        ref = row["ref"]
        if ref in seen or ref not in by_ref:
            raise ValueError(f"Unknown or repeated forecast map {ref!r}.")
        seen.add(ref)
        series, index = by_ref[ref]
        op = _project(series, index)
        if op != closing_data.opening(series, index):
            raise ValueError(f"Opening projection disagrees for {ref}.")
        key = (op.cutoff, series.maps[0].ref, op.number)
        if previous_key is not None and key < previous_key:
            raise ValueError(f"Forecasts are out of chronological order at {ref}.")
        previous_key = key
        while next_series is not None and next_series.ready <= op.cutoff:
            prior.append(next_series)
            historical_picks.update(
                pick for game in next_series.maps for seat in game.picks for pick in seat
            )
            next_series = next(pending, None)

        candidates = historical_picks - _excluded(op)
        tips = row.get("tips")
        if not isinstance(tips, dict):
            raise ValueError(f"{ref} is missing a shortlist object.")
        for method in _METHODS:
            names = tips.get(method)
            if (
                not isinstance(names, list)
                or len(names) > 2
                or any(not isinstance(name, str) for name in names)
                or len(set(names)) != len(names)
                or any(name not in candidates for name in names)
            ):
                raise ValueError(f"{ref} {method} has an invalid shortlist: {names!r}")
        if slot % stride == 0:
            for method, expected in controls(prior, op).items():
                if tips[method] != expected:
                    raise ValueError(
                        f"{ref} {method} differs: expected {expected!r}, got {tips[method]!r}"
                    )
            sampled += 1

    return {"cohort": cohort, "legal_rows": len(rows), "control_rows": sampled}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--cohort", choices=("development", "targets"), required=True)
    parser.add_argument("--stride", type=int, default=1)
    args = parser.parse_args()
    try:
        report = verify(
            args.directory, args.predictions, cohort=args.cohort, stride=args.stride
        )
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.exit(1, f"Closing audit failed: {exc}\n")
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
