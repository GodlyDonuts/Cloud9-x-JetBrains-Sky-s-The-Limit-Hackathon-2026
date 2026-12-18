"""Fit prior-only League of Legends resource profiles from pinned public snapshots."""

from __future__ import annotations

import argparse
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from itertools import groupby
import json
from math import fsum, isfinite, sqrt
from pathlib import Path
import sys
from time import perf_counter

from .catalog import TAGS
from .reserve_forecast import FILES, fixture_for, provenance as source_provenance
from .role_transfer import ROLES, SIDES, Series, csv_rows, file_sha256, group_series, validate_draft

PROTOCOL = Path(__file__).resolve().parents[1] / "docs" / "RESOURCE_PROTOCOL.md"
LEAGUES = frozenset(("LCS", "LEC", "LCK", "LPL"))
START = datetime(2026, 1, 1)
DATES = tuple(datetime.fromisoformat(date) for date in ("2026-06-13", "2026-09-01", "2026-11-01"))
METRICS = ("gold10", "xp10", "cs10", "gold10to15", "xp10to15", "cs10to15")
LABELS = ("Gold at 10", "XP at 10", "CS at 10", "Gold gained 10–15", "XP gained 10–15", "CS gained 10–15")
FIELDS10 = ("goldat10", "xpat10", "csat10")
FIELDS15 = ("goldat15", "xpat15", "csat15")
ZERO = (0.0,) * len(METRICS)
MIN_SERIES = 12
MIN_TEAMS = 4
EXACT_MIN = 3
SHRINK = 6
CLOUD9 = "cloud9"
CARDS = (
    (
        ("malphite-ksante", "Cloud9", "top", "thanatos", ("Malphite", "K'Sante")),
        ("wukong-pantheon", "Cloud9", "jng", "blaber", ("Wukong", "Pantheon")),
        ("twisted-fate-top", "Cloud9", "top", "thanatos", ("Twisted Fate",)),
        ("twisted-fate-mid", "Cloud9", "mid", "apa", ("Twisted Fate",)),
        ("yunara-bot", "Cloud9", "bot", "zven", ("Yunara",)),
    ),
    (
        ("camille-top", "Team Liquid", "top", "morgan", ("Camille",)),
        ("galio-mid", "Team Liquid", "mid", "quid", ("Galio",)),
        ("jax-gwen", "Cloud9", "top", "thanatos", ("Jax", "Gwen")),
        ("jax-ambessa", "Cloud9", "top", "thanatos", ("Jax", "Ambessa")),
    ),
)


@dataclass(frozen=True)
class Resource:
    series: str
    date: str
    league: str
    team: str
    team_name: str
    patch: str
    role: str
    player: str
    champion: str
    shares: tuple[float, ...]
    earned: float | None

    @property
    def context(self):
        return self.league, self.team, self.player, self.role

    @property
    def champion_role(self):
        return self.role, self.champion

    @property
    def scope(self):
        return self.league, self.role

    @property
    def cloud9(self):
        return self.league == "LCS" and self.team_name.casefold() == CLOUD9


@dataclass(frozen=True)
class ResourceSeries:
    fixture: Series
    rows: tuple[Resource, ...]
    incomplete_maps: int


def subtract(left, right):
    return tuple(a - b for a, b in zip(left, right))


def add(left, right):
    return tuple(a + b for a, b in zip(left, right))


def divide(vector, denominator):
    return tuple(value / denominator for value in vector)


def mean(values):
    values = tuple(values)
    return fsum(values) / len(values)


def average(vectors):
    values = list(vectors)
    return tuple(mean(column) for column in zip(*values)) if values else ZERO


def round_vector(vector):
    return [round(value, 3) for value in vector]


def distance(left, right):
    return sqrt(mean(value ** 2 for value in subtract(left, right)))


def numeric(row, fields):
    try:
        values = tuple(float(row[field]) for field in fields)
    except (KeyError, ValueError, TypeError):
        return None
    return values if all(isfinite(value) and value >= 0 for value in values) else None


