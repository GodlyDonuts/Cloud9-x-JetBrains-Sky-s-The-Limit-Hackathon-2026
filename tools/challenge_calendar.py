"""Verify the pinned 2026 LCK CL and NACL fixtures using schedule metadata."""

import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime, timedelta
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess
import unicodedata
from urllib.parse import urlencode

from metis.role_transfer import file_sha256, object_sha256

API = "https://lol.fandom.com/api.php"
CALENDARS = {
    "LCKC": ("LCK CL", "819f3f8c44cd05e38e0bca13f074e29cb6d314531e942a0558e34ba2a2dc66f9"),
    "NACL": (
        "North American Challengers League",
        "8e31b6d6b591e444734e44204e55382bdec0864c2a77af6f69a9cac602584c94",
    ),
}
# Map count, ChainCC split label, ChainCC playoff flag.
STAGES = {
    "LCKC": {
        "Kickoff": (117, "Kickoff", "FALSE"),
        "Rounds 1-2": (221, "Rounds 1-2", "FALSE"),
        "Rounds 3-4": (102, "Rounds 3-4", "FALSE"),
        "Season Play-In": (11, "Rounds 3-4", "TRUE"),
        "Season Playoffs": (40, "Rounds 3-4", "TRUE"),
    },
    "NACL": {
        "Spring Season": (103, "Spring", "FALSE"),
        "Spring Playoffs": (37, "Spring", "TRUE"),
        "Summer Promotion": (27, "", "FALSE"),
        "Summer Season": (67, "Summer", "FALSE"),
        "Summer Playoffs": (47, "Summer", "TRUE"),
    },
}
EXCLUDED_EVENT = "North American Challengers League/2026 Season/Summer Promotion"
TEAM_FILE = "chaincc-teams-2026.csv.gz"
TEAM_SHA256 = "8890fff677c1e7d657d137906bc156da407bb192059b770af4ddf168ff2f3823"
INVENTORY_SHA256 = "3741758cb473930578dc2c4edbd303beb29e3da9b6db4e151cc1087075d5caec"
# Use the same schedule-only projection and order as the original Cargo snapshot.
CARGO_FIELDS = {
    "M.OverviewPage": "event", "G.GameId": "game_id", "G.N_GameInMatch": "n",
    "M.MatchId": "series", "M.BestOf": "bo", "M.DateTime_UTC": "utc",
    "M.HasTime": "timed", "M.Team1": "t1", "M.Team2": "t2",
    "G.Blue": "blue", "G.Red": "red", "M.IsNullified": "nullified",
    "M.IsTiebreaker": "tiebreaker", "G.IsChronobreak": "chronobreak",
    "G.IsRemake": "remake",
}
TEAM_FIELDS = (
    "game_id", "league", "year", "date", "game_number", "side", "team_name",
    "opponent_team_name", "first_pick", "team_id", "split", "playoffs",
)
ALIASES = {
    "brionchallengers": "hanjinbrionchallengers",
    "drxchallengers": "kiwoomdrxchallengers",
    "lotusnorthamericanteam": "lotus",
}
FLAGS = ("nullified", "tiebreaker", "chronobreak", "remake")
MAX_DELAY = timedelta(hours=10)


def stage_paths(league):
    name, _ = CALENDARS[league]
    return {
        f"{name}/2026 Season/{phase}": metadata
        for phase, metadata in STAGES[league].items()
    }


def pinned(path, digest):
    if file_sha256(path) != digest:
        raise ValueError(f"Snapshot checksum mismatch for {path.name}. Expected {digest}.")


def calendar_path(directory, league):
    name, _ = CALENDARS[league]
    return directory / f"{name.replace(' ', '-')}-2026.json"


