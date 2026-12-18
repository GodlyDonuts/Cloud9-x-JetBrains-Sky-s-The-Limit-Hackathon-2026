"""Check the embedded study against the complete Python API, including ties."""

import argparse
from base64 import b64decode
import json
from pathlib import Path
import random
import re
import subprocess
import zlib

from metis.relay import GOALS, CLOCK_RULES
from metis.relay_view import api
from tools.portable import ROOT, encode, modules


def checks(all_branches=False):
    yield {}
    yield {"player": "Loki", "champion": "Taliyah"}
    yield {"player": "Blaber", "champion": "Zyra"}
    yield {"player": "Frog", "champion": "Yuumi"}
    seed = random.Random(132426)
    desk = api({})
    for case, options in desk["cases"].items():
        for opener, row in options.items():
            for third in (
                row["replies"]
                if all_branches
                else seed.sample(row["replies"], min(2, len(row["replies"])))
            ):
                cfg = dict(case=case, opener=opener, third=third)
                yield cfg
                line = api(cfg)
                for goal in GOALS if not all_branches else ("both",):
                    bans = seed.sample(line["available"], 4)
                    yield dict(cfg, goal=goal, bans=bans)
    for mid, row in desk["pivots"].items():
        if row:
            yield dict(case="early", mid=mid)
    for cfg in [
        {"case": "flex"},
        {"case": "early"},
        {"case": "top"},
        {"case": "jungle"},
        {"case": "archive"},
    ]:
        line = api(cfg)
        for fourth in line["fourths"]:
            yield dict(cfg, fourth=fourth)
    # One representative choice at every name, including all neutral alias names.
    cfg = dict(case="early")
    line = api(cfg)
    for ban in line["available"]:
        if ban == "Ambessa":
            continue
        yield dict(cfg, bans=["Ambessa", ban])

    yield from [
        [],
        None,
        {"foo": False},
        {"case": "no-such"},
        {"mid": "Akali"},
        {"case": "early", "mid": "Taliyah"},
        {"goal": "weird"},
        {"bans": ["Aatrox", "Aatrox"]},
        {"bans": ["Lulu"]},
        {"bans": "Riven"},
        {"bans": ["Ambessa", "Kennen", "Zyra", "Vayne", "Poppy"]},
        {
            "case": "three",
            "third": "Wukong",
            "bans": ["Corki", "Ezreal", "Aatrox", "Annie"],
        },
        {"opener": "Anivia"},
        {"third": "Taliyah"},
        {"fourth": "Zaahen"},
        {"player": "nonplayer", "champion": "Yunara"},
        {"player": "Loki", "champion": "nonchampion"},
        {"case": "fresh", "goal": "river"},
        {"case": "one", "opener": "Twisted Fate", "third": "Olaf", "goal": "side"},
    ]

    study = dict(opener="Sejuani", third="Ezreal", goal="react")
    prefix = ["Annie", "Gragas", "Kennen"]
    for variant in ("pin", "signal", *CLOCK_RULES):
        config = dict(study, case=variant)
        for ban in ("Pantheon", "K'Sante", "Poppy", "Taliyah"):
            yield dict(config, bans=[*prefix, ban])
    if all_branches:
        for ban in api(dict(study, case="pin"))["available"]:
            if ban not in prefix:
                yield dict(study, case="pin", bans=[*prefix, ban])
    for case in ("signal", "pin"):
        choices = dict(case=case, opener="Sejuani", third="Gragas", goal="react")
        for attack, answer in (("Kennen", "Xin Zhao"), ("Taliyah", "Poppy")):
            cfg = dict(choices, bans=["Annie", "Maokai", attack, answer])
            for fourth in api(cfg)["fourths"]:
                yield dict(cfg, fourth=fourth)
    for q in ("__proto__", "constructor", "toString", "early|Azir"):
        for k in ("case", "opener", "third", "fourth", "mid", "goal"):
            yield {k: q}
    yield {
        "case": "early",
        "bans": ["Ambessa", "Poppy", "Kennen", "Xin Zhao"],
        "fourth": "Jax",
    }


def embedded(path):
    # Inspect bytes only. The Node process imports our checked-in module.
    html = path.read_text(encoding="utf-8")
    mapping = re.search(r'<script type="importmap">([^<]+)</script>', html)
    data = re.search(
        r'<script type="application/json" id="study">([^<]+)</script>', html
    )
    if not data or not mapping or json.loads(mapping[1])["imports"] != modules():
        raise SystemExit(
            "Rebuild the HTML from the current program before checking it."
        )
    return zlib.decompress(b64decode(data[1], validate=True))


def compare(path, all_branches):
    body = embedded(path)
    with subprocess.Popen(
        ["node", ROOT / "tools/verify_portable.mjs"],
        stdin=subprocess.PIPE,
    ) as child:
        child.stdin.write(body + b"\n")
        try:
            for config in checks(all_branches):
                try:
                    expected = api(config)
                except ValueError as exc:
                    expected = str(exc)
                child.stdin.write(encode([config, expected]).encode() + b"\n")
            child.stdin.close()
        except BrokenPipeError:
            raise SystemExit("The two solvers disagree.")
        if child.wait():
            raise SystemExit("Portable solver verification failed.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "path", type=Path, nargs="?", default=ROOT / "artifacts/METIS.html"
    )
    cli.add_argument(
        "--all",
        action="store_true",
        help="Include every published pair of third picks.",
    )
    args = cli.parse_args()
    compare(args.path, args.all)
