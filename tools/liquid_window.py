"""Rebuild the separate Liquid review window using the public 2026 player feed."""

import argparse
import csv
import gzip
import hashlib
import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from urllib.request import urlopen

from metis.draft import picks, validate
from metis.reserve_forecast import FILES
from metis.role_transfer import csv_rows
from .players import DEST, ROLES
from .playoffs import sequence

TEAM = "Team Liquid"
START, END = "2026-06-14", "2026-10-04"
EXPECTED = "ed9251f81044feba2552354eda6e1c646348f6493642c4e819fcd034688a217f"
OUTPUT = DEST / "liquid-window.json"


def window(rows):
    """Fail closed on partial, contradictory or repeated game records."""
    games = defaultdict(list)
    for r in rows:
        if (
            r["league"] in ("LCS", "MSI")
            and START <= r["date"][:10] <= END
            and r["team_name"] == TEAM
        ):
            games[r["game_id"]].append(r)
    result = []
    for ref, records in games.items():
        common = {
            (
                r["date"],
                r["league"],
                r["patch"],
                r["opponent_team_name"],
                r["result"],
                r["side"],
            )
            for r in records
        }
        if not ref or len(common) != 1:
            raise ValueError("Disputed Liquid game identity")
        at, league, patch, foe, outcome, side = common.pop()
        datetime.fromisoformat(at)
        if (
            patch.split(".")[0] != "16"
            or not foe
            or outcome not in ("TRUE", "FALSE")
            or side not in ("Blue", "Red")
        ):
            raise ValueError("Invalid game metadata")
        if len(records) != 5 or {r["position"] for r in records} != set(ROLES):
            raise ValueError("Need the full Liquid lineup")
        for field in ("playername", "champion"):
            if len({r[field].strip() for r in records if r[field].strip()}) != 5:
                raise ValueError("Liquid role attribution is ambiguous")
        slots = {r["position"]: [r["playername"], r["champion"]] for r in records}
        result.append(
            dict(
                ref=ref,
                at=at,
                league=league,
                patch="2" + patch[1:],
                foe=foe,
                side=side,
                won=outcome == "TRUE",
                lineup={v: slots[k] for k, v in ROLES.items()},
            )
        )
    if not result or len({r["at"] for r in result}) != len(result):
        raise ValueError("Missing window or duplicate game times")
    return sorted(result, key=lambda r: r["at"])


def extract(path):
    with gzip.open(path, "rt", encoding="utf-8-sig", newline="") as f:
        return window(csv.DictReader(f))


def context(games, rows):
    """Keep selection order separate from side. Check both game feeds."""
    by_id = defaultdict(list)
    for r in rows:
        if r["league"] in ("MSI", "LCS") and START <= r["date"][:10] <= END:
            by_id[r["game_id"]].append(r)
    if {g["ref"] for g in games} != {
        ref for ref, two in by_id.items() if any(r["team_name"] == TEAM for r in two)
    }:
        raise ValueError("Incomplete overlap of players and team records")
    prior = []
    for g in games:
        two = by_id[g["ref"]]
        if len(two) != 2 or {r["team_name"] for r in two} != {TEAM, g["foe"]}:
            raise ValueError("Wrong matchup")
        if {r["result"] for r in two} != {"TRUE", "FALSE"} or {
            r["side"] for r in two
        } != {"Blue", "Red"}:
            raise ValueError("Missing opposing outcome or side")
        d = sequence(two)
        row = next(r for r in two if r["team_name"] == TEAM)
        first = d["first"] == TEAM
        order = picks(d["actions"], "F" if first else "S")
        if (
            row["date"] != g["at"]
            or d["patch"] != g["patch"]
            or row["side"] != g["side"]
            or (row["result"] == "TRUE") != g["won"]
            or set(order) != {r[1] for r in g["lineup"].values()}
        ):
            raise ValueError("Disagreement between later public feeds")
        if d["game"] == 1:
            prior = []
        if len(prior) + 1 != d["game"]:
            raise ValueError("Missing earlier series map")
        prior.append(d["actions"])
        validate(prior)
        yield dict(**g, game=d["game"], first=first, order=order)


def rebuild(directory):
    if directory.resolve().is_relative_to(DEST.parents[1]):
        raise ValueError("Store upstream inputs outside the repository.")
    directory.mkdir(parents=True, exist_ok=True)
    for name, expected in FILES.values():
        path = directory / name
        if not path.exists():
            with urlopen("https://chaincc.lol/data/" + name, timeout=90) as response:
                path.write_bytes(response.read(64_000_000))
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            print("Upstream changed. Requiring identical public review facts.")
    rows = list(
        context(
            extract(directory / FILES["players"][0]),
            csv_rows(directory / FILES["teams"][0]),
        )
    )
    payload = (
        "[\n"
        + ",\n".join(json.dumps(row, separators=(",", ":")) for row in rows)
        + "\n]\n"
    ).encode()
    digest = hashlib.sha256(payload).hexdigest()
    if EXPECTED and digest != EXPECTED:
        raise ValueError(
            "Review window changed. Inspect the differences before replacing it."
        )
    OUTPUT.write_bytes(payload)
    print(f"{len(rows)} public games · {digest}")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    rebuild(cli.parse_args().directory)
