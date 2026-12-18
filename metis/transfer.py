"""Reproduce the observed LoL-Draft evaluation in docs/PROTOCOL.md."""

import argparse
from collections import Counter, defaultdict
import csv
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hashlib
from itertools import combinations
import json
from pathlib import Path
import sys
import time

from .foresight import _digest, _read, _score, _status, _test_family, _utc, _wilson

PROTOCOL_SHA256 = "35a008d778cc1b98dedf2f9da7447e77dbb3dae434f5970b7b174f2f2d02512c"
METHOD = "lol-draft-second-seat-pairs-v1"
BASELINES = ("regional_transfer", "target_history", "source_only", "never_adopts")
CUTOFF = datetime(2026, 8, 1, tzinfo=timezone.utc)
HORIZON_END = CUTOFF + timedelta(days=31)
TRAINING_START = datetime(2026, 1, 1, tzinfo=timezone.utc)
SOURCE_START = datetime(2026, 7, 22, tzinfo=timezone.utc)
LOCAL_START = datetime(2026, 4, 1, tzinfo=timezone.utc)
SERIES_BUFFER = timedelta(hours=6)
TOURNAMENTS = {
    "LCS": ("Lock-In", "Spring_Season", "Summer_Season"),
    "LCK": ("Cup", "Rounds_1-2", "Rounds_3-4"),
    "LPL": ("Split_1", "Split_2", "Split_3"),
}
LEAGUES = {f"{league}/2026_Season/{event}": league for league, events in TOURNAMENTS.items() for event in events}
THRESHOLDS = {
    "universe_min_lcs_clubs": 2,
    "source_min_opportunities": 8, "source_min_adoptions": 2, "source_min_rate": 0.10,
    "target_history_min_opportunities": 5, "novelty_max_rate": 0.10,
    "holdout_min_opportunities": 6, "adoption_min_series": 2, "adoption_min_rate": 0.10, "alpha": 0.05,
}
ORDER = tuple(item.split("-") for item in (
    "ban-first", "ban-second", "ban-first", "ban-second", "ban-first", "ban-second", "pick-first",
    "pick-second", "pick-second", "pick-first", "pick-first", "pick-second", "ban-second", "ban-first",
    "ban-second", "ban-first", "pick-second", "pick-first", "pick-first", "pick-second",
))
ATTRIBUTION = {
    "dataset": "LoL-Draft v2026.08",
    "creator": "DeusExMachina1993",
    "dataset_url": "https://github.com/DeusExMachina1993/LoL-Draft/tree/v2026.08",
    "dataset_license": "CC BY-SA 4.0",
    "aggregate_license": "CC BY-SA 4.0",
    "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
    "upstream": "Leaguepedia contributors via ScoreboardGames and PicksAndBansS7",
    "upstream_url": "https://lol.fandom.com/wiki/League_of_Legends_Esports_Wiki",
    "upstream_license": "CC BY-SA 3.0",
    "upstream_license_url": "https://creativecommons.org/licenses/by-sa/3.0/",
    "champion_names": "Riot Data Dragon, used solely for labels",
    "changes": "MĒTIS filtered chronological series and computed aggregate draft adoption statistics.",
}
LIMITATIONS = [
    "Draft occurrence is observed. Opportunity and prediction use a rule-derived proxy for individual club experience.",
    "The release lacks player roles, roster substitutions, macro play and the actual time each draft became public.",
    "Game-one series are correlated within teams and patches. Wilson intervals and binomial tests are descriptive.",
    "Upcoming patches and changes in staff, roster, format or meta can alter transfer. This study does not assess wins.",
]


@dataclass(frozen=True)
class Game:
    match_id: str
    series_id: str
    number: int
    tournament: str
    league: str
    started_at: datetime
    patch: str
    patch_number: int
    blue: str
    red: str
    first_side: str


@dataclass(frozen=True)
class Window:
    first: Game
    ready_at: datetime