def team_shares(players):
    early = []
    for player in players:
        first = numeric(player, FIELDS10)
        second = numeric(player, FIELDS15)
        if first is None or second is None or any(a > b for a, b in zip(first, second)):
            return None
        early.append(first + subtract(second, first))
    totals = tuple(sum(column) for column in zip(*early))
    if len(early) != 5 or any(total <= 0 for total in totals):
        return None
    earned = [numeric(player, ("earnedgold",)) for player in players]
    final_total = sum(value[0] for value in earned if value is not None)
    final = [
        100 * value[0] / final_total if final_total and all(earned) else None for value in earned
    ]
    return tuple(
        (tuple(100 * value / total for value, total in zip(row, totals)), share)
        for row, share in zip(early, final)
    )


def game_resources(series, game, team_rows, player_rows):
    output = []
    for side in SIDES:
        team = next(row for row in team_rows if row["side"] == side)
        players = [row for row in player_rows if row["side"] == side]
        length = numeric(team, ("gamelength",))
        shares = team_shares(players)
        if length is None or length[0] < 900 or shares is None or any(
            numeric(player, ("gamelength",)) != length for player in players
        ):
            return None
        for player, (early, final) in zip(players, shares):
            output.append(Resource(
                series=series.first.game_id, date=game.date.date().isoformat(), league=game.league,
                team=team["team_id"], team_name=team["team_name"], patch=game.patch,
                role=player["position"], player=player["playername"].strip().casefold(),
                champion=player["champion"], shares=early, earned=final,
            ))
    return output


def read_series(directory):
    teams, players = defaultdict(list), defaultdict(list)
    for kind, destination in (("teams", teams), ("players", players)):
        for row in csv_rows(directory / FILES[kind][0]):
            if row["league"] in LEAGUES:
                destination[row["game_id"]].append(row)
    groups, rejected = group_series([fixture_for(game_id, rows) for game_id, rows in teams.items()])
    series_rows = []
    invalid = defaultdict(int)
    for series in rejected:
        invalid[series.first.league] += 1
    for series in groups:
        if not all(validate_draft(game, teams[game.game_id], players[game.game_id]) for game in series.games):
            invalid[series.first.league] += 1
            continue
        rows = []
        incomplete = 0
        for game in series.games:
            resources = game_resources(series, game, teams[game.game_id], players[game.game_id])
            if resources is None:
                incomplete += 1
            else:
                rows.extend(resources)
        series_rows.append(ResourceSeries(series, tuple(rows), incomplete))
    return series_rows, dict(sorted(invalid.items()))


def series_means(pairs):
    values = defaultdict(list)
    for series, vector in pairs:
        values[series].append(vector)
    return {series: average(vectors) for series, vectors in values.items()}


class ResourceFit:
    def __init__(self, rows):
        self.scopes = defaultdict(list)
        self.players = defaultdict(list)
        self.champions = defaultdict(list)
        for row in rows:
            self.scopes[row.scope].append(row)
            self.players[row.context].append(row)
            self.champions[row.champion_role].append(row)
        self.role_by_series = {
            scope: series_means((row.series, row.shares) for row in members)
            for scope, members in self.scopes.items()
        }
        self.role_totals = {
            scope: tuple(sum(column) for column in zip(*values.values()))
            for scope, values in self.role_by_series.items()
        }
        self.role_means = {
            scope: divide(self.role_totals[scope], len(values))
            for scope, values in self.role_by_series.items()
        }
        self.profiles = {}
        self._baselines = {}
        self._fit_champions()

    def role(self, scope, exclude=None):
        series = self.role_by_series.get(scope, {})
        if exclude not in series:
            return self.role_means.get(scope, ZERO)
        if len(series) <= 1:
            return ZERO
        return divide(subtract(self.role_totals[scope], series[exclude]), len(series) - 1)

    def player(self, row, *, leave_series=False):
        exclude = row.series if leave_series else None
        key = row.context, row.champion, exclude
        if key not in self._baselines:
            role = self.role(row.scope, exclude)
            series = series_means(
                (other.series, other.shares)
                for other in self.players.get(row.context, ())
                if other.series != exclude and other.champion != row.champion
            )
            error = subtract(average(series.values()), role)
            self._baselines[key] = add(role, divide(error, 1 + SHRINK / len(series))) if series else role
        return self._baselines[key]

    def _fit_champions(self):
        for key, rows in self.champions.items():
            errors = series_means(
                (row.series, subtract(row.shares, self.player(row, leave_series=True))) for row in rows
            )
            n = len(errors)
            self.profiles[key] = {
                "series": n,
                "maps": len(rows),
                "organizations": len({(row.league, row.team) for row in rows}),
                "lcsSeries": len({row.series for row in rows if row.league == "LCS"}),
                "lcsMaps": sum(row.league == "LCS" for row in rows),
                "leagues": sorted({row.league for row in rows}),
                "raw": average(series_means((row.series, row.shares) for row in rows).values()),
                "centered": average(series_means(
                    (row.series, subtract(row.shares, self.role(row.scope))) for row in rows
                ).values()),
                "controlled": divide(average(errors.values()), 1 + SHRINK / n),
            }

    def supported(self, key):
        profile = self.profiles.get(key)
        return profile is not None and profile["series"] >= MIN_SERIES and profile["organizations"] >= MIN_TEAMS


