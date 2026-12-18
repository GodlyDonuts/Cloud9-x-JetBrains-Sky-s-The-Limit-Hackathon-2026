"""Independently replay turn-17 controls and optionally audit the scored holdout."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timedelta
import hashlib
from itertools import combinations, permutations
import json
from pathlib import Path
import random

from metis import closing_data
from metis.closing_data import FixtureSet, Opening
from metis.reserve_forecast import PLAYER_FIELDS, TEAM_FIELDS
from metis.role_transfer import ROLES


_WINDOW = timedelta(days=42)
_EMBARGO = timedelta(hours=6)
_ROLE_ORDER = sorted(ROLES)
_ASSIGNMENTS = tuple(
    (assignment[:4], assignment[4]) for assignment in permutations(ROLES)
)
_METHODS = ("model", "field", "team", "role", "comfort")
_FROZEN_FORECAST = "2d2fd27c3e780d426973581a274a8fc987321efdfedc7d8bb755a3f16fbdafbc"
_LEAGUES = ("LCP", "LTA S")
_SEED = 17702025
_DRAWS = 20_000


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


def _digest(value):
    canonical = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf8")).hexdigest()


def _source_population(directory):
    """Find full fixtures and their draft actions directly in the source tables."""
    calendar = directory / "fixtures.json"
    if hashlib.sha256(calendar.read_bytes()).hexdigest() != closing_data.CALENDAR:
        raise ValueError("Unrecognized fixture calendar.")
    schedules = defaultdict(list)
    scheduled = defaultdict(list)

    def key(league, number, blue, red):
        return league, int(number), blue, red

    aliases = {"LTA South": "LTA S", "LCP": "LCP"}
    for row in json.loads(calendar.read_text(encoding="utf8")):
        seats = [
            "PSG Talon" if row[k] == "TALON (Hong Kong Team)" else row[k]
            for k in ("first_pick_team", "second_pick_team")
        ]
        stamp = datetime.fromisoformat(row["scheduled_series_start_utc"].removesuffix("Z"))
        match = key(aliases[row["league"]], row["game_number"], *seats)
        schedules[match].append((stamp, row))
        scheduled[row["series_id"]].append(row)

    records = closing_data.table(directory, 2025, _LEAGUES, "teams", (*TEAM_FIELDS, "first_pick"))
    joined = defaultdict(list)
    used = set()
    for ref, pair in records.items():
        sides = {r["side"]: r for r in pair}
        if len(pair) != 2 or sides.keys() != {"Blue", "Red"}:
            raise ValueError(f"Invalid source seats at {ref}.")
        blue, red = (sides[k] for k in ("Blue", "Red"))
        if any(blue[k] != red[k] for k in ("league", "game_number", "date", "patch")):
            raise ValueError(f"Inconsistent source metadata at {ref}.")
        match = key(blue["league"], blue["game_number"], blue["team_name"], red["team_name"])
        observed = datetime.fromisoformat(blue["date"])
        options = [
            (stamp, row)
            for stamp, row in schedules[match]
            if abs(stamp - observed) < timedelta(hours=10)
        ]
        if len(options) != 1:
            raise ValueError(f"Expected one fixture match at {ref}.")
        stamp, row = options[0]
        if row["game_id"] in used:
            raise ValueError(f"Two source games share one calendar slot at {ref}.")
        used.add(row["game_id"])
        joined[row["series_id"]].append((row["game_number"], ref, stamp, observed, blue, red))

    admitted = {}
    quarantined = {}
    scheduled_multi = 0
    for fixture_id, calendar_rows in scheduled.items():
        best_of = calendar_rows[0]["best_of"]
        if best_of == 1:
            continue
        scheduled_multi += len(calendar_rows)
        if any(row["game_id"] not in used for row in calendar_rows):
            continue
        maps = sorted(joined[fixture_id])
        if [g[0] for g in maps] != list(range(1, len(maps) + 1)):
            raise ValueError(f"Broken calendar sequence at {fixture_id}.")
        cutoff = min(maps[0][2:4]).isoformat()
        series = maps[0][1]
        actions = {}
        carry = set()
        bad = False
        for number, ref, _, _, blue, red in maps:
            picks, bans = (
                [[side[f"{action}{i}"].strip() for i in range(1, 6)] for side in (blue, red)]
                for action in ("pick", "ban")
            )
            draft = [name for group in picks + bans for name in group]
            bad |= (
                "" in draft or len(set(draft)) != 20 or bool(carry.intersection(draft))
                or (blue["first_pick"], red["first_pick"]) != ("TRUE", "FALSE")
            )
            public = {
                "cutoff": cutoff, "game": number, "league": blue["league"], "ref": ref,
                "series": series, "teams": [blue["team_name"], red["team_name"]],
            }
            actions[ref] = (
                public,
                {
                    "first": picks[0][:3], "second": picks[1][:4],
                    "bans": bans, "locked": sorted(carry), "patch": blue["patch"],
                },
                picks[0][3:] + picks[1][4:],
            )
            carry.update(picks[0] + picks[1])
        if bad:
            quarantined.update({ref: details[0] for ref, details in actions.items()})
        else:
            admitted.update(actions)
    return admitted, quarantined, scheduled_multi


def _counts(games):
    result = {
        "n": len(games), "series": len({g["series"] for g in games}),
        "missing": 0, "quarantined": 0, "newToTeam": 0, "withForeign": 0,
    }
    for method in _METHODS:
        result[method] = dict.fromkeys(
            ("hit", "first", "slots", "taken", "hitNew", "hitForeign", "signals", "matched", "false"), 0,
        )
    for game in games:
        if "end" not in game:
            result["quarantined"] += 1
            continue
        actual = game["end"][-1]
        novel = game["earlier"] == 0
        foreign = novel and game["foreign"] >= 2
        result["missing"] += not game["available"]
        result["newToTeam"] += novel
        result["withForeign"] += foreign
        for method, tips in game["tips"].items():
            metrics = result[method]
            hit = actual in tips
            signals = set(tips).intersection(game["transfer"])
            metrics["hit"] += hit
            metrics["first"] += bool(tips and actual == tips[0])
            metrics["slots"] += len(tips)
            metrics["taken"] += sum(tip in game["end"][:2] for tip in tips)
            metrics["hitNew"] += hit and novel
            metrics["hitForeign"] += hit and foreign
            metrics["signals"] += len(signals)
            metrics["matched"] += actual in signals
            metrics["false"] += len(signals - {actual})
    return result


def _paired_bounds(games, *, draws=_DRAWS, rank=250):
    control_names = _METHODS[1:]
    fixtures = defaultdict(list)
    for game in games:
        fixtures[game["league"], game["cutoff"], game["series"]].append(game)
    strata = defaultdict(list)
    for (league, _, _), group in sorted(fixtures.items()):
        counts = _counts(group)
        strata[league].append(
            (len(group), *(counts["model"]["hit"] - counts[m]["hit"] for m in control_names))
        )

    results = [[] for _ in control_names]
    rng = random.Random(_SEED)
    for _ in range(draws):
        n = 0
        sums = [0] * len(control_names)
        for league in _LEAGUES:
            stratum = strata[league]
            for _ in stratum:
                size, *deltas = stratum[rng.randrange(len(stratum))]
                n += size
                for i, delta in enumerate(deltas):
                    sums[i] += delta
        for sample, total in zip(results, sums):
            sample.append(total / n)
    return {m: sorted(sample)[rank - 1] for m, sample in zip(control_names, results)}


def _summary(games, scheduled_multi):
    pooled = _counts(games)
    later = _counts([g for g in games if g["game"] > 1])
    groups = {league: [g for g in games if league == g["league"]] for league in _LEAGUES}
    leagues = {league: _counts(group) for league, group in groups.items()}
    by_game = {
        league: {
            str(number): _counts([g for g in group if g["game"] == number])
            for number in sorted({g["game"] for g in group})
        }
        for league, group in groups.items()
    }
    without = {
        opponent: _counts([g for g in games if g["teams"][1] != opponent])
        for opponent in sorted({g["teams"][1] for g in games})
    }
    comparisons = {}
    for method, lower in _paired_bounds(games).items():
        extra = pooled["model"]["hit"] - pooled[method]["hit"]
        gain = extra / pooled["n"]
        worst, excluded = min(
            ((c["model"]["hit"] - c[method]["hit"]) / c["n"], team)
            for team, c in without.items()
            if c["n"]
        )
        checks = {
            "direction": all(c["model"]["hit"] > c[method]["hit"] for c in (*leagues.values(), later)),
            "interval": lower > 0,
            "minimum": gain >= 0.05,
        }
        comparisons[method] = {
            "extra": extra, "gain": gain, "lower": lower, "worstLeaveOut": worst,
            "excluded": excluded, "checks": checks, "passes": all(checks.values()),
        }
    return {
        "pooled": pooled, "later": later, "leagues": leagues, "byGame": by_game,
        "comparisons": comparisons, "passes": all(c["passes"] for c in comparisons.values()),
        "scheduled": {m: pooled[m]["hit"] / scheduled_multi for m in _METHODS},
        "seed": _SEED, "draws": _DRAWS,
    }


class _RevealAudit:
    def __init__(self, directory, forecast, reveal, by_ref):
        scored = json.loads(reveal.read_text(encoding="utf8"))
        if _digest(forecast) != _FROZEN_FORECAST or scored["forecasts"] != _FROZEN_FORECAST:
            raise ValueError("Forecast and reveal differ from the registered frozen digest.")
        self.admitted, quarantine, self.scheduled = _source_population(directory)
        frozen_quarantine = {row["ref"]: row for row in forecast["quarantine"]}
        if frozen_quarantine != quarantine or len(forecast["quarantine"]) != len(quarantine):
            raise ValueError("Quarantined fixtures do not match source draft legality.")
        labels = scored["labels"]
        self.labels = {row["ref"]: row for row in labels}
        if self.admitted.keys() != by_ref.keys() or self.admitted.keys() != self.labels.keys():
            raise ValueError("The reveal must cover every admitted source map exactly once.")
        if [row["ref"] for row in forecast["rows"]] != [row["ref"] for row in labels]:
            raise ValueError("Label rows must match the full ordered forecast population.")
        self.expect_summary = scored["summary"]
        self.games = list(quarantine.values())
        self.source_players = closing_data.table(directory, 2025, _LEAGUES, "players", PLAYER_FIELDS)
        self.duos = defaultdict(list)
        self.picks = defaultdict(list)
        self.last = Counter()

    def add_history(self, fixture):
        carry = set()
        for game in fixture.maps:
            actions = [name for group in game.picks + game.bans for name in group]
            if (
                len(actions) != 20 or len(set(actions)) != 20 or not all(actions)
                or carry.intersection(actions)
            ):
                raise ValueError(f"Illegal historical draft at {game.ref}.")
            if fixture.cutoff.year >= 2025:
                carry.update(game.picks[0] + game.picks[1])
            self.last[game.picks[1][-1]] += 1
            for team, picks in zip(game.teams, game.picks):
                observation = (game.at, game.league, team)
                for name in picks:
                    self.picks[name].append(observation)
                for duo in combinations(sorted(picks), 2):
                    self.duos[duo].append(observation)

    def evidence(self, op, name):
        current_year = op.cutoff.year
        player_team = op.teams[1]
        start = op.cutoff - _WINDOW
        foreign_start = op.cutoff - timedelta(days=56)
        pair = tuple(sorted((op.second[-1], name)))
        duos = self.duos.get(pair, ())
        observations = self.picks.get(name, ())
        return [
            sum(at.year == current_year and team == player_team for at, _, team in observations),
            sum(at >= start for at, _, _ in observations),
            sum(at.year == current_year and team == player_team for at, _, team in duos),
            len({team for at, league, team in duos
                 if at >= foreign_start and league != op.league and team != player_team}),
            self.last[name],
        ]

    def record(self, row, op, candidates):
        public, opening_actions, finish = self.admitted.pop(op.ref)
        expected_opening = {
            **public, **opening_actions, "candidates": len(candidates), "pool": _digest(sorted(candidates)),
        }
        for key, value in expected_opening.items():
            if row[key] != value:
                raise ValueError(f"Frozen {key} disagrees with the source opening at {op.ref}.")
        names = set().union(*row["tips"].values())
        pair_counts = {}
        transfer = set()
        for name in candidates | {finish[-1]}:
            ev = self.evidence(op, name)
            pair_counts[name] = ev[2:4]
            if name in candidates and ev[2] == 0 and ev[3] >= 2:
                transfer.add(name)
            if name in names and (saved := row["evidence"].get(name)) != ev:
                raise ValueError(
                    f"Historical evidence for {name} disagrees at {op.ref}: {ev!r} vs {saved!r}"
                )
        if set(row["evidence"]) != names or row["transfer"] != sorted(transfer):
            raise ValueError(f"Transfer nominations or evidence differs at {op.ref}.")
        roles = [
            p["position"] for p in self.source_players[op.ref]
            if p["side"] == "Red" and p["champion"] == finish[-1]
        ]
        if len(roles) != 1:
            raise ValueError(f"Unexpected final role source join at {op.ref}.")
        earlier, foreign = pair_counts[finish[-1]]
        label = {
            "ref": op.ref, "end": finish, "role": roles[0],
            "available": finish[-1] in candidates, "earlier": earlier, "foreign": foreign,
        }
        if self.labels[op.ref] != label:
            raise ValueError(f"Revealed label disagrees with the source at {op.ref}.")
        self.games.append({**public, **label, "tips": row["tips"], "transfer": transfer})

    def finish(self):
        if self.admitted:
            raise ValueError("Forecast omitted one or more admitted source maps.")
        summary = _summary(self.games, self.scheduled)
        for key, value in summary.items():
            if self.expect_summary.get(key) != value:
                if key == "comparisons":
                    raise ValueError(f"Paired results disagree: {value!r}")
                raise ValueError(f"Source-derived summary differs at {key}.")
        return {
            "scheduled_maps": self.scheduled,
            "scheduled_rates": summary["scheduled"],
            "primary": summary["pooled"],
            "later": summary["later"],
            "leagues": summary["leagues"],
            "byGame": summary["byGame"],
            "comparisons": summary["comparisons"],
            "passes": summary["passes"],
        }


def verify(
    directory: Path, predictions: Path, *, cohort: str, stride: int,
    reveal: Path | None = None,
) -> dict:
    """Validate every row, then replay four controls on rows 0, stride, etc."""
    if cohort not in ("development", "targets") or stride < 1:
        raise ValueError("Choose a cohort and a positive stride.")
    if reveal is not None and cohort != "targets":
        raise ValueError("--reveal requires the targets cohort.")
    forecast = json.loads(predictions.read_text(encoding="utf8"))
    rows = forecast["rows"]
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
    scoring = (
        _RevealAudit(directory, forecast, reveal, by_ref) if reveal is not None else None
    )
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
            if scoring is not None:
                scoring.add_history(next_series)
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
        if scoring is not None:
            scoring.record(row, op, candidates)

    report = {"cohort": cohort, "legal_rows": len(rows), "control_rows": sampled}
    if scoring is not None:
        report["reveal"] = scoring.finish()
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--cohort", choices=("development", "targets"), required=True)
    parser.add_argument("--stride", type=int, default=1)
    parser.add_argument("--reveal", type=Path)
    args = parser.parse_args()
    try:
        report = verify(
            args.directory, args.predictions, cohort=args.cohort, stride=args.stride,
            reveal=args.reveal,
        )
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.exit(1, f"Closing audit failed: {exc}\n")
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