@dataclass(frozen=True)
class Draft:
    window: Window
    unavailable: frozenset[int]
    selected: tuple[int, int]
    blue_picks: frozenset[int]
    red_picks: frozenset[int]

    @property
    def actor(self):
        game = self.window.first
        return game.red if game.first_side == "blue" else game.blue


@dataclass(frozen=True)
class Opportunity:
    draft: Draft
    pool: frozenset[int]


def _int_field(value):
    if not isinstance(value, str):
        raise ValueError("Missing numeric feed field")
    number = float(value)
    if not number.is_integer():
        raise ValueError("Expected integer-valued feed field")
    return int(number)


def _start(value):
    if not isinstance(value, str) or len(value) < 16 or value[10] not in " T":
        raise ValueError("Missing UTC start time")
    start = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if start.tzinfo is not None and start.utcoffset() != timedelta():
        raise ValueError("Expected UTC start time")
    return start.replace(tzinfo=timezone.utc)


def _metadata(row):
    keys = ("match_id", "series_id", "game_number", "tournament", "start_time_utc", "patch_label", "patch",
            "blue_team", "red_team", "first_side")
    if any(not row.get(key, "") or row[key] != row[key].strip() for key in keys):
        raise ValueError("Missing or malformed match metadata")
    if row["blue_team"] == row["red_team"] or row["first_side"] not in ("blue", "red"):
        raise ValueError("Invalid participants or first-drafting side")
    return Game(
        row["match_id"], row["series_id"], _int_field(row["game_number"]), row["tournament"],
        LEAGUES[row["tournament"]], _start(row["start_time_utc"]), row["patch_label"], _int_field(row["patch"]),
        row["blue_team"], row["red_team"], row["first_side"],
    )


def _window(games):
    ordered = sorted(games, key=lambda game: game.number)
    first = ordered[0]
    def signature(game):
        return game.tournament, game.patch, game.patch_number, frozenset((game.blue, game.red))
    if len(ordered) > 5 or any(
        game.number != index or signature(game) != signature(first)
        for index, game in enumerate(ordered, start=1)
    ):
        raise ValueError("Mixed or noncontiguous series")
    starts = [game.started_at for game in ordered]
    if any(left >= right for left, right in zip(starts, starts[1:])):
        raise ValueError("Nonchronological games within a series")
    return Window(first, starts[-1] + SERIES_BUFFER)


def _windows(path, stage):
    groups = defaultdict(list)
    counts = Counter()
    start, end = (TRAINING_START, CUTOFF) if stage == "history" else (CUTOFF, HORIZON_END)
    with open(path, encoding="utf-8", newline="") as source:
        reader = csv.DictReader(source)
        mandatory = {"match_id", "series_id", "game_number", "tournament", "tier", "start_time_utc", "patch_label",
                     "patch", "blue_team", "red_team", "first_side"}
        if not reader.fieldnames or not mandatory <= set(reader.fieldnames):
            raise ValueError("games.csv does not have the expected LoL-Draft headers")
        for row in reader:
            if row["tournament"] not in LEAGUES or row["tier"] != "primary":
                continue
            if stage == "holdout" and LEAGUES[row["tournament"]] != "LCS":
                continue
            series_id = row["series_id"]
            if not series_id:
                try:
                    if start <= _start(row["start_time_utc"]) < end:
                        counts["missing_series_id_rows"] += 1
                except ValueError:
                    pass
                continue
            groups[series_id].append(row)

    match_counts = Counter()
    selected = []
    for rows in groups.values():
        # Place a series by its dated metadata before validating its draft or counting
        # its quality failures. An entirely undated series has no assignable period.
        starts = []
        for row in rows:
            try:
                starts.append(_start(row["start_time_utc"]))
            except ValueError:
                continue
        if not starts:
            continue
        started, last = min(starts), max(starts)
        if started >= end or last + SERIES_BUFFER <= start:
            continue
        if started < start or last + SERIES_BUFFER > end:
            counts["crosses_boundary_or_buffer"] += 1
            continue
        try:
            games = [_metadata(row) for row in rows]
            window = _window(games)
        except (ValueError, OverflowError):
            counts["invalid_series_metadata"] += 1
            continue
        match_counts.update(game.match_id for game in games)
        selected.append((window, games))

    result = {}
    for window, games in selected:
        if any(match_counts[game.match_id] > 1 for game in games):
            counts["duplicate_game_ids"] += 1
        else:
            result[window.first.match_id] = window
    counts["matched_metadata_series"] = len(result)
    return result, counts


