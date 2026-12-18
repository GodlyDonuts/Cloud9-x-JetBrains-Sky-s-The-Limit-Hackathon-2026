"""Forecast LCS opponent reserves with pinned, local ChainCC draft snapshots."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
import json
from pathlib import Path
import sys
from time import perf_counter

from .role_transfer import (
    ROLES, SIDES, Draft, Fixture, Observation, csv_rows, file_sha256, group_series,
    object_sha256, validate_draft,
)

HISTORY_START = datetime(2026, 1, 1)
CUTOFF = datetime(2026, 9, 1)
END = datetime(2026, 11, 1)
RECENT = CUTOFF - timedelta(days=56)
SOURCE = frozenset(("LCK", "LPL", "LEC"))
TARGET = "LCS"
METHODS = ("regional_player", "domestic_priority", "one_off_recency", "no_checks")
SLOTS = 4
MIN_SERIES = 2
PROTOCOL = Path(__file__).resolve().parents[1] / "docs" / "RESERVE_PROTOCOL.md"
FROZEN_DIGEST = "b88179d554add90c96d419186151cfe5cd7112b99f3f506ffeb6f717b2ac2f15"
SOURCE_PAGE = "https://chaincc.lol/free/data"
LICENSE_URL = "https://creativecommons.org/licenses/by/4.0/"
FILES = {
    "players": (
        "chaincc-players-2026.csv.gz",
        "2f676860a732cab83c3fced536bfa8e6ae25d2da06cbfd5e0a6531828561887d",
    ),
    "teams": (
        "chaincc-teams-2026.csv.gz",
        "8890fff677c1e7d657d137906bc156da407bb192059b770af4ddf168ff2f3823",
    ),
}
TEAM_FIELDS = (
    "game_id", "date", "year", "league", "split", "patch", "game_number",
    "side", "team_name", "team_id", "opponent_team_name",
    *(f"ban{i}" for i in range(1, 6)), *(f"pick{i}" for i in range(1, 6)),
)
PLAYER_FIELDS = (
    "game_id", "date", "year", "league", "split", "patch", "side",
    "team_name", "opponent_team_name", "position", "champion", "playername",
)


def provenance(directory):
    sources = {}
    for kind, (filename, expected) in FILES.items():
        actual = file_sha256(directory / filename)
        if actual != expected:
            raise ValueError(f"Snapshot checksum mismatch for {filename}. Expected {expected}.")
        sources[kind] = {"url": f"https://chaincc.lol/data/{filename}", "sha256": actual}
    return {
        "source": "ChainCC League of Legends esports match dataset, accessed December 17, 2026",
        "source_page": SOURCE_PAGE,
        "license": "CC BY 4.0",
        "license_url": LICENSE_URL,
        "adaptation": "MĒTIS joins drafts to roles, validates series and computes scouting aggregates.",
        "inputs": sources,
        "protocol_sha256": file_sha256(PROTOCOL),
    }


def scoped_rows(path, leagues, start, end, fields):
    """Retain only in-window columns after inspecting league and timestamp."""
    for row in csv_rows(path):
        if row["league"] in leagues and start <= datetime.fromisoformat(row["date"]) < end:
            yield {field: row[field] for field in fields}


def fixture_for(game_id, rows):
    groups = {
        (row["league"], datetime.fromisoformat(row["date"]),
         tuple(sorted((row["team_name"], row["opponent_team_name"]))))
        for row in rows
    }
    if not game_id or len(groups) != 1:
        raise ValueError("Game has no unambiguous fixture identity.")
    ((league, date, names),) = groups
    if not all(names) or names[0] == names[1]:
        raise ValueError("Game has no distinct opponents.")
    first = rows[0]
    number = int(first["game_number"]) if first["game_number"].isdigit() else 0
    teams = tuple(sorted((row["team_name"], row["team_id"]) for row in rows))
    valid = (
        len(rows) == 2 and {row["side"] for row in rows} == set(SIDES)
        and tuple(name for name, _ in teams) == names
        and all(team_id for _, team_id in teams)
        and len({team_id for _, team_id in teams}) == 2
        and number > 0 and bool(first["patch"])
        and all(row["year"] == "2026" for row in rows)
        and all(row[field] == first[field] for row in rows
                for field in ("split", "patch", "game_number"))
    )
    return Fixture(game_id, league, first["split"], date, first["patch"], number, names, teams, valid)


def read_window(directory, leagues, start, end):
    team_rows = defaultdict(list)
    player_rows = defaultdict(list)
    for row in scoped_rows(directory / FILES["teams"][0], leagues, start, end, TEAM_FIELDS):
        team_rows[row["game_id"]].append(row)
    groups, invalid_groups = group_series(
        [fixture_for(game_id, rows) for game_id, rows in team_rows.items()]
    )
    accepted = [series for series in groups if series.in_window(start, end)]
    eligible_ids = {game.game_id for series in accepted for game in series.games}
    for row in scoped_rows(directory / FILES["players"][0], leagues, start, end, PLAYER_FIELDS):
        if row["game_id"] in eligible_ids:
            player_rows[row["game_id"]].append(row)
    joined = []
    invalid_draft = Counter()
    for series in accepted:
        drafts = tuple(
            validate_draft(game, team_rows[game.game_id], player_rows[game.game_id])
            for game in series.games
        )
        if any(draft is None for draft in drafts):
            invalid_draft[series.first.league] += 1
        else:
            joined.append(Observation(drafts))
    coverage = {
        league: {
            "indexed_games": sum(rows[0]["league"] == league for rows in team_rows.values()),
            "invalid_groups": sum(series.first.league == league for series in invalid_groups),
            "boundary_groups": sum(series.first.league == league for series in groups)
            - sum(series.first.league == league for series in accepted),
            "invalid_draft_groups": invalid_draft[league],
            "valid_series": sum(series.first.fixture.league == league for series in joined),
            "valid_games": sum(len(series.games) for series in joined
                               if series.first.fixture.league == league),
        }
        for league in sorted(leagues)
    }
    return joined, coverage


@dataclass(frozen=True)
class Use:
    league: str
    team: str
    team_name: str
    series: str
    date: str
    patch: str
    player: str

    def example(self):
        return {"league": self.league, "team": self.team_name,
                "date": self.date[:10], "patch": self.patch}


def prior_features(history):
    names, lineups = {}, {}
    patches = defaultdict(list)
    team_games = Counter()
    player_dates, role_dates = defaultdict(list), defaultdict(list)
    domestic, abroad = defaultdict(list), defaultdict(list)
    domestic_pressure = defaultdict(set)
    for series in history:
        first = series.first.fixture
        for draft in series.games:
            fixture = draft.fixture
            local = fixture.league == TARGET
            date = fixture.date.isoformat()
            if local:
                for name, team in fixture.teams:
                    names[team] = name
                    lineups[team] = (date, draft.lineups[team])
                    patches[team].append(fixture.patch)
                if fixture.date >= RECENT:
                    for champion in draft.bans | {pick.champion for pick in draft.picks}:
                        domestic_pressure[champion].add(first.game_id)
            opponent_names = {team: name for name, team in fixture.teams}
            for pick in draft.picks:
                key = (pick.champion, pick.role)
                player = draft.lineups[pick.team][ROLES.index(pick.role)]
                use = Use(fixture.league, pick.team, opponent_names[pick.team],
                          first.game_id, date, fixture.patch, player)
                observations = domestic if local else abroad
                observations[key].append(use)
                if local:
                    team_games[pick.team, pick.champion] += 1
                    player_dates[pick.team, player, key].append(date)
                    role_dates[pick.team, key].append(date)
    return names, lineups, patches, team_games, player_dates, role_dates, domestic, abroad, domestic_pressure


def summarize_uses(uses):
    return (len({(use.league, use.team) for use in uses}), len({use.series for use in uses}))


def ranked_candidates(history):
    (names, lineups, patches, team_games, player_dates, role_dates,
     domestic, abroad, domestic_pressure) = prior_features(history)
    universe = sorted(domestic.keys() | abroad.keys())
    results = []
    for team, (latest, lineup) in sorted(lineups.items(), key=lambda item: names[item[0]]):
        if latest < RECENT.isoformat():
            continue
        last_patches = list(dict.fromkeys(reversed(patches[team])))[:2]
        candidates = []
        for champion, role in universe:
            key = champion, role
            player = lineup[ROLES.index(role)]
            own_count = team_games[team, champion]
            dates = player_dates[team, player, key]
            if own_count >= 2 and dates:
                continue
            regional = [row for row in abroad[key] if row.date >= RECENT.isoformat()]
            regional_on_patch = [row for row in regional if row.patch in last_patches]
            local = [row for row in domestic[key] if row.date >= RECENT.isoformat()]
            foreign_teams, foreign_series = summarize_uses(regional)
            domestic_rank = (*summarize_uses(local), len(domestic_pressure[champion]),
                             summarize_uses(domestic[key])[1])
            regional_rank = (foreign_teams >= 2, bool(dates),
                             summarize_uses(regional_on_patch)[0], foreign_teams,
                             foreign_series, *domestic_rank)
            recency_rank = (
                max(dates, default=""), max(role_dates[team, key], default=""), own_count,
                *domestic_rank,
            )
            recent_examples = []
            seen_orgs = set()
            for use in reversed(regional):
                org = (use.league, use.team)
                if org not in seen_orgs:
                    seen_orgs.add(org)
                    recent_examples.append(use.example())
            ranks = (regional_rank, domestic_rank, recency_rank)
            candidates.append({
                "champion": champion, "role": role, "player": player,
                "team_games": own_count, "player_role_games": len(dates),
                "own_last_date": max(dates, default="")[:10] or None,
                "regional_organizations": foreign_teams, "regional_series": foreign_series,
                "regional_organizations_on_prior_patches": summarize_uses(regional_on_patch)[0],
                "regional_patches": sorted({row.patch for row in regional}),
                "regional_leagues": dict(sorted(Counter(
                    league for league, _ in seen_orgs).items())),
                "regional_examples": recent_examples[:3],
                "local_organizations": domestic_rank[0], "local_series": domestic_rank[1],
                "local_priority_series": domestic_rank[2], "ranks": ranks,
            })
        for index, method in enumerate(METHODS[:-1]):
            ordered = sorted(candidates, key=lambda row: (row["champion"], row["role"]))
            ordered.sort(key=lambda row: row["ranks"][index], reverse=True)
            for position, row in enumerate(ordered, 1):
                row[method] = position
        for row in candidates:
            del row["ranks"]
        results.append({
            "team": names[team], "team_id": team, "lineup": dict(zip(ROLES, lineup)),
            "last_date": latest[:10], "prior_patches": last_patches, "candidates": candidates,
        })
    return results


def freeze(directory):
    sources = provenance(directory)
    history, coverage = read_window(directory, SOURCE | {TARGET}, HISTORY_START, CUTOFF)
    return {
        "schema": 1, "evidence": "Historical forecast from observed drafts",
        "cutoff": CUTOFF.date().isoformat(), "holdout_end_exclusive": END.date().isoformat(),
        "slots_per_team": SLOTS, "provenance": sources, "prior_coverage": coverage,
        "teams": ranked_candidates(history),
    }


@dataclass(frozen=True)
class TeamMap:
    series: str
    draft: Draft
    locked: frozenset[str]
    team: str

    def reference(self):
        fixture = self.draft.fixture
        rival = next(name for name, team in fixture.teams if team != self.team)
        return {"date": fixture.date.date().isoformat(), "game": fixture.number,
                "patch": fixture.patch, "opponent": rival}


def team_maps(holdout):
    by_team = defaultdict(list)
    for series in holdout:
        locked = set()
        for draft in series.games:
            for team in draft.lineups:
                by_team[team].append(TeamMap(series.first.fixture.game_id, draft,
                                            frozenset(locked), team))
            locked.update(pick.champion for pick in draft.picks)
    return by_team


def candidate_outcome(candidate, maps, lineup, *, first_only=False, exact_lineup=False):
    champion, role = candidate["champion"], candidate["role"]
    role_index = ROLES.index(role)
    available, picked, omitted = set(), set(), Counter()
    opportunities = Counter()
    overlap = set()
    examples = []
    for item in maps:
        draft = item.draft
        if first_only and draft.fixture.number != 1:
            continue
        if exact_lineup and draft.lineups[item.team] != lineup:
            omitted["lineup_mismatch"] += 1
        elif draft.lineups[item.team][role_index] != candidate["player"]:
            omitted["player_role_mismatch"] += 1
        elif champion in item.locked:
            omitted["fearless_lock"] += 1
        elif champion in draft.bans:
            omitted["banned"] += 1
        else:
            available.add(item.series)
            opportunities[draft.fixture.patch] += 1
            if draft.fixture.patch in candidate["regional_patches"]:
                overlap.add(item.series)
            if any(pick.team == item.team and pick.role == role and pick.champion == champion
                   for pick in draft.picks):
                picked.add(item.series)
                examples.append(item.reference())
    outcome = {
        "opportunity_series": len(available), "opportunity_maps": sum(opportunities.values()),
        "opportunity_patches": dict(sorted(opportunities.items())),
        "same_patch_opportunity_series": len(overlap),
        "excluded_maps": dict(sorted(omitted.items())),
        "pick_series": len(picked), "pick_maps": len(examples), "examples": examples,
    }
    return outcome, picked


def status(predicted, outcome):
    if outcome["pick_series"]:
        return "hit" if predicted else "miss"
    if outcome["opportunity_series"] < MIN_SERIES:
        return "unresolved"
    return "false_alarm" if predicted else "correct_rejection"


def queues(team, method):
    if method == "no_checks":
        return []
    return sorted(team["candidates"], key=lambda row: row[method])[:SLOTS]


def score(teams, by_team, *, first_only=False, exact_lineup=False):
    metrics = ("queued", "hit", "miss", "false_alarm", "unresolved",
               "queued_unresolved", "correct_rejection", "repeat_hits")
    methods = {method: Counter({field: 0 for field in metrics}) for method in METHODS}
    hit_series = {method: Counter() for method in METHODS}
    scored = []
    team_summary = []
    for team in teams:
        team_label = team["team"]
        maps = by_team.get(team["team_id"], ())
        lineup = tuple(team["lineup"][role] for role in ROLES)
        hits = dict.fromkeys(METHODS, 0)
        positive = 0
        evaluated = 0
        for candidate in team["candidates"]:
            result, picked = candidate_outcome(candidate, maps, lineup,
                                                first_only=first_only, exact_lineup=exact_lineup)
            positive += bool(picked)
            evaluated += status(False, result) != "unresolved"
            dispositions = {}
            for method in METHODS:
                predicted = method != "no_checks" and candidate[method] <= SLOTS
                label = status(predicted, result)
                dispositions[method] = label
                record = methods[method]
                record["queued"] += predicted
                record[label] += 1
                if predicted and label == "unresolved":
                    record["queued_unresolved"] += 1
                elif label == "hit":
                    hits[method] += 1
                    record["repeat_hits"] += result["pick_series"] >= 2
                    hit_series[method].update(picked)
            scored.append({"team": team_label, "candidate": candidate,
                           "outcome": result, "status": dispositions})
        team_summary.append({
            "team": team_label,
            "games": len(maps),
            "series": len({item.series for item in maps}),
            "registered": len(team["candidates"]),
            "evaluated": evaluated,
            "positive": positive,
            "hits": hits,
        })
    for method, counts in methods.items():
        counts["blank_slots"] = len(teams) * SLOTS - counts["queued"]
        counts["distinct_hit_series"] = len(hit_series[method])
        counts["shared_hit_series"] = sum(count > 1 for count in hit_series[method].values())
    return {
        "methods": methods, "teams": team_summary,
        "positive_candidates": sum(item["outcome"]["pick_series"] > 0 for item in scored),
        "repeat_positive_candidates": sum(item["outcome"]["pick_series"] > 1 for item in scored),
    }, scored


def promotion(summary):
    methods, teams = summary["methods"], summary["teams"]
    baselines = METHODS[1:3]
    region = METHODS[0]
    totals = {method: methods[region]["hit"] - methods[method]["hit"] for method in baselines}
    differences = [
        {method: row["hits"][region] - row["hits"][method] for method in baselines}
        for row in teams
    ]
    both = [row["team"] for row, delta in zip(teams, differences) if min(delta.values()) > 0]
    ranges = {}
    for method in baselines:
        remaining = [totals[method] - delta[method] for delta in differences]
        ranges[method] = [min(remaining, default=0), max(remaining, default=0)]
    return {
        "promoted": min(totals.values()) >= 2 and len(both) >= 2
        and all(bounds[0] >= 0 for bounds in ranges.values()),
        "hit_difference": totals, "ahead_of_both": both,
        "leave_one_team_out_difference": ranges,
    }


def public_candidate(candidate):
    return {key: value for key, value in candidate.items() if key not in METHODS}


def scout_cards(teams, staged):
    labels = {(row["team"], row["candidate"]["champion"], row["candidate"]["role"]): row
              for row in staged}

    def entry(team, candidate):
        before = public_candidate(candidate)
        later = labels[team, before["champion"], before["role"]]
        return {
            "before": before,
            "reveal": {"status": later["status"][METHODS[0]], **later["outcome"]},
        }

    return [
        {"team": team["team"], "last_date": team["last_date"],
         "prior_patches": team["prior_patches"],
         "queue": [entry(team["team"], row) for row in queues(team, METHODS[0])]}
        for team in teams
    ]


def headline_cases(scored):
    region = METHODS[0]
    ordered = sorted(scored, key=lambda row: (
        row["candidate"][region], row["team"], row["candidate"]["champion"], row["candidate"]["role"]
    ))
    headlines = {}
    for label in ("hit", "false_alarm", "miss"):
        row = next((row for row in ordered if row["status"][region] == label), None)
        headlines[label] = None if row is None else {
            "team": row["team"], "before": public_candidate(row["candidate"]),
            "regional_rank": row["candidate"][region],
            "reveal": {"status": label, **row["outcome"]},
        }
    return headlines


def out_of_universe(teams, by_team, universe):
    examples = {}
    for team in teams:
        team_id = team["team_id"]
        for item in by_team.get(team_id, ()):
            for pick in item.draft.picks:
                if pick.team != team_id or (pick.champion, pick.role) in universe:
                    continue
                if pick.champion in item.locked or pick.champion in item.draft.bans:
                    continue
                player = item.draft.lineups[team_id][ROLES.index(pick.role)]
                if team["lineup"][pick.role] != player:
                    continue
                key = team["team"], player, pick.role, pick.champion
                examples.setdefault(key, []).append(item.reference())
    return [{"team": team, "player": player, "role": role, "champion": champion, "examples": rows}
            for (team, player, role, champion), rows in sorted(examples.items())]


def holdout_audit(holdout):
    patches, previous_pick_conflicts = Counter(), 0
    for series in holdout:
        locked = set()
        for draft in series.games:
            patches[draft.fixture.patch] += 1
            champions = {pick.champion for pick in draft.picks}
            previous_pick_conflicts += len(locked & champions)
            locked.update(champions)
    return {
        "patch_games": dict(sorted(patches.items())),
        "previous_pick_conflicts": previous_pick_conflicts,
    }


def queue_overlap(staged):
    region = METHODS[0]
    rows = {}
    for baseline in METHODS[1:3]:
        both = [
            row for row in staged
            if row["candidate"][region] <= SLOTS and row["candidate"][baseline] <= SLOTS
        ]
        rows[baseline] = {
            "shared_checks": len(both),
            "shared_hits": sum(row["outcome"]["pick_series"] > 0 for row in both),
        }
    return rows


def evaluate(directory, manifest):
    digest = object_sha256(manifest)
    if digest != FROZEN_DIGEST:
        raise ValueError("Forecast manifest does not match the locked digest.")
    actual = freeze(directory)
    if object_sha256(actual) != FROZEN_DIGEST:
        raise ValueError("Pinned prior-only reconstruction differs from the locked forecast.")
    history, _ = read_window(directory, SOURCE | {TARGET}, HISTORY_START, CUTOFF)
    universe = {(pick.champion, pick.role) for series in history
                for draft in series.games for pick in draft.picks}
    holdout, coverage = read_window(directory, {TARGET}, CUTOFF, END)
    teams = manifest["teams"]
    by_team = team_maps(holdout)
    primary, staged = score(teams, by_team)
    first, _ = score(teams, by_team, first_only=True)
    lineup, _ = score(teams, by_team, exact_lineup=True)
    return {
        "schema": manifest["schema"], "evidence": manifest["evidence"],
        "cutoff": manifest["cutoff"], "holdout_end_exclusive": manifest["holdout_end_exclusive"],
        "slots_per_team": SLOTS, "provenance": manifest["provenance"],
        "forecast_sha256": digest, "prior_coverage": manifest["prior_coverage"],
        "holdout_coverage": coverage, "registered_candidates": len(staged),
        "holdout_audit": holdout_audit(holdout), "queue_overlap": queue_overlap(staged),
        "primary": primary, "promotion": promotion(primary),
        "sensitivity": {"game_one": first, "exact_lineup": lineup},
        "outside_prior_universe": out_of_universe(teams, by_team, universe),
        "scout_cards": scout_cards(teams, staged), "headline_cases": headline_cases(staged),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--freeze", action="store_true")
    mode.add_argument("--manifest", type=Path)
    parser.add_argument("--timing", action="store_true")
    args = parser.parse_args(argv)
    started = perf_counter()
    try:
        if args.freeze:
            result = freeze(args.directory)
        else:
            manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
            result = evaluate(args.directory, manifest)
        print(json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False))
        if args.timing:
            print(f"{perf_counter() - started:.2f} seconds", file=sys.stderr)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
