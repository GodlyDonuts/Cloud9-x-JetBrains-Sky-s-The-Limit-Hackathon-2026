"""Reproduce a frozen, public 2025 role-transfer study using local ChainCC files."""

from __future__ import annotations

import argparse
import csv
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
import gzip
import hashlib
import json
from math import sqrt
from pathlib import Path
import sys
from time import perf_counter

SOURCE = ("LCK", "LPL")
TARGET = ("LTA N", "LEC")
LEAGUES = frozenset(SOURCE + TARGET)
ROLES = ("bot", "jng", "mid", "sup", "top")
SIDES = ("Blue", "Red")
WINDOWS = (
    ("Spring", datetime(2025, 4, 15), datetime(2025, 5, 30)),
    ("Early summer", datetime(2025, 5, 30), datetime(2025, 7, 14)),
    ("Late summer", datetime(2025, 7, 25), datetime(2025, 9, 8)),
)
HISTORY_START = datetime(2025, 1, 1)
EMBARGO = timedelta(hours=6)
RECENT = timedelta(days=56)
SLOTS = 3
MIN_OPPORTUNITIES = 6
METHODS = ("recent_regional", "season_regional", "local_priority", "no_checks")
BASELINES = METHODS[1:3]
STATUSES = ("hit", "false_alarm", "miss", "correct_rejection", "unresolved")
ATTRIBUTION = (
    "ChainCC. League of Legends esports match dataset (2025; accessed 2026-12-17)."
)
SOURCE_PAGE = "https://chaincc.lol/free/data"
LICENSE_URL = "https://creativecommons.org/licenses/by/4.0/"
FILES = {
    "players": (
        "chaincc-players-2025.csv.gz",
        "a6ef1a84215997b505c39b7320aa489c71aef7f8ddd4078ed40c66715b516622",
    ),
    "teams": (
        "chaincc-teams-2025.csv.gz",
        "ec80756f4626510869ae0b7970ddb1812f1e9d7d8d37ab29685a2ce3a118094e",
    ),
}
PROTOCOL = Path(__file__).resolve().parents[1] / "docs" / "FLEX_PROTOCOL.md"


@dataclass(frozen=True)
class Fixture:
    game_id: str
    league: str
    split: str
    date: datetime
    patch: str
    number: int
    pair: tuple[str, str]
    teams: tuple[tuple[str, str], ...]
    valid: bool


@dataclass(frozen=True)
class Series:
    games: tuple[Fixture, ...]

    @property
    def first(self) -> Fixture:
        return self.games[0]

    def in_window(self, start: datetime, end: datetime) -> bool:
        return start <= self.first.date and self.games[-1].date + EMBARGO <= end


@dataclass(frozen=True)
class Pick:
    champion: str
    role: str
    team: str


@dataclass(frozen=True)
class Draft:
    fixture: Fixture
    picks: tuple[Pick, ...]
    bans: frozenset[str]
    lineups: dict[str, tuple[str, ...]]


@dataclass(frozen=True)
class Observation:
    games: tuple[Draft, ...]

    @property
    def first(self) -> Draft:
        return self.games[0]


def csv_rows(path: Path):
    with gzip.open(path, "rt", encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream)


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def object_sha256(value) -> str:
    encoded = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def source_manifest(directory: Path) -> dict:
    sources = {}
    for kind, (filename, expected) in FILES.items():
        actual = file_sha256(directory / filename)
        if actual != expected:
            raise ValueError(
                f"Snapshot checksum mismatch for {filename}. Expected {expected}."
            )
        sources[kind] = {
            "filename": filename,
            "sha256": actual,
            "url": f"https://chaincc.lol/data/{filename}",
        }
    return {
        "attribution": ATTRIBUTION,
        "page": SOURCE_PAGE,
        "license": "CC BY 4.0",
        "license_url": LICENSE_URL,
        "adaptation": "MĒTIS reconstructs series and publishes filtered aggregate counts.",
        "files": sources,
        "protocol_sha256": file_sha256(PROTOCOL),
    }