def fetch_missing(directory):
    directory.mkdir(parents=True, exist_ok=True)
    for league, (_, digest) in CALENDARS.items():
        path = calendar_path(directory, league)
        if path.exists():
            pinned(path, digest)
            continue
        event_names = ", ".join(f"'{event}'" for event in stage_paths(league))
        fields = ",".join(f"{column}={alias}" for column, alias in CARGO_FIELDS.items())
        params = {
            "action": "cargoquery",
            "format": "json",
            "limit": "499",
            "offset": 0,
            "tables": "MatchScheduleGame=G,MatchSchedule=M",
            "join_on": "G.MatchId=M.MatchId",
            "fields": fields,
            "where": f"M.OverviewPage IN ({event_names})",
            "order_by": "M.DateTime_UTC ASC,G.MatchId ASC,G.N_GameInMatch ASC,G.GameId ASC",
        }
        body = subprocess.check_output(
            ["curl", "-fsS", "--max-time", "30", API + "?" + urlencode(params)]
        )
        entries = json.loads(body).get("cargoquery")
        if entries is None or len(entries) >= 499:
            raise ValueError(f"Unusable Cargo response for {league}.")
        content = json.dumps([entry["title"] for entry in entries]).encode("utf-8")
        # Write only if the live result reproduces the exact frozen input.
        if hashlib.sha256(content).hexdigest() != digest:
            raise ValueError(f"Live Cargo data differs from pinned {path.name}. Expected {digest}.")
        path.write_bytes(content)


def canonical_name(value):
    ascii_name = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    name = re.sub("[^a-z0-9]", "", ascii_name.lower())
    return ALIASES.get(name, name)


def calendar_time(value):
    timestamp = datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
    if timestamp.year != 2026:
        raise ValueError(f"Timestamp outside the 2026 calendar. Found {value}.")
    return timestamp


def read_schedule(directory):
    schedule = {}
    for league, (_, digest) in CALENDARS.items():
        path = calendar_path(directory, league)
        pinned(path, digest)
        rows = json.loads(path.read_text(encoding="utf-8"))
        expected = {stage: metadata[0] for stage, metadata in stage_paths(league).items()}
        if Counter(row["event"] for row in rows) != expected:
            raise ValueError(f"Stage coverage mismatch for {league}.")
        for row in rows:
            ref = row["game_id"]
            if not ref or ref in schedule or not row["series"]:
                raise ValueError(f"Missing or duplicate public fixture ID for {ref}.")
            if row["timed"] != "1" or any(row[flag] not in ("", "0") for flag in FLAGS):
                raise ValueError(f"Disputed or untimed fixture {ref}.")
            teams = {canonical_name(row["t1"]), canonical_name(row["t2"])}
            sides = {side: canonical_name(row[side.lower()]) for side in ("Blue", "Red")}
            if "" in teams or len(teams) != 2 or set(sides.values()) != teams:
                raise ValueError(f"Invalid side assignments for public map {ref}.")
            schedule[ref] = {
                "row": row, "league": league, "teams": frozenset(teams), "sides": sides,
                "number": int(row["n"]), "at": calendar_time(row["utc"]),
            }
    return schedule


def read_team_metadata(path):
    pinned(path, TEAM_SHA256)
    maps = defaultdict(list)
    with gzip.open(path, "rt", encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream)
        header = next(reader)
        columns = {field: header.index(field) for field in TEAM_FIELDS}
        for line in reader:
            if line[columns["league"]] in CALENDARS:
                row = {field: line[index] for field, index in columns.items()}
                maps[row["game_id"]].append(row)
    return maps


def map_metadata(ref, rows):
    if (
        not ref or len(rows) != 2 or {row["side"] for row in rows} != {"Blue", "Red"}
        or {row["first_pick"] for row in rows} != {"TRUE", "FALSE"}
        or {row["year"] for row in rows} != {"2026"}
        or any(
            rows[0][key] != rows[1][key]
            for key in ("league", "date", "game_number", "split", "playoffs")
        )
    ):
        raise ValueError(f"Invalid team metadata for map {ref}.")
    first, second = sorted(rows, key=lambda row: row["first_pick"], reverse=True)
    sides = {row["side"]: canonical_name(row["team_name"]) for row in rows}
    teams = frozenset(sides.values())
    if (
        len(teams) != 2 or "" in teams
        or canonical_name(first["opponent_team_name"]) != sides[second["side"]]
        or canonical_name(second["opponent_team_name"]) != sides[first["side"]]
    ):
        raise ValueError(f"Invalid opponent names for map {ref}.")
    return first, second, sides, teams


