"""Project Team Liquid and Cloud9 second-seat histories from the public 2026 tables.

The paired pick order comes from the draft, the roles from the completed
game. Keep this retrospective reference separate from model eligibility.
"""

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path

from metis.clubs import CURRENT, window
from metis.draft import picks
from metis.reserve_forecast import FILES
from metis.role_transfer import csv_rows
from tools.playoffs import sequence
from tools.players import DEST
from tools.roster_window import extract as seats

TARGET = DEST / "last-seats.json"
EXPECTED = "3ab485e3411c9514cb3fcccf034ebf8092f29e7d3c01c1b306c35883885ec9e9"


def project(games, teams):
    by_key = {g["ref"]: g for g in games if g["sides"][1]["team"] in CURRENT}
    paired = defaultdict(list)
    seen = set()
    for t in teams:
        ref = t["game_id"]
        if ref in by_key:
            paired[ref].append(t)
        if (
            t["year"] == "2026"
            and t["team_name"] in CURRENT
            and t["first_pick"] == "FALSE"
        ):
            seen.add(ref)
    if seen != by_key.keys():
        raise ValueError("Recheck the coverage of second-seat histories")
    result = {}
    for key, g in by_key.items():
        d = sequence(paired[key])
        if [d["first"], d["second"]] != [s["team"] for s in g["sides"]]:
            raise ValueError("Selection order differs from roster join")
        for seat, side in zip("FS", g["sides"]):
            if set(picks(d["actions"], seat)) != {n for _, n in side["roles"]}:
                raise ValueError("Draft and roles disagree")
        if d["game"] != g["game"] or d["at"] != g["at"][:16]:
            raise ValueError("Inconsistent second-seat game")
        result[key] = d["actions"]
    return result


def encode(rows):
    return (
        "{\n"
        + ",\n".join(
            json.dumps(k) + ":" + json.dumps(v, separators=(",", ":"))
            for k, v in rows.items()
        )
        + "\n}\n"
    ).encode()


def extract(folder):
    sample = seats(folder)
    if sample != window():
        raise ValueError("Rebuild and verify roster window first")
    return project(sample["games"], csv_rows(folder / FILES["teams"][0]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "folder",
        type=Path,
        help="Same public download directory as tools.roster_window",
    )
    parser.add_argument("--write", action="store_true")
    opts = parser.parse_args()
    if opts.folder.resolve().is_relative_to(DEST.parents[1]):
        parser.error("Use a public snapshot folder outside the repository")
    rows = extract(opts.folder)
    payload = encode(rows)
    digest = hashlib.sha256(payload).hexdigest()
    print(f"{len(rows)} second-seat maps · SHA256 {digest}")
    if digest != EXPECTED:
        raise ValueError("Review any changes to the source drafts")
    if opts.write:
        TARGET.write_bytes(payload)
    elif payload != TARGET.read_bytes():
        raise ValueError("Release draft order differs from source tables")


if __name__ == "__main__":
    main()
