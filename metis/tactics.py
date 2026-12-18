"""Reproduce the frozen ChainCC first-dragon proxy benchmark without dependencies."""

import argparse
from collections import Counter, defaultdict
import csv
from dataclasses import dataclass
from datetime import date, timedelta
import gzip
import hashlib
import json
import math
from pathlib import Path
import random
import re
import sys

from .catalog import TAGS
from .search import evaluate, features

LEAGUES = ("LCK", "LPL", "LEC")
START, FIT, HOLDOUT, END = (date(2026, month, 1) for month in (1, 3, 7, 12))
ONE_DAY = timedelta(days=1)
MARGIN = 0.005
LOCKS = {
    "docs/TACTIC_PROTOCOL.md": "820ae1bd4e98b0a5525c193ebd344dcf644214e35bc0bf665e4815d7a9d70cb2",
    "metis/catalog.py": "354fcb9ef27e96e67b6631155b1a957957e6f5ebafea5882daa7128f0faee549",
    "metis/search.py": "6394a1c9f325c1be9e94a3781d3d458ff61f68ee155f73ba7dad2f06eaece5df",
}
ATTRIBUTION = dict(
    name="ChainCC. League of Legends esports match dataset.", accessed="2026-12-17",
    url="https://chaincc.lol/free/data", methodology="https://chaincc.lol/about/methodology",
    license="CC BY 4.0", licenseUrl="https://creativecommons.org/licenses/by/4.0/",
    changes="MĒTIS paired team rows, filtered the cohort and computed aggregate first-dragon proxy metrics.",
)
LABEL = "First dragon proxy"


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def normal(value):
    return re.sub(r"[^a-z0-9]", "", (value or "").casefold())


CHAMPION_KEYS = {normal(name): name for name in TAGS}
if len(CHAMPION_KEYS) != len(TAGS):
    raise ValueError("Champion name normalization is ambiguous")


def column_names(fields):
    lookup = {normal(field): field for field in fields}
    if len(lookup) != len(fields):
        raise ValueError("Duplicate field names")
    choices = {
        "id": ("game_id", "gameid"), "league": ("league",), "date": ("date", "game_date"),
        "side": ("side",), "team": ("team_name", "teamname", "team"),
        "first": ("first_dragon", "firstdragon"), "dragons": ("dragons",),
        "complete": ("data_completeness", "datacompleteness"),
        "series": ("series_id", "seriesid"), "number": ("game_number", "gamenumber", "game"),
        **{f"pick{i}": (f"pick{i}", f"champion{i}") for i in range(1, 6)},
    }
    columns = {key: next((lookup[normal(alias)] for alias in aliases if normal(alias) in lookup), None)
               for key, aliases in choices.items()}
    mandatory = set(columns) - {"dragons", "complete", "series", "number"}
    missing = sorted(key for key in mandatory if columns[key] is None)
    if missing:
        raise ValueError("Missing required dataset columns: " + ", ".join(missing))
    return columns


def binary(value):
    value = (value or "").strip().lower()
    if value in ("true", "1", "1.0"):
        return 1
    if value in ("false", "0", "0.0"):
        return 0
    return None


def whole(value):
    text = (value or "").strip()
    if not re.fullmatch(r"\d+(\.0+)?", text):
        return None
    return int(text.split(".")[0])


def river_difference(blue, red):
    blue_tags, red_tags = features(blue, TAGS), features(red, TAGS)
    return sum(evaluate("river", blue_tags, red_tags)) - sum(evaluate("river", red_tags, blue_tags))


def period(day):
    return "warmup" if day < FIT else "fit" if day < HOLDOUT else "holdout"


@dataclass(frozen=True)
class Game:
    league: str
    day: date
    blue: str
    red: str
    reported_series: str
    number: int | None
    outcome: int | None
    outcome_issue: str | None
    score: int | None
    draft_issue: str | None

    @property
    def pair(self):
        return tuple(sorted((self.blue, self.red)))