def kit_distance(left, right):
    a, b = set(TAGS.get(left, ())), set(TAGS.get(right, ()))
    return 1 - len(a & b) / len(a | b) if a | b else 1.0


def neighbors(fit):
    supported = sorted(key for key in fit.profiles if fit.supported(key))
    by_role = {role: list(values) for role, values in groupby(supported, key=lambda key: key[0])}
    output = {}
    for key in supported:
        alternatives = [candidate for candidate in by_role[key[0]] if candidate != key]
        if not alternatives:
            continue
        anchor = fit.profiles[key]["controlled"]
        resource_order = min(
            alternatives,
            key=lambda candidate: (distance(anchor, fit.profiles[candidate]["controlled"]), candidate[1]),
        )
        kit_order = min(alternatives, key=lambda candidate: (kit_distance(key[1], candidate[1]), candidate[1]))
        output[key] = resource_order, kit_order
    return output


def absolute_error(actual, predicted):
    return tuple(abs(value) for value in subtract(actual, predicted))


def evaluate(fit, without_cloud9, donors, holdout):
    tests = {}
    ranks = {}
    for series in holdout:
        rows = series.rows
        for row in rows:
            key = row.champion_role
            if not fit.supported(key):
                continue
            player = fit.player(row)
            test = {
                "role": absolute_error(row.shares, fit.role(row.scope)),
                "player": absolute_error(row.shares, player),
                "champion": absolute_error(row.shares, add(player, fit.profiles[key]["controlled"])),
            }
            if without_cloud9.supported(key):
                test["championWithoutCloud9"] = absolute_error(
                    row.shares, add(player, without_cloud9.profiles[key]["controlled"])
                )
            tests.setdefault(row.series, []).append((row.role, test))
            if key in donors:
                resource, kit = donors[key]
                ranks.setdefault(row.series, []).append((row.role, {
                    "player": test["player"],
                    "resourceNeighbor": absolute_error(
                        row.shares, add(player, fit.profiles[resource]["controlled"])
                    ),
                    "kitNeighbor": absolute_error(
                        row.shares, add(player, fit.profiles[kit]["controlled"])
                    ),
                }))
    return {
        "champion": comparison(tests, ("role", "player", "champion"), "champion", "player"),
        "withoutCloud9": comparison(tests, ("role", "player", "championWithoutCloud9"),
                                    "championWithoutCloud9", "player"),
        "neighbors": comparison(ranks, ("player", "kitNeighbor", "resourceNeighbor"),
                                "resourceNeighbor", "player"),
    }


def comparison(data, methods, contender, baseline):
    groups = {role: defaultdict(list) for role in ("all", *ROLES)}
    for series, entries in data.items():
        for role, errors in entries:
            if all(method in errors for method in methods):
                groups["all"][series].append(errors)
                groups[role][series].append(errors)
    return {
        role: summarize_errors(groups[role], methods, contender, baseline) for role in groups
    }