def read_fixtures(path: Path) -> list[Fixture]:
    rows_by_game = defaultdict(list)
    for row in csv_rows(path):
        if row["league"] not in LEAGUES:
            continue
        # Keep the series index independent of champion columns.
        fields = (
            "game_id",
            "date",
            "year",
            "league",
            "split",
            "patch",
            "game_number",
            "side",
            "team_name",
            "team_id",
            "opponent_team_name",
        )
        rows_by_game[row["game_id"]].append({field: row[field] for field in fields})

    fixtures = []
    for game_id, rows in rows_by_game.items():
        group_keys = {
            (
                row["league"],
                datetime.fromisoformat(row["date"]),
                tuple(sorted((row["team_name"], row["opponent_team_name"]))),
            )
            for row in rows
        }
        if not game_id or len(group_keys) != 1:
            raise ValueError("A domestic game has no unambiguous fixture identity.")
        ((league, date, names),) = group_keys
        if not all(names) or names[0] == names[1]:
            raise ValueError("A domestic game has no distinct fixture opponents.")
        first = rows[0]
        number = int(first["game_number"]) if first["game_number"].isdigit() else 0
        teams = tuple(sorted((row["team_name"], row["team_id"]) for row in rows))
        valid = (
            len(rows) == 2
            and {row["side"] for row in rows} == set(SIDES)
            and tuple(name for name, _ in teams) == names
            and len({team_id for _, team_id in teams}) == 2
            and all(team_id for _, team_id in teams)
            and number > 0
            and bool(first["patch"])
            and all(row["year"] == "2025" for row in rows)
            and all(
                row[key] == first[key]
                for row in rows
                for key in ("split", "patch", "game_number")
            )
        )
        fixtures.append(
            Fixture(
                game_id,
                league,
                first["split"],
                date,
                first["patch"],
                number,
                names,
                teams,
                valid,
            )
        )
    return fixtures


def group_series(fixtures: list[Fixture]) -> tuple[list[Series], list[Series]]:
    by_pair = defaultdict(list)
    for fixture in fixtures:
        by_pair[(fixture.league, fixture.pair)].append(fixture)
    valid = []
    rejected = []

    def classify(games: list[Fixture]) -> None:
        first = games[0]
        complete = (
            [game.number for game in games] == list(range(1, len(games) + 1))
            and games[-1].date - first.date <= timedelta(hours=8)
            and all(a.date < b.date for a, b in zip(games, games[1:]))
            and all(
                game.valid
                and (game.split, game.patch, game.teams)
                == (first.split, first.patch, first.teams)
                for game in games
            )
        )
        (valid if complete else rejected).append(Series(tuple(games)))

    for fixtures_for_pair in by_pair.values():
        group = []
        for fixture in sorted(fixtures_for_pair, key=lambda game: game.date):
            if group and fixture.date - group[-1].date > EMBARGO:
                classify(group)
                group = []
            group.append(fixture)
        classify(group)
    for series in (valid, rejected):
        series.sort(key=lambda row: (row.first.date, row.first.game_id))
    return valid, rejected


def validate_draft(
    fixture: Fixture, team_rows: list[dict], player_rows: list[dict]
) -> Draft | None:
    if len(team_rows) != 2 or len(player_rows) != 10:
        return None
    teams = {row["side"]: row for row in team_rows}
    if set(teams) != set(SIDES):
        return None
    picks = []
    bans = []
    lineups = {}
    for side, team in teams.items():
        players = [row for row in player_rows if row["side"] == side]
        if sorted(row["position"] for row in players) != list(ROLES):
            return None
        if not all(
            row["playername"].strip()
            and row["champion"].strip()
            and all(
                row[key] == team[key]
                for key in (
                    "team_name",
                    "opponent_team_name",
                    "date",
                    "patch",
                    "league",
                    "year",
                    "split",
                )
            )
            for row in players
        ):
            return None
        champions = {row["champion"] for row in players}
        if champions != {team[f"pick{i}"] for i in range(1, 6)}:
            return None
        team_id = team["team_id"]
        lineups[team_id] = tuple(
            row["playername"].strip().casefold()
            for row in sorted(players, key=lambda row: row["position"])
        )
        picks.extend(Pick(row["champion"], row["position"], team_id) for row in players)
        bans.extend(team[f"ban{i}"] for i in range(1, 6) if team[f"ban{i}"])
    picked = {pick.champion for pick in picks}
    if len(picked) != 10 or len(set(bans)) != len(bans) or picked.intersection(bans):
        return None
    return Draft(fixture, tuple(picks), frozenset(bans), lineups)


