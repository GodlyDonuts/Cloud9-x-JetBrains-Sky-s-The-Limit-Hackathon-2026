"""Test the claim that an unseen closing pair poses a new problem.

Role assignments come only from the admitted earlier series. A profile is
the set of simultaneous, injective demands a lineup can staff. See
docs/REPERTOIRE_PROTOCOL.md for the fixed descriptive study.
"""

from __future__ import annotations

import json
from collections import Counter
from functools import lru_cache
from itertools import combinations

from .catalog import ROLES
from .draft import cases, holdout_cases
from .lab import decision
from .players import PLAYERS

CAPS = (1, 2, 5)
JOBS = {"river": ("start", "reach", "anchor", "zone"), "side": ("move", "clear", "reset")}


def choices(mapping, mode, tags, solo=None):
    if mode == "river":
        return [None]
    return [
        mapping[role]
        for role in ("Top", "Mid")
        if "side" in tags[mapping[role]] and (solo is None or mapping[role] == solo)
    ]


def requests(mapping, mode, tags, solo=None, cap=2, held=None):
    """All feasible requests with a reproducible witness for each.

    Partial states need only the vector of filled jobs. The same unprocessed
    champions remain available no matter which processed champions filled it.
    """
    if mode not in JOBS or cap not in CAPS or type(cap) is not int:
        raise ValueError("Unknown assignment policy.")
    if set(mapping) != set(ROLES) or len(set(mapping.values())) != 5:
        raise ValueError("Require five distinct role assignments.")
    jobs = JOBS[mode]
    found = {}
    for wide in choices(mapping, mode, tags, solo):
        if held and wide == held:
            continue
        states = {(0,) * len(jobs): (("side", wide),) if wide else ()}
        for role in ROLES:
            c = mapping[role]
            if c == wide or c == held:
                continue
            # Snapshot prevents reusing this person in the same test.
            for demand, assignment in tuple(states.items()):
                for i, job in enumerate(jobs):
                    if job not in tags[c] or demand[i] >= cap:
                        continue
                    nxt = (*demand[:i], demand[i] + 1, *demand[i + 1 :])
                    states.setdefault(nxt, (*assignment, (job, c)))
        for demand, witness in states.items():
            if demand[0]:
                found.setdefault(demand, witness)
    return found


def shortage(mapping, mode, tags, demand):
    """A Hall witness for each possible choice of wide player.

    A set of job types that requires more players than their combined
    neighborhood can supply. Include every requested copy of those types.
    """
    jobs = JOBS[mode]
    wanted = [i for i, x in enumerate(demand) if x]
    result = []
    for solo in choices(mapping, mode, tags):

        def candidates():
            for size in range(1, len(wanted) + 1):
                for indices in combinations(wanted, size):
                    people = [
                        mapping[r]
                        for r in ROLES
                        if mapping[r] != solo and any(jobs[i] in tags[mapping[r]] for i in indices)
                    ]
                    need = sum(demand[i] for i in indices)
                    if len(people) < need:
                        yield dict(solo=solo, jobs=[jobs[i] for i in indices], need=need, people=people)

        witness = next(candidates(), None)
        if witness is None:
            raise ValueError("This lineup can fill the request.")
        result.append(witness)
    return result


def separating_tests(masks, costs):
    """Fewest tests distinguishing every lineup with a staffing gap.

    An integer mask names the lineups that fail one demand. At each step
    pick a yet-uncovered lineup with the fewest ways to disqualify it.
    """
    if len(masks) != len(costs):
        raise ValueError("Missing test costs.")
    todo = 0
    for mask in masks:
        todo |= mask
    order = sorted(range(len(masks)), key=lambda i: (costs[i], i))
    useful = []
    for i in order:
        if masks[i] and not any((masks[i] | masks[j]) == masks[j] for j in useful):
            useful.append(i)
    witnesses = sorted(
        [
            (1 << j, tuple(i for i in useful if masks[i] & (1 << j)))
            for j in range(todo.bit_length())
            if todo & (1 << j)
        ],
        key=lambda entry: (len(entry[1]), entry[0]),
    )

    @lru_cache(None)
    def best(left):
        if not left:
            return 0, 0, ()
        options = next(indices for bit, indices in witnesses if left & bit)
        values = []
        for i in options:
            count, work, ids = best(left & ~masks[i])
            values.append((count + 1, work + costs[i], tuple(sorted((*ids, i)))))
        return min(values)

    return best(todo)[2]