def join(schedule, observed):
    lookup = defaultdict(list)
    for public, entry in schedule.items():
        key = (entry["league"], entry["teams"], entry["number"])
        lookup[key].append(public)

    used = set()
    fixtures = {}
    for ref, rows in observed.items():
        first, second, sides, teams = map_metadata(ref, rows)
        league = first["league"]
        number = int(first["game_number"])
        at = calendar_time(first["date"])
        candidates = [
            public for public in lookup[(league, teams, number)]
            if abs(at - schedule[public]["at"]) < MAX_DELAY
        ]
        if len(candidates) != 1 or candidates[0] in used:
            raise ValueError(f"No unique unused scheduled map for {ref}.")
        (public,) = candidates
        used.add(public)
        entry = schedule[public]
        row = entry["row"]
        _, split, playoffs = stage_paths(league)[row["event"]]
        if first["split"] != split or first["playoffs"] != playoffs:
            raise ValueError(f"Stage disagreement for map {ref}.")
        if sides != entry["sides"]:
            raise ValueError(f"Side disagreement for map {ref}.")
        if row["event"] == EXCLUDED_EVENT:
            continue
        if not first["team_id"] or not second["team_id"] or first["team_id"] == second["team_id"]:
            raise ValueError(f"Missing or duplicated team ID for retained map {ref}.")

        scheduled = entry["at"].isoformat()
        identity = {
            "ref": row["series"], "league": league, "event": row["event"],
            "best": int(row["bo"]), "scheduled": scheduled,
        }
        fixture = fixtures.setdefault(row["series"], {**identity, "maps": []})
        if any(fixture[key] != value for key, value in identity.items()):
            raise ValueError(f"Mixed fixture metadata for {row['series']}.")
        fixture["maps"].append(
            {
                "ref": ref, "public": public, "number": number,
                "first": first["team_id"], "second": second["team_id"],
                "redFirst": first["side"] == "Red", "at": at.isoformat(),
            }
        )

    if used != set(schedule):
        raise ValueError(f"{len(set(schedule) - used)} schedule maps lack team rows.")
    return [complete_fixture(fixture) for fixture in fixtures.values()]


def complete_fixture(fixture):
    maps = sorted(fixture["maps"], key=lambda game: game["number"])
    count = len(maps)
    best = fixture["best"]
    opponents = {tuple(sorted((game["first"], game["second"]))) for game in maps}
    stamps = [game["at"] for game in maps]
    if (
        best not in (3, 5) or not best // 2 + 1 <= count <= best
        or [game["number"] for game in maps] != list(range(1, count + 1))
        or len(opponents) != 1 or stamps != sorted(set(stamps))
    ):
        raise ValueError(f"Incomplete or inconsistent fixture {fixture['ref']}.")
    return {**fixture, "cutoff": min(fixture["scheduled"], stamps[0]), "maps": maps}


def inventory(directory: Path, snapshots: Path) -> list[dict]:
    """Return the verified schedule-only inventory ordered by cutoff and fixture ID."""
    fixtures = join(read_schedule(directory), read_team_metadata(snapshots / TEAM_FILE))
    rows = sorted(fixtures, key=lambda fixture: (fixture["cutoff"], fixture["ref"]))
    if object_sha256(rows) != INVENTORY_SHA256:
        raise ValueError(f"Inventory digest differs from {INVENTORY_SHA256}.")
    return rows


def audit(fixtures):
    report = {}
    for league in CALENDARS:
        scoped = [fixture for fixture in fixtures if fixture["league"] == league]
        games = [game for fixture in scoped for game in fixture["maps"]]
        events = Counter()
        for fixture in scoped:
            events[fixture["event"]] += len(fixture["maps"])
        report[league] = {
            "fixtures": len(scoped),
            "maps": len(games),
            "maps_after_game_one": sum(game["number"] > 1 for game in games),
            "red_first_maps": sum(game["redFirst"] for game in games),
            "fixtures_cut_at_first_map": sum(
                fixture["cutoff"] != fixture["scheduled"] for fixture in scoped
            ),
            "maps_by_event": dict(sorted(events.items())),
        }
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="directory with the two pinned Cargo JSON files")
    parser.add_argument("snapshots", type=Path, help="directory with the pinned 2026 ChainCC team file")
    parser.add_argument("--fetch", action="store_true", help="try to fetch missing Cargo snapshots")
    args = parser.parse_args()
    if args.fetch:
        fetch_missing(args.directory)
    fixtures = inventory(args.directory, args.snapshots)
    print(json.dumps({"inventory_sha256": object_sha256(fixtures), **audit(fixtures)}, indent=2))


if __name__ == "__main__":
    main()
