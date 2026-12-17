"""Rebuild a separate CC BY-SA 4.0 LCS fact table from a pinned public release."""

import argparse
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from urllib.request import urlopen

BASE = "https://raw.githubusercontent.com/DeusExMachina1993/LoL-Draft/v2026.08/2026/"
FILES = {
    "champions.json": ("https://ddragon.leagueoflegends.com/cdn/16.17.1/data/en_US/champion.json",
                       "056275dcddac3ecc81c497d269b10e7abe6a66ceaa0d6d965f1fc8d00943760b"),
    "games.csv": ("games.csv", "ef2c2cddf1219c8a34bc50042472da4bf9b74ff0f1ceb6653612e1421529d0fa"),
    "all.inter": ("all_patches/all_patches.inter", "1d88a9993ad1f280fcead0ae210adb8884f885adb4e1cef32f473fe349a2c6b4"),
}
DEST = Path(__file__).resolve().parents[1] / "metis" / "open" / "lcs.json"


def acquire(directory):
    if directory.resolve().is_relative_to(DEST.parents[2]):
        raise ValueError("Use a directory outside the repository")
    directory.mkdir(parents=True, exist_ok=True)
    for filename, (path, digest) in FILES.items():
        target = directory / filename
        if not target.exists():
            with urlopen(path if path.startswith('https://') else BASE + path, timeout=90) as response:
                body = response.read()
            if hashlib.sha256(body).hexdigest() != digest:
                raise ValueError("Unexpected upstream digest")
            target.write_bytes(body)
        if hashlib.sha256(target.read_bytes()).hexdigest() != digest:
            raise ValueError(f"{filename} failed integrity check")


def extract(directory):
    with (directory / "games.csv").open(encoding="utf-8") as source:
        games = {g["match_id"]: g for g in csv.DictReader(source)
                 if g["tournament_name"].startswith("LCS ")}
    actions = defaultdict(dict)
    with (directory / "all.inter").open(encoding="utf-8") as source:
        for line in source:
            row = line.rstrip().split("\t")
            key = row[5]
            if key not in games:
                continue
            i = int(float(row[7]))
            seat = "FSFSFSFSSFFSSFSFSFFS"[i]
            if (i in actions[key] or (row[12] == "1") != (seat == "F")
                    or (row[8] == "pick") != (6 <= i <= 11 or i >= 16)
                    or row[13] != games[key]["series_id"]):
                raise ValueError(f"Bad action in {key}")
            actions[key][i] = row[6]
    result = []
    locks = defaultdict(set)
    excluded = set()
    for key, g in sorted(games.items(), key=lambda item: item[1]["start_time_utc"]):
        names = [actions[key][i] for i in range(20)]
        used = locks[g["series_id"]]
        number = int(g["game_number"])
        if len(set(names)) != 20 or used.intersection(names) or len(used) != (number - 1) * 10:
            excluded.add(g["series_id"])
        used.update(names[6:12] + names[16:])
        first, second = (g[x + "_team"].split(" (")[0] for x in ("blue", "red"))
        if g["first_side"] == "red":
            first, second = second, first
        result.append(dict(at=g["start_time_utc"], patch=g["patch_label"],
                           series=g["series_id"], game=number, first=first, second=second,
                           side=g["first_side"], actions=names))
    print(f"Series excluded for gaps or invalid drafts: {sorted(excluded)}")
    return [g for g in result if g["series"] not in excluded]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    acquire(args.directory)
    archive = extract(args.directory)
    DEST.write_text("[\n" + ",\n".join(json.dumps(g, separators=(",", ":")) for g in archive)
                    + "\n]\n", encoding="utf-8")
    print(f"{len(archive)} LCS drafts verified")
