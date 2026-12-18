"""Audit a three-entry player pool review at turn 12 with local ChainCC data."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from fractions import Fraction
from heapq import heappop, heappush
import json
from pathlib import Path
from random import Random
from statistics import mean, median

from .draft import ARCHIVE, PICKS, SEATS, assignments, completions, picks
from .players import PLAYERS
from .reserve_forecast import (
    FILES, HISTORY_START, TEAM_FIELDS, PLAYER_FIELDS, fixture_for, provenance, scoped_rows,
)
from .role_transfer import Draft, EMBARGO, ROLES, file_sha256, group_series, validate_draft

END = datetime(2026, 12, 18)
RECENT = timedelta(days=56)
COHORTS = {
    "main": frozenset(("LCS", "LCK", "LPL", "LEC")),
    "external": frozenset(("LCP", "CBLOL")),
}
EVALUATION_START = {league: datetime(2026, 9 if league in COHORTS["main"] else 6, 1)
                    for group in COHORTS.values() for league in group}
METHODS = ("baseline", "role_availability", "domestic_meta", "recent_start", "full")
SHORTLISTS = METHODS[1:-1]
BUDGET = 3
LAB_ROLES = dict(zip(ROLES, ("Bot", "Jungle", "Mid", "Support", "Top")))
PROTOCOL = Path(__file__).resolve().parents[1] / "docs/REVIEW_PROTOCOL.md"


@dataclass(frozen=True)
class Prefix:
    opened: tuple[str, ...]
    denied: frozenset[str]


@dataclass(frozen=True)
class Map:
    draft: Draft
    rows: tuple[dict, ...]


@dataclass(frozen=True)
class SeatScore:
    seat: str
    roster: str
    lineup_changed: bool
    opener_assignment: bool
    counts: tuple[int, ...]
    covered: tuple[bool, ...]
    approvals: tuple[int, ...]
    miss_reasons: tuple[str, ...] = ()
    example: dict | None = None


def choices(row, kind, begin=1, end=6):
    return tuple(row[f"{kind}{i}"] for i in range(begin, end))


def phase_one(row, kind):
    return frozenset(choices(row, kind, end=4)) - {""}


def crosscheck(rows_by_id):
    result = Counter(maps=len(ARCHIVE))
    for old in ARCHIVE:
        game_id = PLAYERS[f"{old['series']}/{old['game']}"]["ref"]
        rows = rows_by_id.get(game_id, ())
        first = next((r for r in rows if r["first_pick"] == "TRUE"), None)
        second = next((r for r in rows if r["first_pick"] == "FALSE"), None)
        if not (
            len(rows) == 2 and first and second
            and old["first"] == first["team_name"]
            and old["second"] == second["team_name"]
            and old["side"] == first["side"].lower()
            and old["game"] == int(first["game_number"])
            and old["patch"] == "2" + first["patch"][1:]
        ):
            result["identity_mismatches"] += 1
            continue
        result["joined"] += 1
        result["minute_timestamp_mismatches"] += old["at"] != first["date"][:16]
        trustworthy = True
        for seat, row in zip("FS", (first, second)):
            prior = picks(old["actions"], seat)
            bans = tuple(c for i, c in enumerate(old["actions"][:6])
                         if SEATS[i] == seat and i not in PICKS)
            checks = {
                "all_pick_set_mismatches": set(prior) != set(choices(row, "pick")),
                "ordered_pick_mismatches": tuple(prior) != choices(row, "pick"),
                "phase_one_ban_mismatches": set(bans) != phase_one(row, "ban"),
                "phase_one_pick_mismatches": set(prior[:3]) != phase_one(row, "pick"),
            }
            for name, mismatch in checks.items():
                result[name] += mismatch
            if any(mismatch for name, mismatch in checks.items() if name != "ordered_pick_mismatches"):
                trustworthy = False
                result[f"{seat}_partition_mismatches"] += 1
        result["untrustworthy_maps"] += not trustworthy
    if (
        result["joined"] * 100 < 90 * result["maps"]
        or any(result[f"{seat}_partition_mismatches"] * 100 > 2 * result["joined"] for seat in "FS")
    ):
        raise ValueError(f"Earlier LCS draft order proxy failed the protocol gate: {dict(result)}")
    for seat in "FS":
        result[f"{seat}_partition_mismatches"] += 0
    return dict(result)


def read_data(directory):
    leagues = frozenset().union(*COHORTS.values())
    team_rows = defaultdict(list)
    for row in scoped_rows(directory / FILES["teams"][0], leagues, HISTORY_START, END,
                           (*TEAM_FIELDS, "first_pick")):
        team_rows[row["game_id"]].append(row)
    order_check = crosscheck(team_rows)
    coverage = {league: Counter() for league in sorted(leagues)}
    fixtures = []
    for game_id, rows in team_rows.items():
        info = coverage[rows[0]["league"]]
        info["indexed_games"] += 1
        info["indexed_evaluation_games"] += datetime.fromisoformat(rows[0]["date"]) >= EVALUATION_START[rows[0]["league"]]
        fixtures.append(fixture_for(game_id, rows))
    groups, invalid = group_series(fixtures)
    accepted = []
    for series_list, kind in ((groups, "boundary"), (invalid, "invalid_fixture")):
        for series in series_list:
            info = coverage[series.first.league]
            if kind == "boundary" and series.in_window(HISTORY_START, END):
                accepted.append(series)
            else:
                record_exclusion(info, kind, series)
    ids = {game.game_id for series in accepted for game in series.games}
    player_rows = defaultdict(list)
    for row in scoped_rows(directory / FILES["players"][0], leagues, HISTORY_START, END, PLAYER_FIELDS):
        if row["game_id"] in ids:
            player_rows[row["game_id"]].append(row)
    observations = defaultdict(list)
    for series in accepted:
        info = coverage[series.first.league]
        maps = []
        locked = set()
        for fixture in series.games:
            rows = team_rows[fixture.game_id]
            sides_valid = sorted(r["first_pick"] for r in rows) == ["FALSE", "TRUE"]
            draft = validate_draft(fixture, rows, player_rows[fixture.game_id])
            if not draft or not sides_valid:
                record_exclusion(info, "invalid_draft", series)
                break
            all_picks = {pick.champion for pick in draft.picks}
            if locked.intersection(all_picks | draft.bans):
                record_exclusion(info, "invalid_locks", series)
                break
            maps.append(Map(draft, tuple(rows)))
            locked.update(all_picks)
        else:
            info["accepted_games"] += len(maps)
            info["accepted_series"] += 1
            observations[series.first.league].append(maps)
    return observations, coverage, order_check


def record_exclusion(info, reason, series):
    info[f"{reason}_games"] += len(series.games)
    info[f"{reason}_series"] += 1
    info[f"{reason}_evaluation_games"] += sum(g.date >= EVALUATION_START[g.league] for g in series.games)


class History:
    def __init__(self):
        self.rosters = {}
        self.team_starts = Counter()
        self.latest_start = {}
        self.meta_series = defaultdict(list)

    def add(self, games):
        seen = set()
        for game in games:
            draft = game.draft
            date = draft.fixture.date
            for team, lineup in draft.lineups.items():
                previous = self.rosters.get(team)
                if previous is None or previous[0] < date:
                    self.rosters[team] = (date, lineup)
            for pick in draft.picks:
                key = pick.champion, pick.role
                player = draft.lineups[pick.team][ROLES.index(pick.role)]
                self.team_starts[pick.team, pick.champion] += 1
                player_key = pick.team, player, *key
                self.latest_start[player_key] = max(date, self.latest_start.get(player_key, date))
                seen.add(key)
        start = games[0].draft.fixture.date
        for key in seen:
            self.meta_series[key].append(start)

    def pools(self, team, lineup, opened):
        baseline = {role: set() for role in ROLES}
        full = {role: set() for role in ROLES}
        dates = {}
        for current, player, champion, role in self.latest_start:
            if current == team and player == lineup[ROLES.index(role)]:
                full[role].add(champion)
                dates[champion, role] = self.latest_start[current, player, champion, role]
                if self.team_starts[team, champion] >= 2 or champion in opened:
                    baseline[role].add(champion)
        return baseline, full, dates

    def meta(self, entries, date):
        return {entry: sum(start >= date - RECENT for start in self.meta_series.get(entry, ()))
                for entry in entries}


def lab_pool(pool):
    return {LAB_ROLES[role]: champions for role, champions in pool.items()}


def approve(prefix, baseline, full, recency, meta, method):
    """Return the reviewed pool and the ordered approvals from prefix-only evidence."""
    reviewed = {role: set(baseline[role]) for role in ROLES}
    residual = {frozenset(role for role in ROLES if LAB_ROLES[role] not in mapping)
                for mapping in assignments(prefix.opened, lab_pool(baseline))}
    available_roles = Counter(role for pair in residual for role in pair)
    candidates = {
        (c, role) for role in available_roles
        for c in full[role] - baseline[role] - prefix.denied
    }
    ordered = []
    for _ in range(min(BUDGET, len(candidates))):
        def rank(entry):
            _, role = entry
            meta_rank = (-meta[entry], -recency[entry].toordinal(),
                         -recency[entry].hour, -recency[entry].minute,
                         -recency[entry].second, -recency[entry].microsecond)
            if method == "role_availability":
                scarcity = Fraction(available_roles[role], 1 + len(reviewed[role] - prefix.denied))
                return (-scarcity, *meta_rank, entry)
            if method == "recent_start":
                return (*meta_rank[1:], meta_rank[0], entry)
            return (*meta_rank, entry)

        entry = min(candidates, key=rank)
        champion, role = entry
        reviewed[role].add(champion)
        candidates.remove(entry)
        ordered.append(entry)
    return reviewed, ordered


def score_seat(history, game, row, prefix, freeze):
    team = row["team_id"]
    side = row["side"].lower()
    latest = history.rosters.get(team)
    roster = (
        "missing" if latest is None else "stale" if latest[0] < freeze - RECENT
        else "duplicate" if len(set(latest[1])) != len(ROLES) else "ok"
    )
    if roster != "ok":
        return SeatScore(side, roster, False, False, (), (), ())
    lineup = latest[1]
    baseline, full, dates = history.pools(team, lineup, prefix.opened)
    eligible = {(c, role) for role in ROLES for c in full[role] - baseline[role] - prefix.denied}
    meta = history.meta(eligible, freeze)
    methods = {method: approve(prefix, baseline, full, dates, meta, method)
               for method in SHORTLISTS}
    pools = [baseline, *(pool for pool, _ in methods.values()), full]
    pairs = [completions(prefix.opened, lab_pool(pool), prefix.denied) for pool in pools]
    finish = tuple(sorted(choices(row, "pick", begin=4)))
    covered = tuple(finish in p for p in pairs)
    assigned = any(assignments(prefix.opened, lab_pool(baseline)))
    reasons = []
    example = None
    if not covered[-1]:
        actual_roles = {p.champion: p.role for p in game.draft.picks if p.team == team}
        anywhere = set.union(*full.values())
        if not assigned:
            reasons.append("opener_no_assignment")
        if set(finish) - anywhere:
            reasons.append("final_champion_no_player_evidence")
        if any(c in anywhere and c not in full[actual_roles[c]] for c in finish):
            reasons.append("final_champion_unseen_in_observed_role")
        if assigned and set(finish) <= anywhere:
            reasons.append("residual_role_conflict")
        example = {
            "date": game.draft.fixture.date.date().isoformat(),
            "league": game.draft.fixture.league,
            "side": side,
            "opener": sorted(prefix.opened),
            "finish": finish,
            "reasons": reasons,
        }
    return SeatScore(side, roster, lineup != game.draft.lineups[team], assigned,
                     tuple(map(len, pairs)), covered,
                     tuple(len(entries) for _, entries in methods.values()), tuple(reasons), example)


def audit_league(observations, coverage):
    history = History()
    waiting = []
    scored = []
    for games in observations:
        first = games[0].draft.fixture
        while waiting and waiting[0][0] < first.date:
            _, _, earlier = heappop(waiting)
            history.add(earlier)
        if first.date >= EVALUATION_START[first.league]:
            scores = []
            locked = set()
            for game in games:
                a, b = game.rows
                for row, other in ((a, b), (b, a)):
                    denied = (phase_one(row, "pick") | phase_one(other, "pick")
                              | phase_one(row, "ban") | phase_one(other, "ban") | locked)
                    prefix = Prefix(choices(row, "pick", end=4), frozenset(denied))
                    scores.append(score_seat(history, game, row, prefix, first.date))
                locked.update(pick.champion for pick in game.draft.picks)
            coverage["evaluated_games"] += len(games)
            coverage["evaluated_series"] += 1
            scored.append(scores)
        heappush(waiting, (games[-1].draft.fixture.date + EMBARGO, first.game_id, games))
    return scored


def fraction(numerator, denominator):
    return numerator / denominator if denominator else None


def summarize(series_groups):
    seats = [seat for series in series_groups for seat in series]
    eligible = [seat for seat in seats if seat.roster == "ok"]
    baseline_misses = sum(not seat.covered[0] for seat in eligible)
    full_rescues = sum(not seat.covered[0] and seat.covered[-1] for seat in eligible)
    full_added = sum(seat.counts[-1] - seat.counts[0] for seat in eligible)
    methods = {}
    for i, method in enumerate(METHODS):
        added = [seat.counts[i] - seat.counts[0] for seat in eligible]
        rescues = sum(not seat.covered[0] and seat.covered[i] for seat in eligible)
        methods[method] = {
            "covered": sum(seat.covered[i] for seat in eligible),
            "pairs": sum(seat.counts[i] for seat in eligible),
            "zero_pair_seats": sum(not seat.counts[i] for seat in eligible),
            "rescues": rescues,
            "rescue_fraction": fraction(rescues, full_rescues),
            "all_miss_rescue_fraction": fraction(rescues, baseline_misses),
            "added_pairs": sum(added),
            "added_pairs_fraction": fraction(sum(added), full_added),
            "mean_added_pairs": mean(added) if added else None,
            "median_added_pairs": median(added) if added else None,
        }
        if method in SHORTLISTS:
            methods[method]["approvals"] = sum(seat.approvals[i - 1] for seat in eligible)
    reason_counts = Counter(reason for seat in eligible for reason in seat.miss_reasons)
    examples = {}
    for seat in eligible:
        if seat.example:
            for reason in seat.miss_reasons:
                examples.setdefault(reason, seat.example)
    return {
        "seats": len(seats),
        "seats_by_side": dict(Counter(seat.seat for seat in seats)),
        "roster_evaluable": len(eligible),
        "roster_abstentions": dict(Counter(seat.roster for seat in seats if seat.roster != "ok")),
        "lineup_disagreement": sum(seat.lineup_changed for seat in eligible),
        "opener_abstentions": sum(not seat.opener_assignment for seat in eligible),
        "baseline_misses": baseline_misses,
        "full_rescues": full_rescues,
        "full_added_pairs": full_added,
        "miss_diagnostics": dict(reason_counts),
        "examples": list({json.dumps(example, sort_keys=True): example for example in examples.values()}.values()),
        "methods": methods,
    }


def primary_cluster(series):
    eligible = [s for s in series if s.roster == "ok"]
    return (
        sum(not s.covered[0] and s.covered[1] for s in eligible),
        sum(not s.covered[0] and s.covered[-1] for s in eligible),
        sum(s.counts[1] - s.counts[0] for s in eligible),
        sum(s.counts[-1] - s.counts[0] for s in eligible),
    )


def intervals(leagues, replicates=2000):
    rng = Random(31206)
    strata = [[primary_cluster(series) for series in groups] for _, groups in sorted(leagues.items())]
    rescue_samples = []
    cost_samples = []
    for _ in range(replicates):
        draw = [rng.choice(stratum) for stratum in strata for _ in stratum]
        rescued, rescue_total, added, added_total = (sum(x) for x in zip(*draw)) if draw else (0,) * 4
        if rescue_total:
            rescue_samples.append(rescued / rescue_total)
        if added_total:
            cost_samples.append(added / added_total)
    result = {}
    for name, samples in (("rescue_fraction", rescue_samples), ("added_pairs_fraction", cost_samples)):
        samples.sort()
        result[name] = {
            "replicates": len(samples),
            "lower95": percentile(samples, 0.025),
            "upper95": percentile(samples, 0.975),
        }
    return result


def percentile(ordered, quantile):
    if not ordered:
        return None
    point = (len(ordered) - 1) * quantile
    index = int(point)
    next_value = ordered[min(index + 1, len(ordered) - 1)]
    return ordered[index] + (next_value - ordered[index]) * (point - index)


def primary_summary(summary, leagues):
    proposal = summary["methods"]["role_availability"]
    rescued = proposal["rescues"]
    added = proposal["added_pairs"]
    if summary["full_rescues"] < 20 or not summary["full_added_pairs"]:
        status = "inconclusive"
    elif 4 * rescued >= summary["full_rescues"] and 4 * added <= summary["full_added_pairs"]:
        status = "pass"
    else:
        status = "fail"
    dominated = []
    for method in SHORTLISTS[1:]:
        alternate = summary["methods"][method]
        better_recovery = alternate["rescues"] >= rescued
        lower_cost = alternate["added_pairs"] <= added
        distinct = alternate["rescues"] > rescued or alternate["added_pairs"] < added
        if better_recovery and lower_cost and distinct:
            dominated.append(method)
    return {"status": status, "dominated_by": dominated, "intervals": intervals(leagues)}


def build(directory):
    source = provenance(directory)
    source["adaptation"] = "MĒTIS joins public roster and draft records and scores simulated pool revisions."
    source["protocol_sha256"] = file_sha256(PROTOCOL)
    series, coverage, crosscheck_result = read_data(directory)
    result = {
        "schema": "metis-review-budget-v1",
        "label": "Model-derived review audit scored against observed drafts",
        "turn": 12,
        "approvals_per_seat": BUDGET,
        "provenance": source,
        "order_crosscheck": crosscheck_result,
        "cohorts": {},
    }
    for cohort, leagues in COHORTS.items():
        data = {league: audit_league(series[league], coverage[league]) for league in sorted(leagues)}
        summary = summarize([group for groups in data.values() for group in groups])
        result["cohorts"][cohort] = {
            "start": min(EVALUATION_START[league] for league in leagues).date().isoformat(),
            "end_exclusive": END.date().isoformat(),
            "summary": summary,
            "primary": primary_summary(summary, data),
            "leagues": {league: {"source_coverage": dict(coverage[league]), **summarize(groups)}
                        for league, groups in data.items()},
        }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Local directory with the two pinned ChainCC snapshots")
    args = parser.parse_args()
    print(json.dumps(build(args.directory), indent=2, sort_keys=True, ensure_ascii=False))


if __name__ == "__main__":
    main()