def _draft(window, rows):
    game = window.first
    if len(rows) != len(ORDER):
        raise ValueError("Incomplete or duplicate draft actions")
    actions = [None] * len(ORDER)
    first_team = 0 if game.first_side == "blue" else 1
    for row in rows:
        timestamp = _int_field(row["timestamp:float"])
        if not 0 <= timestamp < len(ORDER) or actions[timestamp] is not None:
            raise ValueError("Duplicate or invalid draft slot")
        action, seat = ORDER[timestamp]
        actor = first_team if seat == "first" else 1 - first_team
        champion_id = _int_field(row["item_id:token"])
        if (row["series_id:token"] != game.series_id or _int_field(row["game_number:float"]) != 1
                or _int_field(row["patch:float"]) != game.patch_number or row["tournament:token"] != game.tournament
                or row["draft_format:token"] != "td20_10.1" or row["user_id:token"] != f"{game.match_id}_{actor}"
                or row["action_type:token"] != action or _int_field(row["label:float"]) != int(action == "pick")
                or _int_field(row["first_team:float"]) != int(seat == "first")
                or row["hero_action:token"] != f"champion_{champion_id}_{action}"
                or champion_id < 0 or (champion_id == 0 and action == "pick")):
            raise ValueError("Draft action inconsistent with metadata or format")
        actions[timestamp] = (champion_id, actor, action)
    seen = set()
    picks = [set(), set()]
    for champion_id, actor, action in actions:
        if champion_id == 0:
            continue
        if champion_id in seen:
            raise ValueError("A picked or banned champion appears twice")
        seen.add(champion_id)
        if action == "pick":
            picks[actor].add(champion_id)
    return Draft(window, frozenset(event[0] for event in actions[:7] if event[0]),
                 tuple(sorted(event[0] for event in actions[7:9])), frozenset(picks[0]), frozenset(picks[1]))


def _drafts(path, windows, counts):
    selected = defaultdict(list)
    with open(path, encoding="utf-8", newline="") as source:
        reader = csv.DictReader(source, delimiter="\t")
        mandatory = {"match_id:token", "series_id:token", "game_number:float", "tournament:token", "patch:float",
                     "timestamp:float", "item_id:token", "draft_format:token", "user_id:token", "action_type:token",
                     "label:float", "first_team:float", "hero_action:token"}
        if not reader.fieldnames or not mandatory <= set(reader.fieldnames):
            raise ValueError("all.inter does not have the expected LoL-Draft headers")
        for row in reader:
            match_id = row["match_id:token"]
            if match_id in windows:
                selected[match_id].append(row)
    result = []
    for match_id, window in windows.items():
        try:
            result.append(_draft(window, selected[match_id]))
        except (ValueError, OverflowError):
            counts["invalid_or_missing_game_one_draft"] += 1
    counts["admitted_series"] = len(result)
    return sorted(result, key=lambda draft: (draft.window.first.started_at, draft.window.first.series_id))


