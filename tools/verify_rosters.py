"""Compare the offline historical rosters to public Data Dragon name lists.

Usage: python3 -m tools.verify_rosters DIRECTORY
Supply a directory of previously downloaded VER.json files. This check never
needs to run to use the application and does not contact any remote service.
"""

import argparse
import hashlib
import json
from pathlib import Path

from metis.draft import REPLAYS
from metis.patches import roster


def digest(names):
    return hashlib.sha256("\n".join(sorted(names)).encode("utf-8")).hexdigest()


def verify(directory):
    rows = []
    for patch in sorted({g["patch"] for g in REPLAYS}):
        version = f"16.{int(patch.split('.')[1])}.1"
        source = json.loads(
            (directory / (version + ".json")).read_text(encoding="utf-8")
        )
        # 16.15.1 includes 60 Jade_ prefixed duplicates. Only permit them
        # when their standard champion is also listed with the same name.
        entries = source["data"]
        names = {
            row["name"] for key, row in entries.items() if not key.startswith("Jade_")
        }
        for key, row in entries.items():
            if key.startswith("Jade_") and row["name"] not in names:
                raise ValueError(f"Unrecognized alias {key}")
        expected = sum(not key.startswith("Jade_") for key in entries)
        if source["version"] != version or len(names) != expected:
            raise ValueError(f"Invalid roster for {patch}")
        changes = names ^ roster(patch)
        if changes:
            raise ValueError(f"{patch} differs at {sorted(changes)}")
        rows.append((patch, version, len(names), digest(names)))
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    for result in verify(parser.parse_args().directory):
        print(*result)
