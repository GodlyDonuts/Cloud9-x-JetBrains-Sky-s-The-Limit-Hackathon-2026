"""Rebuild the cross-club role evidence for the December 2026 roster exercise.

Join player seats to team scoreboards. Keep the ten players on each map for
co-presence and opposition checks without mixing similarly named players.
Only public 2026 source tables enter this path.
"""

import argparse
from collections import Counter, defaultdict
from datetime import datetime
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

from metis.draft import picks
from metis.reserve_forecast import FILES
from metis.role_transfer import csv_rows
from metis.clubs import CURRENT, CLUBS, ROLES, attributed
from .players import DEST
from .playoffs import sequence

TARGET = DEST / "roster-window.json"
EXPECTED = "8e1906d0be4d242e5bd90c1c64c6ce274782eac4deb96a3f8ae98537a40a3318"


def join(players, teams):
    by_id = defaultdict(list)
    chosen = set()
    counts = Counter()
    other = []
    for p in players:
        if p["year"] != "2026":
            continue
        ref = p["game_id"]
        if p["playername"] in CLUBS:
            if attributed(p):
                chosen.add(ref)
                counts[p["playername"]] += 1
            else:
                other.append(
                    [
                        p[k]
                        for k in (
                            "playername",
                            "league",
                            "team_name",
                            "position",
                            "date",
                        )
                    ]
                )
        by_id[ref].append(
            [
                p[k]
                for k in (
                    "team_name",
                    "position",
                    "playername",
                    "champion",
                    "date",
                    "side",
                    "result",
                    "league",
                    "patch",
                )
            ]
        )
    tables = defaultdict(list)
    for t in teams:
        if t["game_id"] in chosen:
            tables[t["game_id"]].append(t)
    rows = []
    for ref in sorted(chosen):
        pair = tables[ref]
        if (
            len(pair) != 2
            or len(by_id[ref]) != 10
            or len({t["team_name"] for t in pair}) != 2
        ):
            raise ValueError("Incomplete ten-player record")
        order = sequence(pair)
        if {t["side"] for t in pair} != {"Blue", "Red"} or {
            t["result"] for t in pair
        } != {"TRUE", "FALSE"}:
            raise ValueError("Invalid side or outcome")
        if (
            len({(t["league"], t["date"], t["game_number"], t["patch"]) for t in pair})
            != 1
        ):
            raise ValueError("Inconsistent game metadata")
        at = pair[0]["date"]
        if datetime.fromisoformat(at).year != 2026:
            raise ValueError("Record outside 2026")
        sides = []
        for seat, t in zip(
            "FS", sorted(pair, key=lambda x: x["first_pick"], reverse=True)
        ):
            club = t["team_name"]
            side = [p for p in by_id[ref] if p[0] == club]
            if (
                len(side) != 5
                or {p[1] for p in side} != set(ROLES)
                or len({p[2] for p in side if p[2].strip()}) != 5
                or {p[3] for p in side} != set(picks(order["actions"], seat))
                or any(
                    p[4:]
                    != [t[k] for k in ("date", "side", "result", "league", "patch")]
                    for p in side
                )
                or t["opponent_team_name"]
                not in {x["team_name"] for x in pair} - {club}
            ):
                raise ValueError("Player side disagrees with draft " + ref)
            lineup = {p[1]: p[2:4] for p in side}
            sides.append(
                dict(
                    team=club,
                    roles=[lineup[pos] for pos in ROLES],
                    won=t["result"] == "TRUE",
                )
            )
        rows.append(
            dict(
                ref=ref,
                at=at,
                league=pair[0]["league"],
                game=order["game"],
                patch=pair[0]["patch"],
                sides=sides,
            )
        )
    if set(counts) != set(CLUBS):
        raise ValueError("Missing one of the ten roster identities")
    return {
        "asOf": "2026-12-18",
        "rosters": CURRENT,
        "roles": list(ROLES.values()),
        "starts": dict(sorted(counts.items())),
        "excluded": sorted(other),
        "games": sorted(rows, key=lambda x: (x["at"], x["ref"])),
    }


def extract(directory):
    return join(*(csv_rows(directory / FILES[k][0]) for k in ("players", "teams")))


def serialize(report):
    head, rows = ({k: v for k, v in report.items() if k != "games"}, report["games"])

    def pack(x):
        return json.dumps(x, ensure_ascii=False, separators=(",", ":"))

    return (
        pack(head)[:-1] + ',\n"games":[\n' + ",\n".join(map(pack, rows)) + "\n]}\n"
    ).encode()


def rebuild(directory):
    if directory.resolve().is_relative_to(DEST.parents[1]):
        raise ValueError("Keep public snapshots outside the repository.")
    directory.mkdir(parents=True, exist_ok=True)
    for name, digest in FILES.values():
        path = directory / name
        if not path.exists():
            with urlopen("https://chaincc.lol/data/" + name, timeout=90) as response:
                path.write_bytes(response.read(64_000_000))
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            print("Upstream changed. Requiring identical projected records.")
    report = extract(directory)
    payload = serialize(report)
    digest = hashlib.sha256(payload).hexdigest()
    if EXPECTED and digest != EXPECTED:
        raise ValueError("Roster-window facts changed. Check identities and joins.")
    TARGET.write_bytes(payload)
    print(
        f"{sum(report['starts'].values())} role starts across {len(report['games'])} games · {digest}"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    rebuild(parser.parse_args().directory)