@dataclass(frozen=True)
class Series:
    league: str
    games: tuple[Game, ...]

    @property
    def start(self):
        return self.games[0].day

    @property
    def end(self):
        return self.games[-1].day


def paired(rows, columns):
    """Keep identifiable game metadata even if its outcome or picks are unusable."""
    def pair_field(key):
        return tuple((row.get(columns[key]) or "").strip() for row in rows)

    if len(rows) != 2 or set(side.lower() for side in pair_field("side")) != {"blue", "red"}:
        raise ValueError("invalidRowsOrSides")
    rows = sorted(rows, key=lambda row: row[columns["side"]].strip().casefold())
    leagues = pair_field("league")
    teams = pair_field("team")
    try:
        dates = tuple(date.fromisoformat(value[:10]) for value in pair_field("date"))
    except ValueError as exc:
        raise ValueError("invalidDate") from exc
    if (leagues[0] != leagues[1] or dates[0] != dates[1] or len(set(teams)) != 2
            or not all(teams)):
        raise ValueError("inconsistentMetadata")
    reported, number = pair_field("series"), tuple(map(whole, pair_field("number")))
    if columns["series"] and (not reported[0] or reported[0] != reported[1]):
        raise ValueError("invalidSeriesIdentifier")
    if columns["number"] and (not number[0] or number[0] != number[1]):
        raise ValueError("invalidGameNumber")

    target = tuple(map(binary, pair_field("first")))
    dragons = tuple(map(whole, pair_field("dragons")))
    outcome_issue = None
    if columns["complete"] and any(label.casefold() != "complete" for label in pair_field("complete")):
        outcome_issue = "incomplete"
    elif set(target) != {0, 1}:
        outcome_issue = "invalidFirstDragon"
    elif columns["dragons"] and (None in dragons or not dragons[target.index(1)]):
        outcome_issue = "invalidDragonTotals"

    picks = tuple(zip(*(pair_field(f"pick{i}") for i in range(1, 6))))
    known = [tuple(CHAMPION_KEYS.get(normal(pick)) for pick in team) for team in picks]
    draft_issue = None
    if not all(picks[0] + picks[1]):
        draft_issue = "missingPick"
    elif None in known[0] + known[1]:
        draft_issue = "unknownChampion"
    elif len(set(known[0] + known[1])) != 10:
        draft_issue = "duplicatePick"
    score = None if draft_issue else river_difference(*known)
    return Game(leagues[0], dates[0], *teams, reported[0], number[0],
                None if outcome_issue else target[0], outcome_issue, score, draft_issue)


def series_groups(games, explicit, numbered):
    """Group before dropping unavailable outcomes or champions."""
    groups = defaultdict(list)
    for match in games:
        groups[match.league, match.reported_series if explicit else match.pair].append(match)
    for matches in groups.values():
        matches.sort(key=lambda match: (match.day, match.number or 0))
        batch = []
        for match in matches:
            if not explicit and batch and match.day > batch[-1].day + ONE_DAY:
                yield verify_group(batch, numbered)
                batch = []
            batch.append(match)
        yield verify_group(batch, numbered)


def verify_group(games, numbered):
    series = Series(games[0].league, tuple(games))
    if len(games) > 5 or series.end - series.start > ONE_DAY or len({g.pair for g in games}) != 1:
        return series, "invalidSeries"
    if period(series.start) != period(series.end) or not START <= series.start <= series.end < END:
        return series, "crossesBoundary"
    if numbered and sorted(g.number for g in games) != list(range(1, len(games) + 1)):
        return series, "invalidSeriesGameNumbers"
    return series, None