def summarize_errors(series, methods, contender, baseline):
    means = {
        method: [average(errors[method] for errors in rows) for rows in series.values()]
        for method in methods
    }
    contender_mae = list(map(mean, means[contender]))
    baseline_mae = list(map(mean, means[baseline]))
    delta = [a - b for a, b in zip(contender_mae, baseline_mae)]
    gap_counts = {
        method: sum(mean(errors[method]) - mean(errors[baseline]) >= 1
                    for rows in series.values() for errors in rows)
        for method in methods if method != baseline
    }
    return {
        "series": len(series),
        "rows": sum(map(len, series.values())),
        "mae": {
            method: round(mean(average(values)), 5) if values else None
            for method, values in means.items()
        },
        "maeByDimension": {
            method: round_vector(average(values)) if values else None
            for method, values in means.items()
        },
        "seriesWins": sum(value < -1e-9 for value in delta),
        "seriesLosses": sum(value > 1e-9 for value in delta),
        "seriesTies": sum(abs(value) <= 1e-9 for value in delta),
        "rowFailures": gap_counts,
    }


def improves(report, contender, baselines, minimum):
    def gain(row):
        losses = row["mae"]
        if losses[contender] is None:
            return 0.0
        best = min(losses[method] for method in baselines)
        return (best - losses[contender]) / best if best else 0.0

    overall = report["all"]
    return (
        overall["series"] >= minimum
        and gain(overall) >= 0.03
        and sum(gain(report[role]) > 0 for role in ROLES) >= 3
    )


def profile_dict(fit, without_cloud9, donors, key):
    row = fit.profiles[key]
    public = {
        name: round_vector(value) if isinstance(value, tuple) else value for name, value in row.items()
    }
    public.update(
        supported=fit.supported(key),
        withoutCloud9={
            "series": without_cloud9.profiles.get(key, {}).get("series", 0),
            "organizations": without_cloud9.profiles.get(key, {}).get("organizations", 0),
            "supported": without_cloud9.supported(key),
        },
    )
    if key in donors:
        resource, kit = donors[key]
        public["resourceNeighbor"] = {
            "champion": resource[1],
            "distance": round(distance(row["controlled"], fit.profiles[resource]["controlled"]), 3),
            "kitDistance": round(kit_distance(key[1], resource[1]), 3),
        }
        public["kitNeighbor"] = kit[1]
    return public


def sample(rows):
    early = series_means((row.series, row.shares) for row in rows)
    earned = defaultdict(list)
    for row in rows:
        if row.earned is not None:
            earned[row.series].append(row.earned)
    return {
        "series": len(early),
        "maps": len(rows),
        "early": round_vector(average(early.values())) if early else None,
        "min": round_vector(min(map_values) for map_values in zip(*early.values())) if early else None,
        "max": round_vector(max(map_values) for map_values in zip(*early.values())) if early else None,
        "earnedShare": round(mean(mean(values) for values in earned.values()), 3) if earned else None,
        "earnedSeries": len(earned),
        "patches": sorted({row.patch for row in rows}),
    }


def comparison_gap(fit, keys):
    if any(key not in fit.profiles for key in keys):
        return None
    a, b = (fit.profiles[key] for key in keys)
    return {
        "raw": subtract(a["raw"], b["raw"]),
        "centered": subtract(a["centered"], b["centered"]),
        "controlled": subtract(a["controlled"], b["controlled"]),
    }


def close(gap):
    return gap is not None and all(
        max(map(abs, gap[kind])) <= 1.5 and distance(gap[kind], ZERO) <= 1
        for kind in ("centered", "controlled")
    )