def read_observations(
    teams: Path, players: Path, series: list[Series]
) -> tuple[list[Observation], Counter]:
    game_ids = {game.game_id for row in series for game in row.games}
    team_rows = defaultdict(list)
    player_rows = defaultdict(list)
    for row in csv_rows(teams):
        if row["game_id"] in game_ids:
            team_rows[row["game_id"]].append(row)
    for row in csv_rows(players):
        if row["game_id"] in game_ids:
            player_rows[row["game_id"]].append(row)
    results = []
    rejected = Counter()
    for row in series:
        drafts = []
        for fixture in row.games:
            draft = validate_draft(
                fixture, team_rows[fixture.game_id], player_rows[fixture.game_id]
            )
            if draft is None:
                rejected[row.first.league] += 1
                break
            drafts.append(draft)
        else:
            results.append(Observation(tuple(drafts)))
    return results, rejected


def patch_counts(drafts: list[Draft]) -> dict[str, int]:
    return dict(sorted(Counter(draft.fixture.patch for draft in drafts).items()))


@dataclass(frozen=True)
class Candidate:
    champion: str
    anchor: str
    role: str
    anchor_series: int
    anchor_teams: int
    prior_opportunities: int
    local_presence: int
    season_series: int
    season_teams: int
    recent_series: int
    recent_teams: int
    recent_leagues: dict[str, int]
    recent_patches: dict[str, int]

    @property
    def key(self) -> tuple[str, str]:
        return self.champion, self.role

    @property
    def eligible(self) -> bool:
        return self.prior_opportunities >= MIN_OPPORTUNITIES and self.season_series > 0


def prior_role_usage(history: list[Observation]) -> set[tuple[str, str]]:
    return {
        (pick.champion, pick.role)
        for series in history
        for game in series.games
        for pick in game.picks
    }


def candidates_at(
    history: list[Observation], target: str, cutoff: datetime
) -> list[Candidate]:
    local = [row for row in history if row.first.fixture.league == target]
    local_openings = [row.first for row in local]
    local_recent = [
        draft for draft in local_openings if draft.fixture.date >= cutoff - RECENT
    ]
    east = [row.first for row in history if row.first.fixture.league in SOURCE]
    seen = prior_role_usage(local)
    local_picks = defaultdict(Counter)
    local_teams = defaultdict(set)
    source_uses = defaultdict(list)
    for draft in local_openings:
        for pick in draft.picks:
            local_picks[pick.champion][pick.role] += 1
            local_teams[(pick.champion, pick.role)].add(pick.team)
    for draft in east:
        for pick in draft.picks:
            source_uses[(pick.champion, pick.role)].append((draft, pick))

    result = []
    for champion, role_counts in sorted(
        local_picks.items(), key=lambda item: item[0].casefold()
    ):
        anchor, count = role_counts.most_common(1)[0]
        teams = local_teams[(champion, anchor)]
        if count < 5 or len(teams) < 2 or 5 * count < 4 * role_counts.total():
            continue
        opportunities = sum(champion not in draft.bans for draft in local_openings)
        presence = sum(
            champion in draft.bans
            or any(pick.champion == champion for pick in draft.picks)
            for draft in local_recent
        )
        for role in ROLES:
            if (champion, role) in seen:
                continue
            season = source_uses[(champion, role)]
            recent = [
                (draft, pick)
                for draft, pick in season
                if draft.fixture.date >= cutoff - RECENT
            ]
            result.append(
                Candidate(
                    champion,
                    anchor,
                    role,
                    count,
                    len(teams),
                    opportunities,
                    presence,
                    len(season),
                    len({pick.team for _, pick in season}),
                    len(recent),
                    len({pick.team for _, pick in recent}),
                    dict(
                        sorted(
                            Counter(draft.fixture.league for draft, _ in recent).items()
                        )
                    ),
                    patch_counts([draft for draft, _ in recent]),
                )
            )
    return result


