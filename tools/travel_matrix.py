"""Verify every subset of the LCK-only top appearances and both conditional joins."""

import argparse
from collections import Counter
from itertools import combinations

from metis import travel
from tools.verify_travel import calculate


def certify(additions=(), join=None, late=False):
    solver = travel.model(tuple(additions), (join,) if join else (), late)
    result = travel.cost(solver)
    check = calculate(additions, engage=join, gwen_last=late)
    for primary, independent in (("familiar", "novel"), ("compact", "size")):
        report = result[primary]
        score = (report["newPairs"], report["plans"]) if report else None
        if check[independent + "_first"] != score:
            raise AssertionError(
                (
                    "score",
                    additions,
                    join,
                    primary,
                    score,
                    check[independent + "_first"],
                )
            )
        menus = report["ties"] if report else []
        expected = check[independent + "_ties"]
        given = frozenset(
            frozenset(travel.identity(solver.h.cards[i]) for i in menu)
            for menu in menus
        )
        if given != expected:
            raise AssertionError(("assignments", additions, join, primary))
        for menu in menus:
            bits = sum(1 << i for i in menu)
            if solver.defeats(bits):
                raise AssertionError(("incomplete", menu))
    all_legal = {
        name if name in solver.h.x.codes else "Other" for name in check["forcing"]
    }
    if all_legal != set(result["defeated"]):
        raise AssertionError(("forced bans", additions, join))
    proof = travel.one_pair_proof(solver)
    for record in proof["rows"]:
        key = tuple(sorted(record["roles"].items()))
        failures = {
            name if name in solver.h.x.codes else "Other"
            for name in check["one_new_failures"][key]
        }
        if failures != set(record["firsts"]):
            raise AssertionError(("one-pair failure", record, failures))
    return result


def run(joins, timing=False):
    choices = travel.evidence()["extras"]
    results = Counter()
    for k in range(len(choices) + 1):
        for include in combinations(choices, k):
            for join, late in (
                (j, v)
                for j in joins
                for v in ([False, True] if timing and "Gwen" in include else [False])
            ):
                solution = certify(include, join, late)
                score = solution["familiar"]
                value = (
                    (score["newPairs"], score["plans"], len(score["ties"]))
                    if score
                    else None
                )
                results[
                    join,
                    "20 only"
                    if late
                    else "17 or 20"
                    if "Gwen" in include
                    else "excluded",
                    value,
                    tuple(solution["defeated"]),
                ] += 1
    return results


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument(
        "--joins",
        action="store_true",
        help="repeat each subset with each conditional engage separately",
    )
    args.add_argument(
        "--timing",
        action="store_true",
        help="also test every case that allows Gwen at 20 only",
    )
    options = args.parse_args()
    rows = run([None, *travel.JOINS] if options.joins else [None], options.timing)
    print(
        "Extra engage | Gwen allowed | new pairs, plans, ties | forcing bans | subsets"
    )
    for (join, permit, score, forcing), count in rows.items():
        print(join or "None", permit, score, forcing, count, sep=" | ")