def card(fit, without_cloud9, team, role, player, champions):
    keys = [(role, champion) for champion in champions]
    populations = {}
    for key in keys:
        rows = fit.champions.get(key, ())
        populations[key[1]] = {
            "reference": sample(rows),
            "lcs": sample([row for row in rows if row.league == "LCS"]),
            "playerTeam": sample([
                row for row in rows if row.league == "LCS" and row.team_name == team and row.player == player
            ]),
        }
    player_supported = all(group["playerTeam"]["series"] >= EXACT_MIN for group in populations.values())
    broad_supported = all(fit.supported(key) and without_cloud9.supported(key) for key in keys)
    result = {
        "team": team, "role": role, "player": player, "champions": list(champions),
        "samples": populations, "playerSupported": player_supported, "broadSupported": broad_supported,
    }
    if len(keys) == 2:
        full = comparison_gap(fit, keys)
        excluded = comparison_gap(without_cloud9, keys)
        result["gaps"] = {
            name: {metric: round_vector(values) for metric, values in gap.items()} if gap else None
            for name, gap in (("reference", full), ("withoutCloud9", excluded))
        }
        status = "broad-sample-small"
        if broad_supported:
            status = "resource-gap" if not close(full) or not close(excluded) else "observed-close"
        result["status"] = status
        result["playerComparisonVerified"] = broad_supported and player_supported and close(full) and close(excluded)
    return result


def rows_in_window(series, start, end, league=None):
    return [
        item for item in series
        if item.fixture.in_window(start, end) and (league is None or item.fixture.first.league == league)
    ]


def coverage(series):
    return {
        "series": len(series),
        "maps": sum(len(item.fixture.games) for item in series),
        "completeMaps": sum(len(item.rows) // 10 for item in series),
        "incompleteMaps": sum(item.incomplete_maps for item in series),
    }


def snapshot(series, index):
    cutoff, end = DATES[index:index + 2]
    training = rows_in_window(series, START, cutoff)
    holdout = rows_in_window(series, cutoff, end, league="LCS")
    rows = [row for item in training for row in item.rows]
    fit = ResourceFit(rows)
    without_cloud9 = ResourceFit(row for row in rows if not row.cloud9)
    donors = neighbors(fit)
    return {
        "holdoutEnd": end.date().isoformat(),
        "coverage": {
            "history": coverage(training),
            "holdout": coverage(holdout),
            "byLeague": {
                league: coverage([item for item in training if item.fixture.first.league == league])
                for league in sorted(LEAGUES)
            },
        },
        "profiles": {
            role: {key[1]: profile_dict(fit, without_cloud9, donors, key)
                   for key in sorted(fit.profiles) if key[0] == role}
            for role in ROLES
        },
        "cards": {
            name: card(fit, without_cloud9, team, role, player, champions)
            for name, team, role, player, champions in CARDS[index]
        },
        "validation": evaluate(fit, without_cloud9, donors, holdout),
    }


def build(directory):
    provenance = source_provenance(directory)
    provenance.update(
        protocol_sha256=file_sha256(PROTOCOL),
        adaptation="MĒTIS validates series and computes aggregated resource shares and model errors.",
    )
    series, invalid = read_series(directory)
    snapshots = {cutoff.date().isoformat(): snapshot(series, i) for i, cutoff in enumerate(DATES[:-1])}
    def passes(study, contender, baselines):
        return all(
            improves(data["validation"][study], contender, baselines, limit)
            for data, limit in zip(snapshots.values(), (40, 10))
        )

    return {
        "dimensions": [{"id": name, "label": label} for name, label in zip(METRICS, LABELS)],
        "unit": "percentage points of own team's resource",
        "snapshots": snapshots,
        "invalidSeries": invalid,
        "gate": {
            "referenceSeries": MIN_SERIES,
            "referenceOrganizations": MIN_TEAMS,
            "playerTeamSeries": EXACT_MIN,
            "championPredictive": passes("champion", "champion", ("role", "player")),
            "neighborPredictive": passes("neighbors", "resourceNeighbor", ("player", "kitNeighbor")),
        },
        "provenance": provenance,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshots", type=Path)
    parser.add_argument("--timing", action="store_true")
    args = parser.parse_args(argv)
    start = perf_counter()
    try:
        result = build(args.snapshots)
    except (ValueError, OSError) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(result, ensure_ascii=False, separators=(",", ":"), sort_keys=True))
    if args.timing:
        print(f"Resource study completed in {perf_counter() - start:.2f} s.", file=sys.stderr)


if __name__ == "__main__":
    main()