def nominate(candidates: list[Candidate]) -> dict[str, list[Candidate]]:
    eligible = [row for row in candidates if row.eligible]
    ranked = {"no_checks": []}
    scores = {
        "recent_regional": lambda row: (
            -row.recent_series,
            -row.recent_teams,
            -row.season_series,
        ),
        "season_regional": lambda row: (-row.season_series, -row.season_teams),
        "local_priority": lambda row: (
            -row.local_presence,
            -row.season_series,
            -row.season_teams,
        ),
    }
    for method, score in scores.items():
        pool = eligible
        if method == "recent_regional":
            pool = [row for row in eligible if row.recent_series >= 2]
        selected = []
        used_champions = set()
        for candidate in sorted(
            pool,
            key=lambda row: (*score(row), row.champion.casefold(), row.role.casefold()),
        ):
            if candidate.champion in used_champions:
                continue
            selected.append(candidate)
            used_champions.add(candidate.champion)
            if len(selected) == SLOTS:
                break
        ranked[method] = selected
    return ranked


def interval(picks: int, available: int) -> list[float] | None:
    if not available:
        return None
    p = picks / available
    z = 1.959963984540054
    factor = 1 + z * z / available
    center = (p + z * z / (2 * available)) / factor
    margin = z * sqrt(p * (1 - p) / available + z * z / (4 * available**2)) / factor
    return [round(max(0, center - margin), 4), round(min(1, center + margin), 4)]


def score_case(
    candidate: Candidate,
    openings: list[Draft],
    prior_lineups: set[tuple[str, tuple[str, ...]]],
) -> dict:
    available = [draft for draft in openings if candidate.champion not in draft.bans]
    used = []
    for draft in available:
        used.extend(
            (draft, pick)
            for pick in draft.picks
            if (pick.champion, pick.role) == candidate.key
        )
    opportunities = patch_counts(available)
    adoptions = patch_counts([draft for draft, _ in used])
    same_patch = candidate.recent_patches.keys()
    return {
        "opportunities": len(available),
        "picks": len(used),
        "organizations": len({pick.team for _, pick in used}),
        "prior_lineup_picks": sum(
            (pick.team, draft.lineups[pick.team]) in prior_lineups
            for draft, pick in used
        ),
        "first_date": used[0][0].fixture.date.date().isoformat() if used else None,
        "interval95": interval(len(used), len(available)),
        "patches": {
            patch: {"opportunities": number, "picks": adoptions.get(patch, 0)}
            for patch, number in opportunities.items()
        },
        "same_patch_opportunities": sum(
            opportunities.get(patch, 0) for patch in same_patch
        ),
        "same_patch_picks": sum(adoptions.get(patch, 0) for patch in same_patch),
    }


def status(queued: bool, observed: dict) -> str:
    if observed["opportunities"] < MIN_OPPORTUNITIES:
        return "unresolved"
    if observed["picks"] >= 2:
        return "hit" if queued else "miss"
    return "false_alarm" if queued else "correct_rejection"


def freeze_block(history: list[Observation], target: str, cutoff: datetime) -> dict:
    candidates = candidates_at(history, target, cutoff)
    ranked = nominate(candidates)
    payload = {
        "candidate_sha256": object_sha256([row.__dict__ for row in candidates]),
        "universe": len(candidates),
        "supported": sum(row.eligible for row in candidates),
        "recent_supported": sum(
            row.eligible and row.recent_series >= 2 for row in candidates
        ),
        "queues": {
            method: [list(row.key) for row in ranked[method]] for method in METHODS
        },
    }
    return {"candidates": candidates, "ranked": ranked, "manifest": payload}