def history(scouter, source=PLAYERS):
    """Join to the opposing five without opening any later game."""
    rows, missing = [], []
    for index, game in enumerate(scouter["games"]):
        ref = f"{game['series']}/{game['game']}"
        row = source.get(ref)
        other = row and row.get(game["vs"])
        if not other or set(other) != set(ROLES):
            missing.append(index)
            continue
        mapping = {r: other[r][1] for r in ROLES}
        if set(mapping.values()) != set(game["faced"]) or len(set(mapping.values())) != 5:
            raise ValueError("A published opposing lineup disagrees with the earlier draft.")
        rows.append(dict(index=index, mapping=mapping, ref=row["ref"], series=game["series"]))
    return rows, missing


def branch(state, plan, exposure, rows, cap, detail=False, held=None):
    mode, tag = plan["mode"], state["tags"]
    prior = state["scouts"]["S"]["games"]
    options = requests(plan["mapping"], mode, tag, plan["solo"], cap, held)
    if not options:
        return dict(
            evaluable=False, mode=mode, pair=plan["pair"], reason="No qualifying request in this lineup."
        )
    if not rows:
        return dict(
            evaluable=False, mode=mode, pair=plan["pair"], reason="No verified earlier opposing lineups."
        )
    eligible = {(x["at"], x["game"], x["team"]) for x in exposure["games"]}
    selected = set(plan["mapping"].values())
    closing = set(plan["pair"])
    ordered = sorted(options, key=lambda x: (sum(x), x))
    all_rows, matches, excluded, profiles = [], [], [], []
    masks = [0] * len(ordered)
    for i, row in enumerate(rows):
        g = prior[row["index"]]
        mapped = row["mapping"]
        historical = requests(mapped, mode, tag, cap=cap)
        profiles.append(historical)
        others = set(mapped.values())
        separate = len(selected & others) <= 2 and closing.isdisjoint(others)
        open_pair = (g["at"], g["game"], g["vs"]) in eligible
        short = [n for n, demand in enumerate(ordered) if demand not in historical]
        for n in short:
            masks[n] |= 1 << i
        observed = dict(
            **row,
            full=not short,
            same=options.keys() == historical.keys(),
            separate=separate,
            eligible=open_pair,
            passed=len(ordered) - len(short),
            overlap=len(selected & others),
        )
        all_rows.append(observed)
        if not short:
            matches.append(observed)
        elif separate:
            excluded.append(observed)
    clean = [x for x in matches if x["separate"]]
    costs = [len(options[demand]) for demand in ordered]
    menu = separating_tests(masks, costs)
    report = dict(
        evaluable=True,
        mode=mode,
        pair=plan["pair"],
        requests=len(ordered),
        available=len(all_rows),
        same=sum(x["same"] for x in all_rows),
        independentSame=sum(x["same"] for x in clean),
        overlappingOpportunities=sum(x["eligible"] for x in clean),
        distinctOpportunities=sum(x["separate"] and x["eligible"] for x in all_rows),
        matching=len(matches),
        independent=len(clean),
        distinct=len(clean) + len(excluded),
        matchingSeries=len({x["series"] for x in matches}),
        independentSeries=len({x["series"] for x in clean}),
        eligible=sum(x["eligible"] for x in all_rows),
        eligibleMatches=sum(x["eligible"] for x in matches),
        probes=len(menu),
    )
    if detail:
        # A witness remains useful when every prior lineup covers everything.
        show = menu or (max(range(len(ordered)), key=lambda i: (costs[i], -i)),)
        scripts = []
        for n in (*show, *(i for i in range(len(ordered)) if i not in show)):
            demand = ordered[n]
            tests = {}
            for i, row in enumerate(rows):
                mapping = row["mapping"]
                key = row["index"]
                if masks[n] & (1 << i):
                    tests[key] = dict(gap=shortage(mapping, mode, tag, demand))
                else:
                    tests[key] = dict(assignment=profiles[i][demand])
            scripts.append(
                dict(
                    demand=demand,
                    assignment=options[demand],
                    tests=tests,
                    matches=len(rows) - masks[n].bit_count(),
                )
            )
        report.update(rows=all_rows, scripts=scripts, jobs=JOBS[mode])
    return report


