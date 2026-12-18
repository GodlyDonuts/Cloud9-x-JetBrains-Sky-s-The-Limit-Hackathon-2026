"""Fetch the public 2025 LCP/LTA South fixture projection using curl.

The resulting adaptation credits Leaguepedia contributors under CC BY-SA 3.0.
See docs/CLOSING_CALENDAR.md for scope, changes and links.
"""

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
from time import sleep
from urllib.parse import urlencode

API = "https://lol.fandom.com/api.php"
EVENTS = {
    "LCP": {
        "Season Kickoff": 65,
        "Season Kickoff Qualifying Series": 25,
        "Mid Season": 68,
        "Mid Season Qualifying Series": 28,
        "Season Finals": 57,
        "Season Finals Playoffs": 31,
    },
    "LTA South": {
        "Split 1": 30,
        "Split 2": 68,
        "Split 2 Playoffs": 29,
        "Split 3": 67,
    },
}
FIELDS = {
    "G.GameId": "game_id",
    "M.MatchId": "series_id",
    "M.OverviewPage": "event",
    "M.DateTime_UTC": "start_utc",
    "M.HasTime": "has_time",
    "M.IsFlexibleStart": "flexible_start",
    "M.Team1": "team_1",
    "M.Team2": "team_2",
    "G.Blue": "blue",
    "G.Red": "red",
    "G.N_GameInMatch": "game_number",
    "M.BestOf": "best_of",
    "M.IsTiebreaker": "tiebreaker",
    "M.IsNullified": "nullified",
    "G.IsChronobreak": "chronobreak",
    "G.IsRemake": "remake",
    "M.Team1Advantage": "team_1_advantage",
    "M.Team2Advantage": "team_2_advantage",
}
FLAGS = ("tiebreaker", "nullified", "chronobreak", "remake")


def fetch_league(league, phases):
    events = ", ".join(f"'{league}/2025 Season/{phase}'" for phase in phases)
    params = {
        "action": "cargoquery",
        "tables": "MatchScheduleGame=G,MatchSchedule=M",
        "join_on": "G.MatchId=M.MatchId",
        "fields": ",".join(f"{field}={alias}" for field, alias in FIELDS.items()),
        "where": f"M.OverviewPage IN ({events})",
        "order_by": "M.DateTime_UTC ASC,G.MatchId ASC,G.N_GameInMatch ASC,G.GameId ASC",
        "limit": 500,
        "format": "json",
    }
    url = API + "?" + urlencode(params)
    for delay in (10, 30, 60, 0):
        body = subprocess.check_output(["curl", "-fsS", "--max-time", "30", url])
        result = json.loads(body)
        if result.get("error", {}).get("code") != "ratelimited" or not delay:
            break
        sleep(delay)
    if "cargoquery" not in result or len(result["cargoquery"]) >= params["limit"]:
        raise ValueError(
            f"Unusable Cargo response for {league}, error {result.get('error')}"
        )
    return [entry["title"] for entry in result["cargoquery"]]


def normalize(raw, league):
    timestamp = datetime.strptime(raw["start_utc"], "%Y-%m-%d %H:%M:%S")
    timestamp = (
        timestamp.replace(tzinfo=timezone.utc).isoformat().replace("+00:00", "Z")
    )
    row = {
        "league": league,
        "event": raw["event"],
        "game_id": raw["game_id"],
        "series_id": raw["series_id"],
        "scheduled_series_start_utc": timestamp,
        "start_has_time": raw["has_time"] == "1",
        "flexible_start": raw["flexible_start"] == "1",
        "game_number": int(raw["game_number"]),
        "best_of": int(raw["best_of"]),
        "series_team_1": raw["team_1"],
        "series_team_2": raw["team_2"],
        "first_pick_team": raw["blue"],
        "second_pick_team": raw["red"],
        "flags": [flag for flag in FLAGS if raw[flag] == "1"],
        "series_game_advantage": [
            int(raw["team_1_advantage"] or 0),
            int(raw["team_2_advantage"] or 0),
        ],
    }
    if not (raw["blue"] and raw["red"] and raw["blue"] != raw["red"]):
        row["flags"].append("seat_team_missing")
    elif {raw["blue"], raw["red"]} != {raw["team_1"], raw["team_2"]}:
        row["flags"].append("seat_team_disagreement")
    return row