def read_games(path):
    indexed = defaultdict(list)
    issues = Counter()
    with gzip.open(path, "rt", newline="", encoding="utf-8-sig") as source:
        reader = csv.DictReader(source)
        columns = column_names(reader.fieldnames or [])
        in_cohort = set()
        for row in reader:
            game_id = (row.get(columns["id"]) or "").strip()
            if not game_id:
                if row.get(columns["league"]) in LEAGUES:
                    issues["missingIdRows"] += 1
                continue
            indexed[game_id].append(row)
            if (row.get(columns["league"]) in LEAGUES
                    and (row.get(columns["date"]) or "")[:4] == "2026"):
                in_cohort.add(game_id)
    games = []
    for game_id in sorted(in_cohort):
        try:
            match = paired(indexed[game_id], columns)
        except ValueError as exc:
            issues[str(exc)] += 1
        else:
            if START <= match.day < END:
                games.append(match)
    explicit = columns["series"] is not None
    valid = []
    excluded_by_period = defaultdict(Counter)
    for series, issue in series_groups(games, explicit, columns["number"] is not None):
        if issue:
            issues[issue] += len(series.games)
        else:
            valid.append(series)
            for game in series.games:
                for reason in (game.outcome_issue, game.draft_issue):
                    if reason:
                        excluded_by_period[period(series.start)][reason] += 1
    return valid, ("reported series" if explicit else "league, unordered opponent pair and adjacent calendar dates"), issues, excluded_by_period, columns


@dataclass(frozen=True)
class Row:
    series: str
    league: str
    day: date
    prior: float
    score: int
    outcome: int


def build_rows(series_groups):
    history = Counter()
    wins = Counter()
    staged = sorted((series for series in series_groups if series.end < HOLDOUT), key=lambda s: s.end)
    history_index = 0
    stages = defaultdict(list)
    for index, series in enumerate(sorted(series_groups, key=lambda s: s.start)):
        stage = period(series.start)
        cutoff = min(series.start, HOLDOUT)
        while history_index < len(staged) and staged[history_index].end + ONE_DAY < cutoff:
            prior_series = staged[history_index]
            for game in prior_series.games:
                if game.outcome is not None:
                    for team, target in ((game.blue, game.outcome), (game.red, 1 - game.outcome)):
                        key = game.league, team
                        history[key] += 1
                        wins[key] += target
            history_index += 1
        def team_rate(team):
            key = series.league, team
            return (wins[key] + 5) / (history[key] + 10)

        for game in series.games:
            if game.outcome is not None and game.score is not None:
                stages[stage].append(Row(str(index), game.league, series.start,
                                         team_rate(game.blue) - team_rate(game.red), game.score, game.outcome))
    return stages


def sigmoid(logit):
    if logit < 0:
        exp = math.exp(logit)
        return exp / (1 + exp)
    return 1 / (1 + math.exp(-logit))


def log_loss(logit, outcome):
    signed = logit * (1 - 2 * outcome)
    return max(0.0, signed) + math.log1p(math.exp(-abs(signed)))


def dot(left, right):
    return sum(a * b for a, b in zip(left, right))


def solve_linear(matrix, vector):
    augmented = [list(row) + [value] for row, value in zip(matrix, vector)]
    for i in range(len(vector)):
        pivot = max(range(i, len(vector)), key=lambda j: abs(augmented[j][i]))
        augmented[i], augmented[pivot] = augmented[pivot], augmented[i]
        divisor = augmented[i][i]
        if not divisor:
            raise ValueError("Singular logistic Hessian")
        augmented[i] = [item / divisor for item in augmented[i]]
        for j in range(len(vector)):
            if i != j:
                scale = augmented[j][i]
                augmented[j] = [a - scale * b for a, b in zip(augmented[j], augmented[i])]
    return [row[-1] for row in augmented]


def predictors(row, checks):
    return (1.0, row.prior, row.score) if checks else (1.0, row.prior)