def _collect_pools(drafts):
    """Build each training side's pool from earlier completed series, then freeze it."""
    ready = iter(sorted(drafts, key=lambda draft: draft.window.ready_at))
    next_ready = next(ready, None)
    pools = defaultdict(set)
    opportunities = defaultdict(list)

    def include(draft):
        game = draft.window.first
        pools[(game.league, game.blue)].update(draft.blue_picks)
        pools[(game.league, game.red)].update(draft.red_picks)

    for draft in drafts:
        game = draft.window.first
        while next_ready is not None and next_ready.window.ready_at <= game.started_at:
            include(next_ready)
            next_ready = next(ready, None)
        if game.league == "LCS" and game.started_at >= LOCAL_START:
            cohort = "target_history"
        elif game.league != "LCS" and game.started_at >= SOURCE_START:
            cohort = "source"
        else:
            continue
        opportunities[cohort].append(Opportunity(draft, frozenset(pools[(game.league, draft.actor)])))
    if next_ready is not None:
        include(next_ready)
    for draft in ready:
        include(draft)
    return opportunities, pools


def _cohort(opportunities, pair, qualified=True):
    by_patch = defaultdict(Counter)
    for opportunity in opportunities:
        draft = opportunity.draft
        patch = by_patch[draft.window.first.patch]
        if not draft.unavailable.isdisjoint(pair) or (qualified and not opportunity.pool.issuperset(pair)):
            continue
        patch["opportunities"] += 1
        patch["adoptions"] += draft.selected == pair
    totals = sum(by_patch.values(), Counter())
    return {
        "opportunities": totals["opportunities"], "adoptions": totals["adoptions"],
        "rate": totals["adoptions"] / totals["opportunities"] if totals["opportunities"] else None,
        "interval": _wilson(totals["adoptions"], totals["opportunities"]),
        "patches": {patch: {"opportunities": counts["opportunities"], "adoptions": counts["adoptions"]}
                    for patch, counts in sorted(by_patch.items())},
    }


def _patch_mix(opportunities):
    counts = defaultdict(Counter)
    for opportunity in opportunities:
        game = opportunity.draft.window.first
        counts[game.league][game.patch] += 1
    return {league: dict(patches) for league, patches in counts.items()}


def _threshold(summary, minimum, min_adoptions, rate):
    return (summary["opportunities"] >= minimum and summary["adoptions"] >= min_adoptions
            and summary["rate"] >= rate)


def _forecast(pair, opportunities):
    source = _cohort(opportunities["source"], pair)
    target = _cohort(opportunities["target_history"], pair)
    source_alert = _threshold(source, THRESHOLDS["source_min_opportunities"],
                              THRESHOLDS["source_min_adoptions"], THRESHOLDS["source_min_rate"])
    target_supported = target["opportunities"] >= THRESHOLDS["target_history_min_opportunities"]
    novel = target_supported and target["rate"] <= THRESHOLDS["novelty_max_rate"]
    history_alert = _threshold(target, THRESHOLDS["target_history_min_opportunities"],
                               THRESHOLDS["adoption_min_series"], THRESHOLDS["adoption_min_rate"])
    reasons = []
    if not source_alert:
        reasons.append("Recent source evidence below the regional alert rule")
    if not target_supported:
        reasons.append("Target history has fewer than five qualified series")
    elif not novel:
        reasons.append("Target history exceeds the low-uptake threshold")
    if source_alert and novel:
        reasons.append("Recent source signal and low prior LCS uptake")
    return {
        "id": "-".join(map(str, pair)), "pair": list(pair), "source": source, "target_history": target,
        "predicted": source_alert and novel, "forecast_kind": "model-derived", "novel_candidate": novel,
        "predictions": {"regional_transfer": source_alert and novel, "source_only": source_alert,
                        "target_history": history_alert, "never_adopts": False},
        "reasons": reasons,
    }


