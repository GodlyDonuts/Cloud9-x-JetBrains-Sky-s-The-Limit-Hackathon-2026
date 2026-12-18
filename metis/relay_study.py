"""Rebuild the small offline index of solved counterfactuals.

The index supplies instant comparisons. Any chosen history can be replayed
from the player tables with the live solver, independently of this file.
"""

import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path
from time import perf_counter

from .catalog import TAGS
from .relay import Exercise, GOALS, VARIANTS
from .relay_graph import pivots, rewind

OUTPUT = Path(__file__).with_name("open") / "relay-evaluation.json"


def signature():
    before = Exercise()
    dependencies = dict(
        games=before.previous + [before.prefix],
        available=before.free,
        tags=TAGS,
        goals=GOALS,
        cases={name: vars(rules) for name, rules in VARIANTS.items()},
    )
    key = hashlib.sha256(json.dumps(dependencies, sort_keys=True).encode())
    for file in ("roster-window.json", "earlier-roles.json"):
        key.update(OUTPUT.with_name(file).read_bytes())
    return key.hexdigest()


def row(study, opener):
    replies = study.thirds(opener)
    tests = {n: study.branch(opener, n).guarantees() for n in replies}
    return dict(
        replies=replies, **{g: [n for n in replies if tests[n][g]] for g in GOALS}
    )


def measure(case):
    study = Exercise(VARIANTS[case])
    if case in ("full", "zyra", "flex"):
        openers = list(study.openers)
    elif case.startswith("fifth-"):
        openers = ["Annie"]
    elif case in ("signal", "pin"):
        openers = ["Sejuani", "Skarner", "Jax", "Taliyah", "Vi"]
    elif case.startswith("pin-"):
        openers = ["Taliyah", "Sejuani"]
    elif case.startswith("tf"):
        openers = ["Twisted Fate"]
    else:
        openers = ["Taliyah"]
        if (
            case in ("archive", "jungle", "top", "senior", "zyra", "shove", "one")
            and "Sejuani" in study.openers
        ):
            openers.append("Sejuani")
        if case in ("fresh", "archive", "one") and "Twisted Fate" in study.openers:
            openers.append("Twisted Fate")
        if case == "fresh" and "Ryze" in study.openers:
            openers.append("Ryze")
    return case, {p: row(study, p) for p in openers}


def rebuild(jobs=1):
    order = list(VARIANTS)
    if jobs == 1:
        cases = dict(map(measure, order))
    else:
        with ProcessPoolExecutor(max_workers=jobs) as runners:
            cases = dict(runners.map(measure, order))
    return dict(inputs=signature(), early=rewind(), pivots=pivots(), cases=cases)


def pack(report):
    lines = []
    for name, rows in report["cases"].items():
        lines.append(
            json.dumps(name)
            + ":"
            + json.dumps(rows, ensure_ascii=False, separators=(",", ":"))
        )
    header = json.dumps(
        {k: v for k, v in report.items() if k != "cases"}, separators=(",", ":")
    )
    return (header[:-1] + ',\n"cases":{\n' + ",\n".join(lines) + "\n}}\n").encode()


def report():
    result = json.loads(OUTPUT.read_bytes())
    if result["inputs"] != signature():
        raise ValueError("Relay inputs changed. Rebuild the study before replaying it.")
    return result


def load():
    return report()["cases"]


def describe(cases):
    for name, candidate in cases.items():
        solved = [v for v in candidate if candidate[v]["both"]]
        starter = next(
            (c for c in ("Taliyah", "Twisted Fate") if c in candidate),
            next(iter(candidate)),
        )
        study = candidate[starter]
        total = sum(len(v["replies"]) for v in candidate.values())
        print(
            f"{name:<15} {total:>4} branches · {len(solved)}/{len(candidate)} openers with two plans · {starter} "
            + f"{len(study['both'])}/{len(study['replies'])}"
            + (" · " + ", ".join(solved) if solved else "")
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--write", action="store_true")
    action.add_argument("--check", action="store_true")
    parser.add_argument("--jobs", type=int, choices=range(1, 9), default=1)
    args = parser.parse_args()
    if args.write or args.check:
        start = perf_counter()
        data = rebuild(args.jobs)
        body = pack(data)
        print(
            f"Recomputed in {perf_counter() - start:.2f}s · SHA256 {hashlib.sha256(body).hexdigest()}"
        )
        if args.check and body != OUTPUT.read_bytes():
            raise SystemExit("The release comparison differs from the exact solver.")
        if args.write:
            OUTPUT.write_bytes(body)
        describe(data["cases"])
    else:
        describe(load())


if __name__ == "__main__":
    main()