def evaluate_block(
    frozen: dict, history: list[Observation], later: list[Observation], target: str
) -> tuple[dict, list[dict]]:
    local = [row for row in history if row.first.fixture.league == target]
    openings = [row.first for row in later if row.first.fixture.league == target]
    prior_lineups = {
        (team, assignments)
        for row in local
        for game in row.games
        for team, assignments in game.lineups.items()
    }
    prior_roles = prior_role_usage(local)
    prior_champions = {champion for champion, _ in prior_roles}
    universe = {candidate.key for candidate in frozen["candidates"]}
    adopted = Counter(
        (pick.champion, pick.role)
        for draft in openings
        for pick in draft.picks
        if pick.champion in prior_champions
        and (pick.champion, pick.role) not in prior_roles
    )
    rankings = {
        method: {
            row.key: index + 1 for index, row in enumerate(frozen["ranked"][method])
        }
        for method in METHODS
    }
    totals = {
        method: Counter(
            {
                **dict.fromkeys(STATUSES, 0),
                "queued": len(rankings[method]),
                "blank": SLOTS - len(rankings[method]),
                "queued_unresolved": 0,
            }
        )
        for method in METHODS
    }
    examples = []
    for candidate in frozen["candidates"]:
        result = score_case(candidate, openings, prior_lineups)
        ranks = {}
        for method in METHODS:
            rank = rankings[method].get(candidate.key)
            label = status(rank is not None, result)
            totals[method][label] += 1
            if rank is not None:
                ranks[method] = rank
                totals[method]["queued_unresolved"] += label == "unresolved"
        examples.append(
            {
                **candidate.__dict__,
                "target": target,
                "ranks": ranks,
                "status": status("recent_regional" in ranks, result),
                "holdout": result,
            }
        )

    summary = {
        "target": target,
        "prior_patches": patch_counts([row.first for row in local]),
        "holdout_patches": patch_counts(openings),
        "universe": len(universe),
        "supported": frozen["manifest"]["supported"],
        "recent_supported": frozen["manifest"]["recent_supported"],
        "evaluable": len(universe) - totals["no_checks"]["unresolved"],
        "recurring_in_universe": sum(
            count >= 2 for key, count in adopted.items() if key in universe
        ),
        "recurring_outside_universe": sum(
            count >= 2 for key, count in adopted.items() if key not in universe
        ),
        "recurring_evaluable": totals["no_checks"]["miss"],
        "methods": {method: dict(totals[method]) for method in METHODS},
    }
    return summary, examples


def case_order(example: dict) -> tuple:
    return (
        -example["recent_series"],
        -example["holdout"]["picks"],
        example["cutoff"],
        example["target"],
        example["champion"].casefold(),
        example["role"].casefold(),
    )


def select_examples(examples: list[dict]) -> list[dict]:
    ordered = sorted(examples, key=case_order)
    selected = [row for row in ordered if row["ranks"]]
    for label in STATUSES:
        selected.extend(
            [row for row in ordered if not row["ranks"] and row["status"] == label][:2]
        )
    return sorted(selected, key=case_order)


def primary_result(blocks: list[dict]) -> tuple[dict, dict]:
    totals = {method: Counter() for method in METHODS}
    per_calendar = []
    for block in blocks:
        hits = dict.fromkeys(METHODS, 0)
        for league in block["targets"]:
            for method in METHODS:
                totals[method].update(league["methods"][method])
                hits[method] += league["methods"][method]["hit"]
        per_calendar.append(hits)
    hit_totals = {method: totals[method]["hit"] for method in METHODS}
    best = max(hit_totals[method] for method in BASELINES)
    delta = hit_totals["recent_regional"] - best
    leading_blocks = sum(
        row["recent_regional"] > max(row[method] for method in BASELINES)
        for row in per_calendar
    )
    leave_one_out = [
        hit_totals["recent_regional"]
        - row["recent_regional"]
        - max(hit_totals[method] - row[method] for method in BASELINES)
        for row in per_calendar
    ]
    summary = {
        "metric": "Recurring adoptions found within the three-check budget",
        "budget_per_league_block": SLOTS,
        "budget_per_method": SLOTS * sum(len(block["targets"]) for block in blocks),
        "hits": hit_totals,
        "best_baselines": [
            method for method in BASELINES if hit_totals[method] == best
        ],
        "delta": delta,
        "leading_blocks": leading_blocks,
        "promotion": delta >= 2 and leading_blocks >= 2,
        "leave_one_block_out_delta_range": [min(leave_one_out), max(leave_one_out)],
    }
    return summary, {method: dict(counter) for method, counter in totals.items()}