def freeze_observed(games_path, actions_path):
    """Compute every label using only pre-cutoff series."""
    windows, exclusions = _windows(games_path, "history")
    drafts = _drafts(actions_path, windows, exclusions)
    opportunities, pools = _collect_pools(drafts)
    lcs_clubs = Counter(champion for (league, _), pool in pools.items() if league == "LCS" for champion in pool)
    pool = sorted(champion for champion, clubs in lcs_clubs.items() if clubs >= THRESHOLDS["universe_min_lcs_clubs"])
    if len(pool) < 2:
        raise ValueError("Fewer than two champions met the frozen candidate-universe rule")
    manifest = {
        "method": METHOD, "protocol_sha256": PROTOCOL_SHA256,
        "history_series_ids": sorted(draft.window.first.series_id for draft in drafts),
        "history_exclusions": dict(exclusions),
        "target_pools": {team: sorted(champions) for (league, team), champions in pools.items() if league == "LCS"},
        "source_patch_mix": _patch_mix(opportunities["source"]),
        "target_history_patch_mix": _patch_mix(opportunities["target_history"]),
        "champions_in_universe": len(pool),
        "forecasts": [_forecast(pair, opportunities) for pair in combinations(pool, 2)],
    }
    return {**manifest, "sha256": _digest(manifest)}


def _read_champions(champions_path):
    if champions_path is None:
        return {}
    root = _read(champions_path)
    if not isinstance(root, dict) or not isinstance(root.get("data"), dict):
        raise ValueError("champions.json must be a Riot Data Dragon champion.json file")
    names = {}
    for champion in root["data"].values():
        if not isinstance(champion.get("name"), str):
            raise ValueError("champions.json has a malformed champion name")
        names[_int_field(champion.get("key"))] = champion["name"]
    return names


def _result(summary):
    if summary["opportunities"] < THRESHOLDS["holdout_min_opportunities"]:
        return None
    return _threshold(summary, THRESHOLDS["holdout_min_opportunities"], THRESHOLDS["adoption_min_series"],
                      THRESHOLDS["adoption_min_rate"])


def _highlights(candidates):
    result = []
    order = ("hit", "false_alarm", "miss", "correct_rejection", "unresolved")
    for status in order:
        group = sorted(
            (candidate for candidate in candidates if candidate["status"] == status),
            key=lambda candidate: (
                not candidate["predicted"], -candidate["source"]["adoptions"],
                -candidate["target_holdout"]["adoptions"], candidate["pair"],
            ),
        )
        result.extend(group[:3])
    return result


