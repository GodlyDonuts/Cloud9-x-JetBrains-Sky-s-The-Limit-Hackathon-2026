"""After reveal, compare the frozen challenge map orders against Leaguepedia."""

import argparse
from collections import Counter, defaultdict
import csv
from html import unescape
import gzip
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import urlencode

from metis.role_transfer import file_sha256
from tools.challenge_calendar import API, TEAM_FILE, canonical_name, inventory

ROOT = Path(__file__).resolve().parents[1]
COLORS = ("Blue", "Red")
ACTIONS = ("Pick", "Ban")
SLOTS = [(action, i) for action in ACTIONS for i in range(1, 6)]
IDENTITY = ("game_id", "league", "side", "team_id", "team_name", "first_pick")
GAME_IDS = ("GameId", "Team1", "Team2", "_pageName=source")
CHAINCC_SLOTS = tuple(f"{action.lower()}{i}" for action, i in SLOTS)
CARGO_SLOTS = tuple(f"Team{team}{action}{i}" for team in (1, 2) for action, i in SLOTS)
PINS = "challenge-draft-sha256.json"
LIMIT = 500


def field_name(value):
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", value):
        raise argparse.ArgumentTypeError("Use an exact Cargo field identifier.")
    if not re.search(r"first.*(?:pick|select)|(?:pick|select|draft).*first", value, re.I):
        raise argparse.ArgumentTypeError("Use a first-selection field.")
    return value


def cargo_url(events, first_field):
    fields = [*GAME_IDS, *CARGO_SLOTS]
    if first_field:
        fields.append(f"{field_name(first_field)}=FirstSelection")
    params = {
        "action": "cargoquery",
        "tables": "PicksAndBansS7",
        "fields": ",".join(fields),
        "where": "OverviewPage IN (" + ", ".join(repr(event) for event in events) + ")",
        "order_by": "GameId ASC,_pageName ASC",
        "format": "json",
        "limit": LIMIT,
    }
    return API + "?" + urlencode(params)


def fetch_events(events, first_field):
    content = subprocess.check_output(
        ["curl", "-fsS", "--max-time", "25", cargo_url(events, first_field)]
    )
    result = json.loads(content)
    if "cargoquery" not in result:
        error = result.get("error", {}).get("code")
        raise ValueError(f"Unusable Cargo response for {events[0]}. API code {error}.")
    return result["cargoquery"]


def fetch_league(events, first_field):
    rows = fetch_events(events, first_field)
    if len(rows) < LIMIT:
        return rows
    # A capped response for a whole league can still be read by stage.
    rows = []
    for stage in events:
        batch = fetch_events((stage,), first_field)
        if len(batch) >= LIMIT:
            raise ValueError(f"Incomplete Cargo response for {stage}.")
        rows.extend(batch)
    return rows


def scope(fixtures):
    events = defaultdict(set)
    for fixture in fixtures:
        events[fixture["league"]].add(fixture["event"])
    return {league: sorted(stages) for league, stages in sorted(events.items())}


def cache_name(league):
    return f"challenge-draft-{league}.json"


def write_new_json(path, value):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, sort_keys=True)
        stream.write("\n")


def pin_cache(directory, filenames):
    """Seal complete cache files after collection without replacing an existing pin."""
    manifest = {name: file_sha256(directory / name) for name in filenames}
    path = directory / PINS
    if path.exists() or path.is_symlink():
        if json.loads(path.read_text(encoding="utf-8")) != manifest:
            raise ValueError(f"Cache checksum mismatch against {PINS}.")
    else:
        write_new_json(path, manifest)
    return manifest


def cargo_cache(directory, fixtures, fetch=False, first_field=None, pin=False):
    stages = scope(fixtures)
    names = [cache_name(league) for league in stages]
    manifest_path = directory / PINS
    sealed = manifest_path.exists() or manifest_path.is_symlink()
    if sealed:
        pin_cache(directory, names)
    elif fetch:
        directory.mkdir(parents=True, exist_ok=True)

    rows = defaultdict(list)
    columns = {}
    extras = {}
    for league, events in stages.items():
        path = directory / cache_name(league)
        if fetch and not (path.exists() or path.is_symlink()):
            entries = fetch_league(events, first_field)
            write_new_json(path, {"events": events, "first_field": first_field, "rows": entries})
        payload = json.loads(path.read_text(encoding="utf-8"))
        if payload["events"] != events:
            raise ValueError(f"Event scope differs in {path.name}.")
        if first_field is not None and payload["first_field"] != first_field:
            raise ValueError(f"First-selection projection differs in {path.name}.")
        columns[league] = payload["first_field"]
        expected = {
            game["public"]
            for fixture in fixtures if fixture["league"] == league
            for game in fixture["maps"]
        }
        extras[league] = []
        for item in payload["rows"]:
            row = item["title"]
            ref = row.get("GameId")
            if ref in expected:
                rows[ref].append(row)
            else:
                extras[league].append({"public": ref, "source": row.get("source")})
    if pin:
        pin_cache(directory, names)
    checked = {name: file_sha256(directory / name) for name in names}
    return rows, columns, extras, checked