def audit(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["series_id"]].append(row)
    exceptions = defaultdict(list)
    swaps = 0
    lengths = Counter()
    for series, games in groups.items():
        first = games[0]
        numbers = [row["game_number"] for row in games]
        if numbers != list(range(1, len(games) + 1)):
            exceptions["noncontiguous"].append(series)
        if len({row["scheduled_series_start_utc"] for row in games}) != 1:
            exceptions["mixed_cutoffs"].append(series)
        if len({row["best_of"] for row in games}) != 1:
            exceptions["mixed_best_of"].append(series)
        if not first["best_of"] // 2 + 1 <= len(games) <= first["best_of"]:
            exceptions["outside_best_of_bounds"].append(series)
        if any(
            game["first_pick_team"] != first["first_pick_team"] for game in games[1:]
        ):
            swaps += 1
        lengths[f"Bo{first['best_of']}/{len(games)} maps"] += 1
    counts = Counter(row["best_of"] for row in rows)
    starts = Counter(
        games[0]["scheduled_series_start_utc"] for games in groups.values()
    )
    return {
        "maps": len(rows),
        "series": len(groups),
        "maps_by_best_of": dict(sorted(counts.items())),
        "series_by_length": dict(sorted(lengths.items())),
        "maps_by_sequence": dict(
            sorted(Counter(row["game_number"] for row in rows).items())
        ),
        "events": dict(Counter(row["event"] for row in rows)),
        "missing_start_times": sum(not row["start_has_time"] for row in rows),
        "flexible_start_maps": sum(row["flexible_start"] for row in rows),
        "first_scheduled_utc": rows[0]["scheduled_series_start_utc"],
        "last_scheduled_utc": rows[-1]["scheduled_series_start_utc"],
        "series_with_shared_utc_start": sum(
            count for count in starts.values() if count > 1
        ),
        "series_with_side_swaps": swaps,
        "flagged_map_ids": {
            flag: [row["game_id"] for row in rows if flag in row["flags"]]
            for flag in (*FLAGS, "seat_team_missing", "seat_team_disagreement")
        },
        "series_with_games_advantage": sorted(
            {row["series_id"] for row in rows if any(row["series_game_advantage"])}
        ),
        "series_exceptions": dict(exceptions),
    }


def write_json(path, value):
    path.write_text(
        json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="outside the repository")
    output = parser.parse_args().directory
    output.mkdir(exist_ok=True, parents=True)
    rows = []
    for league, events in EVENTS.items():
        entries = fetch_league(league, events)
        expected = {
            f"{league}/2025 Season/{phase}": count for phase, count in events.items()
        }
        observed = Counter(entry["event"] for entry in entries)
        if expected != dict(observed):
            raise ValueError(f"Fixture counts drifted for {league}: {dict(observed)}")
        rows.extend(normalize(raw, league) for raw in entries)
    rows.sort(
        key=lambda row: (
            row["league"],
            row["scheduled_series_start_utc"],
            row["series_id"],
            row["game_number"],
            row["game_id"],
        )
    )
    if len({row["game_id"] for row in rows}) != len(rows):
        raise ValueError("Duplicate game IDs")
    path = output / "fixtures.json"
    write_json(path, rows)
    stats = {
        league: audit([row for row in rows if row["league"] == league])
        for league in EVENTS
    }
    stats["fixtures_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    write_json(output / "audit.json", stats)


if __name__ == "__main__":
    main()
