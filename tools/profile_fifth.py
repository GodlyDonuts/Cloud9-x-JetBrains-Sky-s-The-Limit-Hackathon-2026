"""Compare matchup evaluations in the independent checker on the film's fixed plan.

Usage: PYTHONHASHSEED=0 python3 -m tools.profile_fifth
Optionally pass --helpers /path/to/PyCharm/Contents/plugins/python-ce/helpers
to collect snapshots with the PyCharm profiling helper. See docs/WORKFLOW.md.
"""

import argparse
import cProfile
import json
from pathlib import Path
import pstats
import sys

from tools.verify_fifth import Audit, BAN, K

BOOK = (
    ("Gnar", "Malphite"),
    ("Jax", "Ambessa"),
    (K, "Nidalee"),
    ("Kennen", "Skarner"),
    ("Jayce", "Wukong"),
)


class Original(Audit):
    """Reference loop from the previous checker, retained for reproducibility."""

    def literal(self, rows, targets=BAN):
        """Walk the actual ban order. Decode only distinct (12, banned) sets."""
        assert all(r in self.cards for r in rows)
        assert set().union(*rows).isdisjoint(targets)
        count = groups = 0
        for a in sorted(self.thirds):
            free = self.free - {a}
            attack = set().union(*rows)
            relevant = attack | set().union(
                *(lasts for (t, _), lasts in self.ends.items() if t == a)
            )
            relevant.update(f for t, f in self.ends if t == a)
            trials = {}
            for b in free:
                c = next(
                    n for n in [targets[0], *self.neutral[:4]] if n in free and n != b
                )
                for d in free - {b, c}:
                    e = next(
                        n
                        for n in [targets[1], *self.neutral[:4]]
                        if n in free and n not in (b, c, d)
                    )
                    bans = frozenset((b, c, d, e))
                    assert len(bans) == 4
                    trials.setdefault(bans & relevant, bans)
                    count += 1
            for bans in trials.values():
                has_fourth = False
                for (third, f), pool in self.ends.items():
                    if third != a or f in bans or not pool - bans:
                        continue
                    has_fourth = True
                    for r in rows:
                        if not bans.isdisjoint(r):
                            continue
                        lasts = pool - bans - set(r)
                        if lasts and all(self.win(r, a, f, n) for n in lasts):
                            break
                    else:
                        raise AssertionError((a, bans, f, rows))
                assert has_fourth
                groups += 1
        assert count == len(self.thirds) * 140 * 138
        return count, groups


def record(implementation, helpers=None, snapshot=None):
    audit = implementation(1)
    if helpers:
        from run_profiler import Profiler  # PyCharm's bundled helper, optional

        profiler = Profiler()
        profiler.start_profiling()
        n, groups = audit.literal(BOOK)
        profiler.stop_profiling()
        profiler.dump_snapshot(str(snapshot))
        stats = pstats.Stats(str(snapshot))
    else:
        profiler = cProfile.Profile()
        n, groups = profiler.runcall(audit.literal, BOOK)
        stats = pstats.Stats(profiler)
    calls = sum(
        stat[1]
        for (file, _, function), stat in stats.stats.items()
        if Path(file).name == "verify_fifth.py" and function == "win"
    )
    return {"histories": n, "groups": groups, "matchup_checks": calls}


def profile(helpers=None, output=None):
    if helpers:
        helpers = helpers.resolve()
        if not (helpers / "profiler/run_profiler.py").is_file() or not output:
            raise ValueError("Pass the PyCharm helpers directory and a snapshot folder.")
        sys.path[:0] = [
            str(helpers / path) for path in ("profiler", "third_party/thriftpy", "pydev", ".")
        ]
    if output:
        output.mkdir(exist_ok=True, parents=True)
    rows = {
        label: record(impl, helpers, output / f"{label}.pstat" if output else None)
        for label, impl in [("before", Original), ("after", Audit)]
    }
    if not all((r["histories"], r["groups"]) == (502320, 5965) for r in rows.values()):
        raise ValueError("The two versions must visit the same fixed draft case.")
    before, after = (r["matchup_checks"] for r in rows.values())
    if not 0 < after < before:
        raise ValueError("No reduction found. Check the profiler backend.")
    report = {
        "backend": "PyCharm profiler helper" if helpers else "cProfile",
        "plan": BOOK,
        **rows,
        "reduction_percent": round(100 * (1 - after / before), 2),
    }
    if output:
        (output / "profile.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--helpers", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    print(json.dumps(profile(args.helpers, args.output), indent=2))
