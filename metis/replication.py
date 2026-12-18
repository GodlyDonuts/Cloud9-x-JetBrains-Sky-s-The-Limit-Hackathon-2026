"""Replicate the reserve queue across the pinned 2025 LCK and LPL seasons."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timedelta
import json
from pathlib import Path
import sys
from time import perf_counter

from . import reserve_forecast as reserve
from .role_transfer import (
    FILES, ROLES, SIDES, Fixture, Observation, file_sha256, group_series,
    object_sha256, source_manifest, validate_draft,
)

HISTORY_START = datetime(2025, 1, 1)
CUTOFFS = tuple(datetime.fromisoformat(date) for date in (
    "2025-02-15", "2025-04-10", "2025-07-25", "2025-09-08",
))
HORIZON = timedelta(days=45)
RECENT = timedelta(days=56)
TARGETS = ("LCK", "LPL")
LEAGUES = frozenset((*TARGETS, "LEC", "LTA N"))
METHODS = (*reserve.METHODS[:3], "domestic_one_off", "foreign_only")
REGIONAL, *BASELINES = METHODS
SLOTS = reserve.SLOTS
PROTOCOL = Path(__file__).resolve().parents[1] / "docs" / "REPLICATION_PROTOCOL.md"
FROZEN_DIGEST = "81c432c8ec43da090640861176ee153c405036e54295c98c45f5be8ae62697aa"
METRICS = (
    "queued", "hit", "miss", "false_alarm", "unresolved", "queued_unresolved",
    "correct_rejection", "repeat_hits", "blank_slots", "opportunity_series",
    "same_patch_opportunity_series", "opportunity_maps",
)


def fixture_for(game_id, rows, *, year=2025):
    identities = {
        (row["league"], datetime.fromisoformat(row["date"]),
         tuple(sorted((row["team_name"], row["opponent_team_name"]))))
        for row in rows
    }
    if not game_id or len(identities) != 1:
        raise ValueError("Game has no unambiguous fixture identity.")
    ((league, date, names),) = identities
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
        and all(row["year"] == str(year) for row in rows)
        and all(row[field] == first[field] for row in rows
                for field in ("split", "patch", "game_number"))
    )
    return Fixture(game_id, league, first["split"], date, first["patch"], number, names, teams, valid)


def read_window(directory, leagues, start, end):
    team_rows = defaultdict(list)
    player_rows = defaultdict(list)
    for row in reserve.scoped_rows(directory / FILES["teams"][0], leagues, start, end,
                                   reserve.TEAM_FIELDS):
        team_rows[row["game_id"]].append(row)
    groups, invalid = group_series([
        fixture_for(game_id, rows) for game_id, rows in team_rows.items()
    ])
    accepted = [series for series in groups if series.in_window(start, end)]
    eligible_ids = {game.game_id for series in accepted for game in series.games}
    for row in reserve.scoped_rows(directory / FILES["players"][0], leagues, start, end,
                                   reserve.PLAYER_FIELDS):
        if row["game_id"] in eligible_ids:
            player_rows[row["game_id"]].append(row)
    joined = []
    invalid_drafts = Counter()
    for series in accepted:
        drafts = tuple(validate_draft(game, team_rows[game.game_id], player_rows[game.game_id])
                       for game in series.games)
        if any(draft is None for draft in drafts):
            invalid_drafts[series.first.league] += 1
        else:
            joined.append(Observation(drafts))
    coverage = {
        league: {
            "indexed_games": sum(rows[0]["league"] == league for rows in team_rows.values()),
            "invalid_groups": sum(series.first.league == league for series in invalid),
            "boundary_groups": sum(series.first.league == league for series in groups)
            - sum(series.first.league == league for series in accepted),
            "invalid_draft_groups": invalid_drafts[league],
            "valid_series": sum(series.first.fixture.league == league for series in joined),
            "valid_games": sum(len(series.games) for series in joined
                               if series.first.fixture.league == league),
        }
        for league in sorted(leagues)
    }
    return joined, coverage


def prior_features(history, target, recent):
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
            local = fixture.league == target
            date = fixture.date.isoformat()
            opponents = {team: name for name, team in fixture.teams}
            if local:
                for team, name in opponents.items():
                    names[team] = name
                    lineups[team] = (date, draft.lineups[team])
                    patches[team].append(fixture.patch)
                if fixture.date >= recent:
                    for champion in draft.bans | {pick.champion for pick in draft.picks}:
                        domestic_pressure[champion].add(first.game_id)
            for pick in draft.picks:
                key = (pick.champion, pick.role)
                player = draft.lineups[pick.team][ROLES.index(pick.role)]
                use = reserve.Use(fixture.league, pick.team, opponents[pick.team],
                                  first.game_id, date, fixture.patch, player)
                observations = domestic if local else abroad
                observations[key].append(use)
                if local:
                    team_games[pick.team, pick.champion] += 1
                    player_dates[pick.team, player, key].append(date)
                    role_dates[pick.team, key].append(date)
    return names, lineups, patches, team_games, player_dates, role_dates, domestic, abroad, domestic_pressure


def ranked_candidates(history, target, cutoff):
    recent = cutoff - RECENT
    (names, lineups, patches, team_games, player_dates, role_dates,
     domestic, abroad, pressure) = prior_features(history, target, recent)
    universe = sorted(domestic.keys() | abroad.keys())
    recent_date = recent.isoformat()
    recent_local = {key: [row for row in domestic[key] if row.date >= recent_date]
                    for key in universe}
    recent_abroad = {key: [row for row in abroad[key] if row.date >= recent_date]
                     for key in universe}
    teams = []
    for team, (latest, lineup) in sorted(lineups.items(), key=lambda item: names[item[0]]):
        if latest < recent_date:
            continue
        last_patches = list(dict.fromkeys(reversed(patches[team])))[:2]
        candidates = []
        for key in universe:
            champion, role = key
            player = lineup[ROLES.index(role)]
            own_count = team_games[team, champion]
            dates = player_dates[team, player, key]
            if own_count >= 2 and dates:
                continue
            sources = recent_abroad[key]
            source_teams, source_series = reserve.summarize_uses(sources)
            on_patch = reserve.summarize_uses(
                [row for row in sources if row.patch in last_patches]
            )[0]
            local_rank = (*reserve.summarize_uses(recent_local[key]), len(pressure[champion]),
                          reserve.summarize_uses(domestic[key])[1])
            ranks = {
                "regional_player": (source_teams >= 2, bool(dates), on_patch,
                                    source_teams, source_series, *local_rank),
                "domestic_priority": local_rank,
                "one_off_recency": (max(dates, default=""), max(role_dates[team, key], default=""),
                                    own_count, *local_rank),
                "foreign_only": (source_teams >= 2, on_patch, source_teams, source_series),
            }
            if own_count == 1 and dates:
                ranks["domestic_one_off"] = local_rank
            candidates.append({
                "champion": champion, "role": role, "player": player,
                "regional_patches": sorted({row.patch for row in sources}), "ranks": ranks,
            })
        # Universe is lexically sorted. Python's stable sort keeps that tie order.
        for method in METHODS:
            eligible = (row for row in candidates if method in row["ranks"])
            ordered = sorted(eligible, key=lambda row: row["ranks"][method], reverse=True)
            for position, row in enumerate(ordered, 1):
                row[method] = position
        for row in candidates:
            del row["ranks"]
        teams.append({
            "team": names[team], "team_id": team, "lineup": dict(zip(ROLES, lineup)),
            "last_date": latest[:10], "prior_patches": last_patches, "candidates": candidates,
        })
    return teams, universe


def freeze(directory):
    provenance = source_manifest(directory)
    provenance["protocol_sha256"] = file_sha256(PROTOCOL)
    blocks = []
    for cutoff in CUTOFFS:
        history, coverage = read_window(directory, LEAGUES, HISTORY_START, cutoff)
        cut = cutoff.date().isoformat()
        end = (cutoff + HORIZON).date().isoformat()
        for target in TARGETS:
            teams, universe = ranked_candidates(history, target, cutoff)
            blocks.append({
                "target": target, "cutoff": cut, "end": end, "prior_coverage": coverage,
                "teams": teams, "universe": universe,
            })
    return {"schema": 1, "provenance": provenance, "slots_per_team": SLOTS, "blocks": blocks}


def score(teams, by_team, *, first_only=False, exact_lineup=False):
    metrics = {method: Counter(dict.fromkeys(METRICS, 0)) for method in METHODS}
    team_results = []
    for team in teams:
        maps = by_team.get(team["team_id"], ())
        lineup = tuple(team["lineup"][role] for role in ROLES)
        team_hits = dict.fromkeys(METHODS, 0)
        resolved = positive = repeat_positive = 0
        for candidate in team["candidates"]:
            outcome, picked = reserve.candidate_outcome(
                candidate, maps, lineup, first_only=first_only, exact_lineup=exact_lineup,
            )
            resolved += reserve.status(False, outcome) != "unresolved"
            positive += bool(picked)
            repeat_positive += len(picked) >= 2
            for method, counts in metrics.items():
                queued = candidate.get(method, SLOTS + 1) <= SLOTS
                disposition = reserve.status(queued, outcome)
                counts[disposition] += 1
                if queued:
                    counts["queued"] += 1
                    counts["queued_unresolved"] += disposition == "unresolved"
                    counts["repeat_hits"] += len(picked) >= 2
                    for field in ("opportunity_series", "same_patch_opportunity_series",
                                  "opportunity_maps"):
                        counts[field] += outcome[field]
                    team_hits[method] += disposition == "hit"
        team_results.append({
            "team": team["team"], "team_id": team["team_id"], "hits": team_hits,
            "series": len({item.series for item in maps}), "games": len(maps),
            "registered": len(team["candidates"]), "resolved": resolved, "positive": positive,
            "repeat_positive": repeat_positive,
        })
    for counts in metrics.values():
        counts["blank_slots"] = len(teams) * SLOTS - counts["queued"]
    return metrics, team_results


def pool(blocks):
    fields = ("registered", "resolved", "positive", "repeat_positive", "forecast_teams",
              "forecast_teams_with_series", "valid_series", "valid_games", "outside_prior_universe")
    result = {field: sum(block[field] for block in blocks) for field in fields}
    result["methods"] = {
        method: {field: sum(block["methods"][method][field] for block in blocks)
                 for field in METRICS}
        for method in METHODS
    }
    return result


def differences(hits):
    return {method: hits[REGIONAL] - hits[method] for method in BASELINES}


def hit_counts(summary):
    return {method: count["hit"] for method, count in summary["methods"].items()}


def leave_one_out(total, groups):
    ranges = {}
    for method in BASELINES:
        remaining = [total[method] - differences(hits)[method] for hits in groups]
        ranges[method] = [min(remaining, default=0), max(remaining, default=0)]
    return ranges


def transport(pooled, periods, leagues, teams):
    total = differences(hit_counts(pooled))
    by_league = {league: differences(hit_counts(summary)) for league, summary in leagues.items()}
    by_date = {row["cutoff"]: differences(hit_counts(row)) for row in periods}
    date_wins = [cutoff for cutoff, delta in by_date.items() if min(delta.values()) > 0]
    without_date = leave_one_out(total, [hit_counts(row) for row in periods])
    without_org = leave_one_out(total, teams.values())
    passed = (
        min(total.values()) >= 2 and all(min(delta.values()) > 0 for delta in by_league.values())
        and len(date_wins) >= 3
        and all(low >= 0 for low, _ in (*without_date.values(), *without_org.values()))
    )
    return {
        "passed": passed, "hit_difference": total, "by_league": by_league, "by_date": by_date,
        "strict_period_wins": date_wins, "leave_one_date_out_difference": without_date,
        "leave_one_organization_out_difference": without_org,
    }


def evaluate(directory, manifest):
    if not FROZEN_DIGEST or object_sha256(manifest) != FROZEN_DIGEST:
        raise ValueError("Forecast manifest does not match the locked digest.")
    if object_sha256(freeze(directory)) != FROZEN_DIGEST:
        raise ValueError("Pinned prior-only reconstruction differs from the locked forecast.")
    targets = []
    org_hits = defaultdict(Counter)
    for block in manifest["blocks"]:
        target, cutoff, end = block["target"], block["cutoff"], block["end"]
        holdout, coverage = read_window(
            directory, {target}, datetime.fromisoformat(cutoff), datetime.fromisoformat(end),
        )
        maps = reserve.team_maps(holdout)
        teams = block["teams"]
        methods, team_results = score(teams, maps)
        for team in team_results:
            org_hits[target, team["team_id"]].update(team["hits"])
        first, _ = score(teams, maps, first_only=True)
        lineup, _ = score(teams, maps, exact_lineup=True)
        outside = reserve.out_of_universe(teams, maps, set(map(tuple, block["universe"])))
        targets.append({
            "league": target, "cutoff": cutoff, "end": end, "methods": methods,
            "forecast_teams": len(teams),
            "forecast_teams_with_series": sum(row["series"] > 0 for row in team_results),
            **{field: sum(row[field] for row in team_results)
               for field in ("registered", "resolved", "positive", "repeat_positive")},
            "valid_series": coverage[target]["valid_series"],
            "valid_games": coverage[target]["valid_games"],
            "outside_prior_universe": len(outside), "prior_coverage": block["prior_coverage"],
            "holdout_coverage": coverage[target], "holdout_audit": reserve.holdout_audit(holdout),
            "sensitivity": {
                "game_one": {method: row["hit"] for method, row in first.items()},
                "exact_lineup": {method: row["hit"] for method, row in lineup.items()},
            },
        })
    periods = []
    for cutoff in CUTOFFS:
        start = cutoff.date().isoformat()
        blocks = [row for row in targets if row["cutoff"] == start]
        periods.append({
            "cutoff": start, "end": blocks[0]["end"], **pool(blocks),
            "targets": {row["league"]: row for row in blocks},
        })
    pooled = pool(targets)
    leagues = {league: pool([row for row in targets if row["league"] == league])
               for league in TARGETS}
    sensitivity = {
        kind: {method: sum(row["sensitivity"][kind][method] for row in targets)
               for method in METHODS}
        for kind in ("game_one", "exact_lineup")
    }
    return {
        "schema": manifest["schema"], "provenance": manifest["provenance"],
        "evidence": "Retrospective forecast evaluated against observed stage drafts",
        "forecast_sha256": FROZEN_DIGEST, "slots_per_team": SLOTS, "pooled": pooled,
        "periods": periods, "leagues": leagues, "sensitivity": sensitivity,
        "transport": transport(pooled, periods, leagues, org_hits),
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
        print(json.dumps(result, sort_keys=True, indent=2, ensure_ascii=False))
        if args.timing:
            print(f"{perf_counter() - started:.2f} seconds", file=sys.stderr)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