def fit(rows, checks):
    data = [(predictors(row, checks), row.outcome) for row in rows]
    coefficients = [0.0] * (3 if checks else 2)
    penalty = [0, *([1] * (len(coefficients) - 1))]

    def cost(betas):
        return sum(log_loss(dot(x, betas), y) for x, y in data) + sum(b*b*p/2 for b, p in zip(betas, penalty))

    for _ in range(100):
        probabilities = [(x, y, sigmoid(dot(x, coefficients))) for x, y in data]
        gradient = [p*b + sum(x[i]*(hat-y) for x, y, hat in probabilities)
                    for i, (b, p) in enumerate(zip(coefficients, penalty))]
        if max(map(abs, gradient)) < 1e-7:
            return coefficients
        hessian = [[(penalty[i] if i == j else 0) +
                    sum(x[i]*x[j]*hat*(1-hat) for x, _, hat in probabilities)
                    for j in range(len(coefficients))] for i in range(len(coefficients))]
        step = solve_linear(hessian, gradient)
        current = cost(coefficients)
        scale = 1.0
        for _ in range(30):
            proposed = [b - scale*s for b, s in zip(coefficients, step)]
            if cost(proposed) <= current + 1e-12:
                coefficients = proposed
                break
            scale /= 2
        else:
            break
    raise ValueError("Logistic fit did not converge")


def sample(rows):
    blue = sum(row.outcome for row in rows)
    return dict(games=len(rows), series=len({row.series for row in rows}), blue=blue,
                red=len(rows)-blue, ties=sum(row.score == 0 for row in rows))


def support(count):
    return (count["games"] >= 100 and count["series"] >= 30 and min(count["blue"], count["red"]) >= 20
            and count["games"] - count["ties"] >= 30)


def scored(rows, fit_rows):
    baseline, expanded = (fit(fit_rows, checks) for checks in (False, True))
    side_only_logit = math.log((1 + sum(row.outcome for row in fit_rows)) /
                              (1 + sum(1-row.outcome for row in fit_rows)))
    logits = {
        "coin": [0.0] * len(rows),
        "side": [side_only_logit] * len(rows),
        "historySide": [dot(predictors(row, False), baseline) for row in rows],
        "checksHistorySide": [dot(predictors(row, True), expanded) for row in rows],
    }
    losses = {}
    paired_losses = {}
    for name, values in logits.items():
        paired_losses[name] = [log_loss(value, row.outcome) for value, row in zip(values, rows)]
        losses[name] = dict(log=sum(paired_losses[name]) / len(rows),
                            brier=sum((sigmoid(value)-row.outcome)**2 for value, row in zip(values, rows))/len(rows))
    deltas = [base - full for base, full in zip(paired_losses["historySide"], paired_losses["checksHistorySide"])]
    return losses, deltas, expanded[-1]


def percentile(ordered, fraction):
    position = (len(ordered) - 1) * fraction
    lo, hi = math.floor(position), math.ceil(position)
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (position - lo)


def bootstrap(rows, deltas, weekly=False, draws=10_000):
    cluster = defaultdict(list)
    for row, delta in zip(rows, deltas):
        key = row.day.isocalendar()[:2] if weekly else row.series
        cluster[row.league, key].append(delta)
    strata = defaultdict(list)
    for (league, key), entries in sorted(cluster.items()):
        strata[league].append((sum(entries), len(entries)))
    rng = random.Random(20261217)
    results = []
    for _ in range(draws):
        loss_gain = count = 0
        for groups in strata.values():
            for delta, games in rng.choices(groups, k=len(groups)):
                loss_gain += delta
                count += games
        results.append(loss_gain / count)
    results.sort()
    return [percentile(results, fraction) for fraction in (0.025, 0.975)], len(cluster)


