"""Cross-check the frozen closing drafts against Leaguepedia's ordered records."""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
from html import unescape
import json
from pathlib import Path
import subprocess
from urllib.parse import urlencode

from metis import closing_data
from tools.closing_calendar import API, EVENTS

ROOT = Path(__file__).resolve().parents[1]
OPEN = ROOT / "metis" / "open"
ARTIFACTS = {
    "closing-forecasts.json": "c247a4d4134dd79cbff4411470a37eb168c00b1f1811672d59cd99d79e6c66b4",
    "closing-results.json": "d10f072cfaddb256e3e32802b23145db93f4bdcb10a6487a28a85ba313e4f6f8",
}
CARGO = {
    "LCP": (
        "cargo-0.json",
        "c9c1ee3b1ef4b4712afcad57ce1624986fdabe397349569210c2b620c880b26c",
    ),
    "LTA South": (
        "cargo-1.json",
        "14baea2e03ff1492bd2fb7e56daf63e6dd014346fed3d1120a3d08919a16ce5e",
    ),
}
ACTIONS = ("Pick", "Ban")
NUMBERS = range(1, 6)


def checked_json(data: bytes, expected: str, name: str):
    actual = hashlib.sha256(data).hexdigest()
    if actual != expected:
        raise ValueError(
            f"Checksum changed for {name}. Expected {expected}, got {actual}."
        )
    return json.loads(data)


def cargo_url(league: str) -> str:
    fields = ["GameId", "Team1", "Team2", "_pageName=source"]
    fields.extend(
        f"Team{side}{action}{i}"
        for side in (1, 2)
        for action in ACTIONS
        for i in NUMBERS
    )
    events = sorted(f"{league}/2025 Season/{phase}" for phase in EVENTS[league])
    params = {
        "action": "cargoquery",
        "tables": "PicksAndBansS7",
        "fields": ",".join(fields),
        "where": "OverviewPage IN (" + ", ".join(repr(event) for event in events) + ")",
        "order_by": "GameId ASC,_pageName ASC",
        "format": "json",
        "limit": 500,
    }
    return API + "?" + urlencode(params)


def cargo_rows(directory: Path, fetch: bool):
    records = {}
    for league, (name, digest) in CARGO.items():
        path = directory / name
        if path.exists() or path.is_symlink():
            data = path.read_bytes()
            payload = checked_json(data, digest, name)
        elif fetch:
            data = (
                subprocess.check_output(
                    [
                        "curl",
                        "-fsS",
                        "--max-time",
                        "15",
                        "--retry",
                        "2",
                        "--retry-max-time",
                        "45",
                        cargo_url(league),
                    ]
                ).rstrip(b"\n")
                + b"\n"
            )
            if "error" in json.loads(data):
                raise ValueError(
                    f"Leaguepedia rejected the request for {league}. Try later."
                )
            payload = checked_json(data, digest, name)
            with path.open("xb") as cache:
                cache.write(data)
        else:
            raise ValueError(
                f"Missing {name}. Use --fetch to retrieve the public snapshot."
            )
        for item in payload["cargoquery"]:
            row = item["title"]
            game = row["GameId"]
            if game in records:
                raise ValueError(f"Repeated Cargo game ID {game}.")
            records[game] = row
    return records


def cargo_drafts(schedule, records):
    if records.keys() != {f["game_id"] for f in schedule}:
        raise ValueError("Cargo game IDs differ from the pinned schedule.")
    drafts = {}
    for f in schedule:
        game = f["game_id"]
        row = records[game]
        seats = [f[f"{seat}_pick_team"] for seat in ("first", "second")]
        teams = [unescape(row[f"Team{side}"]) for side in (1, 2)]
        if teams != seats:
            raise ValueError(f"Cargo and schedule disagree on draft seats for {game}.")
        drafts[game] = [
            [
                [unescape(row[f"Team{side}{action}{i}"] or "").strip() for i in NUMBERS]
                for side in (1, 2)
            ]
            for action in ACTIONS
        ]
    return drafts


