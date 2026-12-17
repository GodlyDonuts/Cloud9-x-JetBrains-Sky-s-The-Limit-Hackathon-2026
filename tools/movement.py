"""Rebuild the held-event score and optional historical replay data."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from metis.movement import DIGESTS, REVISION, load, study  # noqa: E402
from metis.river import archive  # noqa: E402


def acquire(directory):
    if directory.resolve().is_relative_to(ROOT):
        raise ValueError("Choose a scratch folder outside this project")
    directory.mkdir(exist_ok=True, parents=True)
    for name, digest in DIGESTS.items():
        path = directory / Path(name).name
        if path.exists():
            if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                raise ValueError(f"File conflict for {path.name}")
            continue
        url = f"https://raw.githubusercontent.com/ZhengGao-30/lol-setups/{REVISION}/data/{name}"
        with urlopen(url, timeout=90) as response:
            data = response.read(65_000_000)
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"Unexpected source digest for {name}")
        with path.open("xb") as out:
            out.write(data)


def encode(report):
    return (
        json.dumps(report, ensure_ascii=False, separators=(",", ":"), allow_nan=False, sort_keys=True)
        + "\n"
    )


def build(directory, output, check=False):
    moments, info = load(directory)
    results = study(moments, info)
    print(results["primary"]["seriesLoss"])
    print("Passed review cue gate", results["historicalCue"])
    results["replay"] = archive(directory, moments)
    text = encode(results)
    print(len(results["replay"]["records"]), "moments", hashlib.sha256(text.encode()).hexdigest())
    if check:
        if not output.exists() or output.read_text(encoding="utf-8") != text:
            raise ValueError("The replay digest has changed")
    else:
        output.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path, help="Flat cache of the public Gao et al. data files")
    cli.add_argument(
        "--fetch", action="store_true", help="Download only missing files from the pinned release"
    )
    cli.add_argument("--check", action="store_true", help="Compare without updating the bundled result")
    cli.add_argument("--output", type=Path, default=ROOT / "metis/public/movement.json")
    args = cli.parse_args()
    if args.fetch:
        acquire(args.directory)
    build(args.directory, args.output, args.check)