def read_chaincc(path, fixtures):
    wanted = {game["ref"] for fixture in fixtures for game in fixture["maps"]}
    fields = (*IDENTITY, *CHAINCC_SLOTS)
    rows = defaultdict(list)
    with gzip.open(path, "rt", encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream)
        header = next(reader)
        index = {field: header.index(field) for field in fields if field in header}
        if not set(IDENTITY) <= index.keys():
            raise ValueError("ChainCC snapshot lacks required identity columns.")
        for line in reader:
            ref = line[index["game_id"]]
            if ref in wanted:
                rows[ref].append({field: line[i] for field, i in index.items() if i < len(line)})
    return rows


def clean(value):
    return unescape(str(value)).strip() if value is not None else ""


def slot(row, key):
    if row is None:
        return "", "record_missing"
    if key not in row:
        return "", "field_missing"
    value = clean(row[key])
    if value.casefold() in ("", "none"):
        return "", "blank"
    return value, None


def color_teams(game, observed):
    if len(observed) != 2 or {row["side"] for row in observed} != set(COLORS):
        return {}, "chaincc_color_rows_missing_or_ambiguous"
    sides = {row["side"]: row for row in observed}
    color_order = ("Red", "Blue") if game["redFirst"] else COLORS
    if [sides[color]["team_id"] for color in color_order] != [game["first"], game["second"]]:
        return sides, "chaincc_team_ids_differ_from_inventory"
    if [sides[color]["first_pick"] for color in color_order] != ["TRUE", "FALSE"]:
        return sides, "chaincc_first_selection_differs_from_inventory"
    return sides, None


def cargo_color_mapping(sides, row):
    if not sides or row is None:
        return {}
    names = {canonical_name(entry["team_name"]): color for color, entry in sides.items()}
    team_lines = {i: names.get(canonical_name(clean(row.get(f"Team{i}")))) for i in (1, 2)}
    if set(team_lines.values()) != set(COLORS):
        return {}
    return {color: i for i, color in team_lines.items()}


def first_selection(game, row, projected_field, mapping):
    expected = "Red" if game["redFirst"] else "Blue"
    info = {"expected": expected, "field": projected_field, "cargo": None}
    if not projected_field:
        return {**info, "status": "field_not_projected"}
    value, missing = slot(row, "FirstSelection")
    if missing:
        return {**info, "status": missing}
    aliases = {"b": "Blue", "blue": "Blue", "r": "Red", "red": "Red"}
    for color, i in mapping.items():
        aliases[f"team{i}"] = color
        aliases[canonical_name(clean(row[f"Team{i}"]))] = color
    actual = aliases.get(canonical_name(value))
    if actual is None:
        return {**info, "status": "unknown_value"}
    return {**info, "cargo": actual, "status": "exact" if actual == expected else "different"}


def compare_slots(sides, row, mapping):
    counts = Counter()
    issues = []
    conflicts = set()
    for color in COLORS:
        for action in ACTIONS:
            differences = []
            expected = []
            actual = []
            for i in range(1, 6):
                left, left_missing = slot(sides.get(color), f"{action.lower()}{i}")
                right, right_missing = slot(row, f"Team{mapping.get(color)}{action}{i}")
                label = f"{color} {action.lower()} {i}"
                expected.append(left)
                actual.append(right)
                missing = {
                    name: reason for name, reason in (
                        ("chaincc", left_missing), ("cargo", right_missing)
                    ) if reason is not None
                }
                if missing:
                    absence = "both" if len(missing) == 2 else next(iter(missing))
                    counts[f"missing_on_{absence}"] += 1
                    issues.append({"slot": label, "missing": missing})
                    conflicts.add(f"{action.lower()}_missing_slots")
                elif left != right:
                    counts["different"] += 1
                    differences.append(label)
                    issues.append({"slot": label, "different": True})
                else:
                    counts["exact"] += 1
            if differences and all(expected) and all(actual):
                kind = "order" if Counter(expected) == Counter(actual) else "content"
                conflicts.add(f"{action.lower()}_{kind}")
            elif differences:
                conflicts.add(f"{action.lower()}_difference_with_missing_slots")
    return {"counts": dict(sorted(counts.items())), "issues": issues, "conflicts": sorted(conflicts)}