def compare_draft(game, expected, observed):
    for action, source, cargo in zip(ACTIONS, expected, observed, strict=True):
        for seat, left, right in zip(("B", "R"), source, cargo, strict=True):
            for i, (a, b) in enumerate(zip(left, right, strict=True), 1):
                if a != b:
                    raise ValueError(
                        f"{game} {seat}{action}{i} differs. ChainCC {a!r}, Cargo {b!r}."
                    )


def check(directory: Path, *, fetch: bool = False):
    directory = directory.resolve()
    if directory == ROOT or ROOT in directory.parents:
        raise ValueError("Choose a snapshot directory outside the repository.")
    schedule = checked_json(
        (directory / "fixtures.json").read_bytes(),
        closing_data.CALENDAR,
        "fixtures.json",
    )
    closing_data.checked(directory, 2025, "players")
    fields = closing_data.METADATA + tuple(
        f"{action.lower()}{i}" for action in ACTIONS for i in NUMBERS
    )
    records = closing_data.table(directory, 2025, closing_data.TARGETS, "teams", fields)
    placements, missing = closing_data.match_schedule(records, schedule)
    index = {(r["series_id"], r["game_number"]): r["game_id"] for r in schedule}
    drafts = cargo_drafts(schedule, cargo_rows(directory, fetch))
    forecast, results = (
        checked_json((OPEN / name).read_bytes(), digest, name)
        for name, digest in ARTIFACTS.items()
    )

    def placement(row):
        series, _, _ = placements[row["ref"]]
        return series, index[series, row["game"]]

    def source_draft(row):
        pair = sorted(records[row["ref"]], key=lambda r: r["side"])
        return [
            [[seat[f"{action.lower()}{i}"].strip() for i in NUMBERS] for seat in pair]
            for action in ACTIONS
        ]

    counts = Counter()
    for row, label in zip(forecast["rows"], results["labels"], strict=True):
        series, game = placement(row)
        if label["ref"] != row["ref"] or len(label["end"]) != 3:
            raise ValueError(f"Invalid label reference or end at {game}.")
        expected = [
            [row["first"] + label["end"][:2], row["second"] + label["end"][2:]],
            row["bans"],
        ]
        compare_draft(game, expected, source_draft(row))
        compare_draft(game, expected, drafts[game])
        earlier = {
            pick
            for i in range(1, row["game"])
            for seat in drafts[index[series, i]][0]
            for pick in seat
        }
        if sorted(earlier) != row["locked"] or len(earlier) != 10 * (row["game"] - 1):
            raise ValueError(f"Cargo prior-game locks differ at {game}.")
        counts[row["league"]] += 1
    omissions = Counter()
    for row in forecast["quarantine"]:
        series, game = placement(row)
        picks, bans = drafts[game]
        cleaned_bans = [
            [name if name != "None" else "" for name in side] for side in bans
        ]
        compare_draft(game, source_draft(row), [picks, cleaned_bans])
        omitted = sum(seat.count("") for seat in cleaned_bans)
        if omitted:
            omissions[series] += omitted

    return {
        "cargo_games": len(drafts),
        "chaincc_games": len(placements),
        "forecast_games": dict(counts),
        "ordered_actions_agree": 20 * counts.total(),
        "lock_sets_agree": counts.total(),
        "quarantined_maps": len(forecast["quarantine"]),
        "fixtures_with_matching_omissions": len(omissions),
        "matching_omitted_bans": omissions.total(),
        "missing_chaincc_games": [r["game_id"] for r in missing],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "directory", type=Path, help="snapshot directory outside the repository"
    )
    parser.add_argument(
        "--fetch", action="store_true", help="cache missing public Cargo files"
    )
    args = parser.parse_args()
    try:
        result = check(args.directory, fetch=args.fetch)
    except (KeyError, OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Closing cross-check failed. {exc}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