def sensitivity(rows, deltas, primary):
    paired = list(zip(rows, deltas))
    all_series = defaultdict(list)
    for row, value in paired:
        all_series[row.series].append(value)
    equally_weighted = sum(sum(games) / len(games) for games in all_series.values()) / len(all_series)
    nonties = [value for row, value in paired if row.score != 0]
    per_league = {}
    for league in LEAGUES:
        league_pairs = [(row, value) for row, value in paired if row.league == league]
        league_games = [row for row, _ in league_pairs]
        counts = sample(league_games)
        counts["gain"] = sum(value for _, value in league_pairs) / len(league_pairs) if league_pairs else None
        per_league[league] = counts
    interval, week_count = bootstrap(rows, deltas, weekly=True)
    comparisons = dict(equalSeries=dict(gain=equally_weighted, games=len(rows), series=len(all_series)),
                       nonTies=dict(gain=sum(nonties)/len(nonties), games=len(nonties),
                                    series=len({r.series for r in rows if r.score})),
                       byLeague=per_league, weekBlocks=dict(interval=interval, blocks=week_count))
    estimates = {"equal series": equally_weighted, "non-ties": comparisons["nonTies"]["gain"],
                 **{league: stats["gain"] for league, stats in per_league.items()}}
    comparisons["oppositeSign"] = [name for name, value in estimates.items() if value is not None and primary*value < 0]
    return comparisons


def run(path):
    root = Path(__file__).resolve().parents[1]
    for relative, expected in LOCKS.items():
        if digest(root / relative) != expected:
            raise ValueError(f"Frozen protocol or implementation changed: {relative}")
    result = dict(method="chaincc-first-dragon-v1", label=LABEL, attribution=ATTRIBUTION,
                  hashes={"source": digest(path), **LOCKS})
    series, grouping, issues, reasons, columns = read_games(path)
    stages = build_rows(series)
    result.update(grouping=grouping, excluded=issues, unusableByPeriod=reasons,
                  sample={stage: sample(stages[stage]) for stage in ("warmup", "fit", "holdout")},
                  coverage={stage: {league: sample([r for r in stages[stage] if r.league == league])
                                    for league in LEAGUES} for stage in ("warmup", "fit", "holdout")},
                  validationFields={k: columns[k] for k in ("first", "dragons", "complete", "series", "number")})
    if not all(support(result["sample"][stage]) for stage in ("fit", "holdout")):
        return dict(result, status="insufficient", decision="Minimum usable sample was not met")

    fit_rows = stages["fit"]
    holdout = stages["holdout"]
    losses, deltas, coefficient = scored(holdout, fit_rows)
    gain = sum(deltas) / len(deltas)
    interval, _ = bootstrap(holdout, deltas)
    if interval[0] > MARGIN and coefficient > 0:
        decision = "supports_proxy"
    elif interval[1] < MARGIN:
        decision = "below_useful_margin"
    else:
        decision = "inconclusive"
    agree = sum(row.score*(2*row.outcome-1) > 0 for row in holdout)
    nonties = sum(row.score != 0 for row in holdout)
    return dict(result, status="evaluated", decision=decision, losses=losses,
                primary=dict(gain=gain, interval=interval, margin=MARGIN, coefficient=coefficient),
                observed=dict(agree=agree, disagree=nonties-agree, ties=len(holdout)-nonties),
                sensitivities=sensitivity(holdout, deltas, gain))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("teams_gzip", type=Path, help="Local copy of the ChainCC 2026 team file")
    parser.add_argument("--expected-sha256", help="Require this exact compressed source digest")
    parser.add_argument("--output", type=Path, help="Write aggregate JSON to this path instead of stdout")
    args = parser.parse_args(argv)
    try:
        if args.expected_sha256 and digest(args.teams_gzip) != args.expected_sha256:
            raise ValueError("ChainCC source digest differs from the requested snapshot")
        result = run(args.teams_gzip)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Benchmark unavailable. {exc}\n")
    content = json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if args.output:
        args.output.write_text(content, encoding="utf-8")
    else:
        sys.stdout.write(content)


if __name__ == "__main__":
    main()
