"""Paired scoring for the two registered Challengers decisions."""

from collections import defaultdict
from random import Random


LEAGUES = ("LCKC", "NACL")
PAIR_CONTROLS = ("club", "local", "foreign", "combined")
DRAFT_CONTROLS = ("field", "team", "role", "comfort")
DRAWS = 40_000
SEED = 172023


def _aggregate(rows, controls):
    hits = dict.fromkeys(("model", *controls), 0)
    for row in rows:
        for method in hits:
            hits[method] += method in row["hits"]
    return {"n": len(rows), "hits": hits}


def _margins(block, controls):
    return tuple(block["hits"]["model"] - block["hits"][m] for m in controls)


def _series_margins(fixture):
    pairs = _aggregate(fixture.get("pairs", []), PAIR_CONTROLS)
    drafts = _aggregate(fixture.get("drafts", []), DRAFT_CONTROLS)
    return (
        pairs["n"],
        *_margins(pairs, PAIR_CONTROLS),
        drafts["n"],
        *_margins(drafts, DRAFT_CONTROLS),
    )


def _bounds(groups, draws):
    strata = [
        [_series_margins(fixture) for fixture in groups[league]] for league in LEAGUES
    ]
    rng = Random(SEED)
    pair_samples = [[] for _ in PAIR_CONTROLS]
    draft_samples = [[] for _ in DRAFT_CONTROLS]
    for _ in range(draws):
        pairs = pair_club = pair_local = pair_foreign = pair_combined = 0
        drafts = draft_field = draft_team = draft_role = draft_comfort = 0
        for stratum in strata:
            size = len(stratum)
            for _ in range(size):
                (
                    count_pairs,
                    club,
                    local,
                    foreign,
                    combined,
                    count_drafts,
                    field,
                    team,
                    role,
                    comfort,
                ) = stratum[rng.randrange(size)]
                pairs += count_pairs
                pair_club += club
                pair_local += local
                pair_foreign += foreign
                pair_combined += combined
                drafts += count_drafts
                draft_field += field
                draft_team += team
                draft_role += role
                draft_comfort += comfort
        if pairs:
            for samples, margin in zip(
                pair_samples, (pair_club, pair_local, pair_foreign, pair_combined)
            ):
                samples.append(margin / pairs)
        if drafts:
            for samples, margin in zip(
                draft_samples, (draft_field, draft_team, draft_role, draft_comfort)
            ):
                samples.append(margin / drafts)

    # 0.625% is 1/160. At 40,000 draws this is the 250th smallest value.
    index = max(0, draws // 160 - 1)
    return tuple(
        {
            method: sorted(values)[index] if len(values) == draws else None
            for method, values in zip(controls, samples)
        }
        for controls, samples in (
            (PAIR_CONTROLS, pair_samples),
            (DRAFT_CONTROLS, draft_samples),
        )
    )


def _gain(margin, n):
    return margin / n if n else None


def _comparisons(pooled, directional, teams, controls, bounds, minimum_percent):
    results = {}
    for method in controls:
        margin = pooled["hits"]["model"] - pooled["hits"][method]
        n = pooled["n"]
        team_gains = {
            team: block["hits"]["model"] - block["hits"][method]
            for team, block in teams.items()
        }
        leave_out = {
            team: _gain(margin - team_gains[team], n - block["n"])
            for team, block in teams.items()
        }
        worst, excluded = min(
            ((value, team) for team, value in leave_out.items() if value is not None),
            default=(None, None),
        )
        lower = bounds[method]
        checks = {
            "minimum": n > 0 and margin * 100 >= n * minimum_percent,
            "direction": all(
                block["hits"]["model"] > block["hits"][method] for block in directional
            ),
            "interval": lower is not None and lower > 0,
        }
        results[method] = {
            "extra": margin,
            "gain": _gain(margin, n),
            "lower": lower,
            "worstLeaveOut": worst,
            "excluded": excluded,
            "leaveOneTeamOut": leave_out,
            "improvingTeams": sum(gain > 0 for gain in team_gains.values()),
            "checks": checks,
            "passes": all(checks.values()),
        }
    return results


def _section(groups, key, controls, bounds, minimum_percent):
    rows_by_league = {
        league: [row for f in group for row in f.get(key, [])]
        for league, group in groups.items()
    }
    rows = [row for league_rows in rows_by_league.values() for row in league_rows]
    pooled = _aggregate(rows, controls)
    leagues = {
        league: _aggregate(league_rows, controls)
        for league, league_rows in rows_by_league.items()
    }
    by_team = defaultdict(list)
    for row in rows:
        by_team[row["team"]].append(row)
    teams = {team: _aggregate(by_team[team], controls) for team in sorted(by_team)}
    directional = list(leagues.values())
    result = {"pooled": pooled, "leagues": leagues}
    if key == "drafts":
        result["later"] = _aggregate(
            [row for row in rows if row["number"] > 1], controls
        )
        result["firstSelection"] = {
            side: _aggregate(
                [row for row in rows if row["redFirst"] is red_first], controls
            )
            for side, red_first in (("blue", False), ("red", True))
        }
        directional.append(result["later"])
    comparisons = _comparisons(
        pooled, directional, teams, controls, bounds, minimum_percent
    )
    result.update(
        comparisons=comparisons, passes=all(c["passes"] for c in comparisons.values())
    )
    return result


def report(fixtures, *, draws=DRAWS):
    """Aggregate per-opportunity hits and resample the same series for both tasks.

    The caller validates the inventory and outcomes. Empty hit lists still count
    toward every method's denominator. Absent groups cannot pass the direction
    check, and a task with a zero denominator in any draw has no bound.
    """
    if type(draws) is not int or draws < 1:
        raise ValueError("draws must be a positive integer")
    groups = {league: [] for league in LEAGUES}
    for fixture in sorted(fixtures, key=lambda f: (f["cutoff"], f["ref"])):
        groups[fixture["league"]].append(fixture)
    pair_bounds, draft_bounds = _bounds(groups, draws)
    return {
        "series": {league: len(group) for league, group in groups.items()},
        "draws": draws,
        "pairs": _section(groups, "pairs", PAIR_CONTROLS, pair_bounds, 2),
        "drafts": _section(groups, "drafts", DRAFT_CONTROLS, draft_bounds, 5),
    }