def _checksum(path):
    sha256 = hashlib.sha256()
    with open(path, "rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


def evaluate_observed(frozen, games_path, actions_path, champions_path=None, *, full=False):
    """Score the frozen league-level predictions, emitting only aggregate results."""
    if frozen.get("method") != METHOD or frozen.get("protocol_sha256") != PROTOCOL_SHA256:
        raise ValueError("Expected the original preregistered transfer forecast manifest")
    if frozen.get("sha256") != _digest({key: value for key, value in frozen.items() if key != "sha256"}):
        raise ValueError("Transfer forecast manifest checksum mismatch")
    windows, exclusions = _windows(games_path, "holdout")
    if set(frozen["history_series_ids"]).intersection(window.first.series_id for window in windows.values()):
        raise ValueError("Historical and holdout series ids overlap")
    drafts = _drafts(actions_path, windows, exclusions)
    pools = {team: frozenset(pool) for team, pool in frozen["target_pools"].items()}
    holdout = [Opportunity(draft, pools.get(draft.actor, frozenset())) for draft in drafts]
    names = _read_champions(champions_path)
    candidate_pairs = {tuple(item["pair"]) for item in frozen["forecasts"]}
    outside_universe = [draft.selected for draft in drafts if draft.selected not in candidate_pairs]
    no_proxy = [item.draft.selected for item in holdout
                if item.draft.selected in candidate_pairs and not item.pool.issuperset(item.draft.selected)]
    source_patches = {patch for league in frozen["source_patch_mix"].values() for patch in league}
    same_patch = [item for item in holdout if item.draft.window.first.patch in source_patches]
    candidates = []
    legal_candidates = []
    for forecast in frozen["forecasts"]:
        pair = tuple(forecast["pair"])
        actual = _cohort(holdout, pair)
        legal = _cohort(holdout, pair, qualified=False)
        outcome = _result(actual)
        candidates.append({
            **forecast, "label": " + ".join(names.get(champion, f"Champion ID {champion}") for champion in pair),
            "pattern": "Second-drafting side's opening double pick", "outcome_kind": "observed",
            "target_holdout": actual, "legal_holdout": legal, "same_patch_holdout": _cohort(same_patch, pair),
            "outcome": outcome, "status": _status(forecast["predicted"], outcome),
        })
        legal_candidates.append({"predictions": forecast["predictions"], "outcome": _result(legal)})
    rate_tests = _test_family(candidates, THRESHOLDS["adoption_min_rate"], THRESHOLDS["alpha"])
    scores = _score(candidates, BASELINES)
    result = {
        "evidence_kind": "observed", "forecast_kind": "model-derived", "playability_kind": "model-derived",
        "method": METHOD, "forecast_sha256": frozen["sha256"], "protocol_sha256": PROTOCOL_SHA256,
        "data_checksums": {"games.csv": _checksum(games_path), "all.inter": _checksum(actions_path)},
        "protocol": {
            "study_id": "lol-draft-lcs-2026-08", "training_start": _utc(TRAINING_START), "cutoff": _utc(CUTOFF),
            "horizon_end": _utc(HORIZON_END), "source_start": _utc(SOURCE_START),
            "target_history_start": _utc(LOCAL_START), "target_region": "LCS", "source_regions": ["LCK", "LPL"],
            "thresholds": THRESHOLDS, "champions_in_universe": frozen["champions_in_universe"],
            "candidate_count": len(candidates),
        },
        "cohorts": {"source": frozen["source_patch_mix"], "target_history": frozen["target_history_patch_mix"],
                    "target_holdout": _patch_mix(holdout), "holdout_series_with_source_patch_overlap": len(same_patch)},
        "candidates": candidates if full else _highlights(candidates), "candidates_are_excerpt": not full,
        "baselines": scores, "legality_only_baselines": _score(legal_candidates, BASELINES),
        "low_local_uptake_baselines": _score([item for item in candidates if item["novel_candidate"]], BASELINES),
        "families": {"holdout_rate": rate_tests},
        "exclusions": {
            "history": frozen["history_exclusions"], "holdout": dict(exclusions),
            "holdout_observations_outside_universe": len(outside_universe),
            "distinct_holdout_pairs_outside_universe": len(set(outside_universe)),
            "holdout_observations_outside_club_proxy": len(no_proxy),
            "distinct_holdout_pairs_outside_club_proxy": len(set(no_proxy)),
        },
        "attribution": ATTRIBUTION, "data_limitations": LIMITATIONS,
    }
    if champions_path is not None:
        result["data_checksums"]["champions.json"] = _checksum(champions_path)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_directory", type=Path, help="Directory containing games.csv and all.inter")
    passes = parser.add_mutually_exclusive_group()
    passes.add_argument("--freeze", action="store_true", help="Emit only the forecast manifest. Keep it local.")
    passes.add_argument("--manifest", type=Path, help="Score a previously frozen forecast manifest")
    parser.add_argument("--full", action="store_true", help="Include every candidate in the output")
    parser.add_argument("--timing", action="store_true", help="Print elapsed time to stderr")
    args = parser.parse_args(argv)
    start = time.perf_counter()
    games = args.data_directory / "games.csv"
    actions = args.data_directory / "all.inter"
    champions = args.data_directory / "champions.json"
    try:
        frozen = _read(args.manifest) if args.manifest else freeze_observed(games, actions)
        result = frozen if args.freeze else evaluate_observed(
            frozen, games, actions, champions if champions.exists() else None, full=args.full,
        )
        print(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        parser.exit(2, f"Transfer input error: {exc}\n")
    if args.timing:
        print(f"Elapsed seconds: {time.perf_counter() - start:.3f}", file=sys.stderr)


if __name__ == "__main__":
    main()