def compare(state, cap=2, detail=True, held=None):
    result = state.get("result", {})
    if "plans" not in result:
        raise ValueError("Choose a supported Cloud9 first-seat opening at turn 17.")
    if type(cap) is not int or cap not in CAPS:
        raise ValueError("Choose a cap of one, two or five.")
    if held is not None and (not isinstance(held, str) or held not in ROLES):
        raise ValueError("Choose an existing role to hold out.")
    earlier = state["scouts"]["S"]
    rows, missing = history(earlier)
    return dict(
        cap=cap,
        held=held,
        before=state["before"],
        team=earlier["team"],
        missing=missing,
        games=len(earlier["games"]),
        series=len({g["series"] for g in earlier["games"]}),
        routes=[
            branch(state, p, u, rows, cap, detail, p["mapping"].get(held))
            for p, u in zip(result["plans"], result["unseen"])
        ],
    )


def report(payload):
    config = payload.get("config")
    if not isinstance(config, dict):
        raise ValueError("Supply the draft configuration.")
    return compare(decision(config), payload.get("cap", 2), held=payload.get("held"))


def totals(records):
    def summarize(seq):
        return dict(
            routes=len(seq), games=len({r["id"] for r in seq}), series=len({r["series"] for r in seq})
        )

    valid = [x for x in records if x["evaluable"]]
    unseen = [x for x in records if x["unseen"]]
    scored = [x for x in unseen if x["evaluable"]]
    clean = [x for x in scored if x["independent"]]
    return dict(
        proposed=summarize(records),
        evaluable=summarize(valid),
        unseen=summarize(unseen),
        scored=summarize(scored),
        counterexamples=summarize(clean),
        noDifferent=summarize([x for x in scored if not x["independent"]]),
        withSameOptions=summarize([x for x in scored if x["independentSame"]]),
        withOpportunity=summarize([x for x in scored if x["overlappingOpportunities"]]),
        noAnalogue=summarize([x for x in scored if not x["matching"]]),
        byMode={
            k: dict(Counter(x["mode"] for x in group))
            for k, group in (
                ("inGroup", scored),
                ("counterexamples", clean),
                ("noAnalogue", [x for x in scored if not x["matching"]]),
            )
        },
        menu=dict(Counter(x["probes"] for x in valid)),
        missing=sum(x["missing"] for x in records if x["mode"] == "river"),
    )


@lru_cache(maxsize=1)
def audit():
    supported, unsupported = [], []
    reports = {k: [] for k in CAPS}
    windows = cases() + [g for g in holdout_cases() if g["first"] == "Cloud9"]
    for game in windows:
        state = decision({"id": game["id"]})
        result = state["result"]
        if "plans" not in result:
            unsupported.append(dict(id=game["id"], reason=result["reason"], series=game["series"]))
            continue
        supported.append(game["id"])
        for cap in CAPS:
            study = compare(state, cap, False)
            for p, u, r in zip(result["plans"], result["unseen"], study["routes"]):
                reports[cap].append(
                    dict(
                        **r,
                        id=game["id"],
                        at=game["at"],
                        game=game["game"],
                        opponent=game["opponent"],
                        series=game["series"],
                        missing=len(study["missing"]),
                        open=u["eligible"],
                        faced=u["faced"],
                        anySlot=len(p["exposure"]),
                        unseen=u["eligible"] >= 5 and not u["faced"] and not p["exposure"],
                    )
                )
    return dict(
        windows=len(windows),
        series=len({g["series"] for g in windows}),
        supported=len(supported),
        unsupported=unsupported,
        summary={k: totals(rows) for k, rows in reports.items()},
        records=reports,
    )


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True, ensure_ascii=False))