def missing_accounts(sides, records):
    def reasons(row, keys):
        missing = {}
        for key in keys:
            _, reason = slot(row, key)
            if reason:
                missing[key] = reason
        return missing

    return {
        "chaincc": {color: reasons(sides.get(color), CHAINCC_SLOTS) for color in COLORS},
        "cargo": [
            {
                "source": row.get("source") if row is not None else None,
                "missing": reasons(row, CARGO_SLOTS),
            }
            for row in records or [None]
        ],
    }


def compare_map(fixture, game, observed, records, first_field):
    sides, identity_problem = color_teams(game, observed)
    row = records[0] if len(records) == 1 else None
    mapping = cargo_color_mapping(sides, row)
    conflicts = set()
    if identity_problem:
        conflicts.add(identity_problem)
    if not records:
        conflicts.add("cargo_record_missing")
    elif len(records) > 1:
        conflicts.add("cargo_record_ambiguous")
    elif not mapping:
        conflicts.add("cargo_team_identities_unresolved")
    first = first_selection(game, row, first_field, mapping)
    if first["status"] != "exact":
        conflicts.add(f"first_selection_{first['status']}")

    direct = swapped = None
    if mapping:
        direct = compare_slots(sides, row, mapping)
        swapped = compare_slots(sides, row, {color: 3 - i for color, i in mapping.items()})
        conflicts.update(direct["conflicts"])
        if direct["counts"].get("exact", 0) < 20 and swapped["counts"].get("exact", 0) == 20:
            conflicts.add("only_whole_line_swap_exact")
    return {
        "fixture": fixture["ref"], "event": fixture["event"], "league": fixture["league"],
        "ordinal": game["number"], "chaincc": game["ref"], "public": game["public"],
        "chaincc_rows": len(observed), "cargo_rows": len(records),
        "cargo_lines_by_color": mapping,
        "first_selection": first, "direct_colors": direct, "swapped_lines": swapped,
        "missing_fields": missing_accounts(sides, records), "unresolved": sorted(conflicts),
    }


def summarize(maps):
    counts = Counter()
    first = Counter()
    conflicts = Counter()
    slots = {"direct_colors": Counter(), "swapped_lines": Counter()}
    for row in maps:
        first[row["first_selection"]["status"]] += 1
        conflicts.update(row["unresolved"])
        for orientation, tally in slots.items():
            comparison = row[orientation]
            if comparison is not None:
                tally.update(comparison["counts"])
                counts[f"{orientation}_maps_compared"] += 1
                counts[f"{orientation}_maps_exact"] += comparison["counts"].get("exact", 0) == 20
    return {
        "maps": len(maps), "maps_without_unresolved_fields": sum(not row["unresolved"] for row in maps),
        **counts,
        "slots": {orientation: dict(sorted(tally.items())) for orientation, tally in slots.items()},
        "first_selection": dict(sorted(first.items())),
        "maps_by_unresolved_type": dict(sorted(conflicts.items())),
    }


def compare(fixtures, chaincc, cargo, columns):
    maps = [
        compare_map(
            fixture, game, chaincc.get(game["ref"], []), cargo.get(game["public"], []),
            columns.get(fixture["league"]),
        )
        for fixture in fixtures for game in fixture["maps"]
    ]
    return {
        "overall": summarize(maps),
        "leagues": {
            league: summarize([row for row in maps if row["league"] == league])
            for league in scope(fixtures)
        },
        "maps": maps,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="pinned schedule projections")
    parser.add_argument("snapshots", type=Path, help="pinned ChainCC team snapshot")
    parser.add_argument("cache", type=Path, help="dedicated Cargo cache outside the repository")
    parser.add_argument("--fetch", action="store_true", help="retrieve missing Cargo cache files")
    parser.add_argument("--pin", action="store_true", help="seal the current cache checksums")
    parser.add_argument("--first-field", type=field_name, help="verified Cargo first-selection field")
    args = parser.parse_args()
    cache = args.cache.resolve()
    if cache == ROOT or ROOT in cache.parents:
        parser.error("Use a dedicated cache outside the repository.")
    try:
        fixtures = inventory(args.directory, args.snapshots)
        cargo, columns, extras, digests = cargo_cache(
            cache, fixtures, fetch=args.fetch, first_field=args.first_field, pin=args.pin,
        )
        chaincc = read_chaincc(args.snapshots / TEAM_FILE, fixtures)
        report = compare(fixtures, chaincc, cargo, columns)
    except (KeyError, OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Draft order cross-check failed. {exc}\n")
    report["cargo"] = {"file_sha256": digests, "first_selection_fields": columns, "extra_rows": extras}
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
