"""Walk all Cloud9 first-seat openings. No model fitting or match outcomes."""
import argparse
import json
import statistics
import time
from functools import lru_cache

from .draft import ARCHIVE, cases
from .lab import decision


def replay(case, minimum=2, rejoin=False, player_minimum=1):
    result = decision(dict(id=case["id"], minimum=minimum,rejoin=rejoin,playerMinimum=player_minimum))["result"]
    item = dict(case, supported="plans" in result)
    if not item["supported"]:
        return dict(item, reason=result["reason"])
    # Read the finish *after* selection. The historical pair is a descriptive
    # check on coverage, never a positive or negative label for tactical value.
    fourth, a, b, _ = ARCHIVE[case["id"]]["actions"][16:]
    observed = next((r for r in result["responses"] if r["name"] == fourth), None)
    return dict(item, irreducible=all(c["gaps"] for c in result["certificate"]), fixed=result["bestFixed"]["value"], same=result["same"]["value"],
                tactic=max(result["tactics"].values()), delayed=result["floor"],
                strict_switch=min(result["switches"]) > 0, fourth_covered=bool(observed),
                reply_changes_choice=bool(observed and
                    observed["details"][0]["score"] != observed["details"][1]["score"]),
                pair_seen=any(set(p["pair"]) == {a, b} for p in result["plans"]),
                pairs=result["search"]["pairs"])


@lru_cache(maxsize=5)
def audit(minimum=2, rejoin=False, player_minimum=1):
    records = [replay(case, minimum, rejoin, player_minimum) for case in cases()]
    valid = [r for r in records if r["supported"]]
    return dict(threshold=minimum,rejoin=rejoin,playerMinimum=player_minimum, cases=len(records), supported=len(valid),
                series=len({r["series"] for r in records}),
                gains={k: sum(r["delayed"] > r[k] for r in valid)
                       for k in ("fixed", "same", "tactic")},
                losses={k: sum(r["delayed"] < r[k] for r in valid)
                        for k in ("fixed", "same", "tactic")},
                irreducible=sum(r["irreducible"] for r in valid),
                coverage=sum(r["fourth_covered"] for r in valid),
                observed_switch=sum(r["reply_changes_choice"] for r in valid),
                strict=sum(r["strict_switch"] for r in valid),
                pair_seen=sum(r["pair_seen"] for r in valid), records=records)


def benchmark(repeat):
    times = []
    for _ in range(repeat):
        for case in cases():
            start = time.perf_counter()
            replay(case)
            times.append((time.perf_counter() - start) * 1000)
    return {"runs": len(times), "median_ms": round(statistics.median(times), 2),
            "p95_ms": round(statistics.quantiles(times, n=100, method="inclusive")[94], 2),
            "max_ms": round(max(times), 2)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--minimum", type=int, choices=range(1, 6), default=2)
    parser.add_argument("--player-minimum", type=int, choices=range(4), default=1, help="0 for the earlier catalog model")
    parser.add_argument("--timing", type=int, default=0, help="Repeat the two-pick threshold audit N times")
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--rejoin", action="store_true")
    opts = parser.parse_args()
    report = audit(opts.minimum,opts.rejoin,opts.player_minimum).copy()
    if not opts.full:
        report.pop("records")
    if opts.timing > 0:
        report["benchmark"] = benchmark(opts.timing)
    print(json.dumps(report, indent=2))