def reproduce(
    directory: Path, supplied_manifest: dict | None, freeze_only: bool
) -> dict:
    provenance = source_manifest(directory)
    teams = directory / FILES["teams"][0]
    players = directory / FILES["players"][0]
    series, rejected = group_series(read_fixtures(teams))
    manifest = {"source": provenance, "windows": []}
    prepared = []
    for name, cutoff, end in WINDOWS:
        history, bad_history = read_observations(
            teams,
            players,
            [row for row in series if row.in_window(HISTORY_START, cutoff)],
        )
        selections = {
            target: freeze_block(history, target, cutoff) for target in TARGET
        }
        manifest["windows"].append(
            {
                "block": name,
                "cutoff": cutoff.date().isoformat(),
                "end": end.date().isoformat(),
                "targets": {
                    target: selections[target]["manifest"] for target in TARGET
                },
            }
        )
        prepared.append((history, bad_history, selections))

    if supplied_manifest is not None and supplied_manifest != manifest:
        raise ValueError(
            "The supplied forecast manifest does not match the frozen forecasts."
        )
    if freeze_only:
        return manifest

    blocks = []
    cases = []
    for (name, cutoff, end), (history, bad_history, selections), lock in zip(
        WINDOWS, prepared, manifest["windows"]
    ):
        later, bad_holdout = read_observations(
            teams,
            players,
            [
                row
                for row in series
                if row.first.league in TARGET and row.in_window(cutoff, end)
            ],
        )
        source_recent = [
            row.first
            for row in history
            if row.first.fixture.league in SOURCE
            and row.first.fixture.date >= cutoff - RECENT
        ]
        by_target = []
        for target in TARGET:
            summary, examples = evaluate_block(
                selections[target], history, later, target
            )
            by_target.append(summary)
            cases.extend(
                {
                    **row,
                    "block": name,
                    "cutoff": lock["cutoff"],
                    "end": lock["end"],
                }
                for row in examples
            )
        blocks.append(
            {
                "name": name,
                "cutoff": lock["cutoff"],
                "end": lock["end"],
                "freeze_sha256": object_sha256(lock),
                "recent_source_patches": {
                    league: patch_counts(
                        [
                            draft
                            for draft in source_recent
                            if draft.fixture.league == league
                        ]
                    )
                    for league in SOURCE
                },
                "rejected_history_drafts": dict(sorted(bad_history.items())),
                "rejected_holdout_drafts": dict(sorted(bad_holdout.items())),
                "targets": by_target,
            }
        )
    primary, totals = primary_result(blocks)
    return {
        "study": {
            "id": "chaincc-2025-role-transfer",
            "title": "Could regional drafts flag a new role?",
            "source_kind": "observed",
            "forecast_kind": "rule-based estimate",
            "year": 2025,
            "unit": "Game one of each domestic series",
            "source_leagues": SOURCE,
            "target_leagues": TARGET,
        },
        "source": provenance,
        "manifest_sha256": object_sha256(manifest),
        "rejected_series_metadata": dict(
            sorted(Counter(row.first.league for row in rejected).items())
        ),
        "primary": primary,
        "totals": totals,
        "blocks": blocks,
        "examples": select_examples(cases),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "directory",
        type=Path,
        help="local directory containing both pinned .csv.gz files",
    )
    parser.add_argument(
        "--timing", action="store_true", help="write duration to stderr"
    )
    phase = parser.add_mutually_exclusive_group()
    phase.add_argument(
        "--freeze", action="store_true", help="emit the frozen forecast manifest only"
    )
    phase.add_argument(
        "--manifest", type=Path, help="verify a previously written forecast manifest"
    )
    args = parser.parse_args(argv)
    start = perf_counter()
    try:
        manifest = (
            json.loads(args.manifest.read_text(encoding="utf-8"))
            if args.manifest
            else None
        )
        report = reproduce(args.directory, manifest, args.freeze)
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(2, f"{parser.prog}: {exc}\n")
    json.dump(
        report, sys.stdout, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    sys.stdout.write("\n")
    if args.timing:
        print(
            f"role-transfer study completed in {perf_counter() - start:.2f}s",
            file=sys.stderr,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
