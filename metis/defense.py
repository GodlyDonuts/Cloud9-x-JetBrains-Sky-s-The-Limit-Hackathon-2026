"""Second-selection draft defense. Utilities count modeled checks passed by the opponent."""

from collections import defaultdict

from .draft import completions, picks, validate
from .search import _plans, evaluate, features


def _window(state):
    if state["first"] == "Cloud9":
        raise ValueError("Use a Cloud9 second-selection draft.")
    games = state["games"]
    locked = validate(games)
    prefix = games[-1]
    if len(prefix) != 16:
        raise ValueError("Complete exactly 16 actions to enter the fourth-pick window.")
    ours, enemy = picks(prefix, "S"), picks(prefix, "F")
    denied = locked.union(prefix)
    my_ends = completions(ours, state["pools"]["F"], denied)
    their_ends = completions(enemy, state["pools"]["S"], denied)
    seconds = defaultdict(dict)
    for pair, mappings in sorted(my_ends.items()):
        a, b = pair
        seconds[a][b] = mappings
        seconds[b][a] = mappings
    return ours, enemy, seconds, my_ends, their_ends


def _pair_result(pair, modes, tests, counts):
    """Compare the same S5 menu before and after revealing the intended plan."""
    row = dict(
        pair=pair,
        plans=modes,
        answers=len(tests),
        roleGap=not tests,
        hidden=None,
        informed=None,
        bestLast=None,
        informedLast={},
        ambiguity=None,
        optimalLast=[],
        legalLast=[],
    )
    if tests and modes:
        scores = {last: {mode: sum(checks[mode]) for mode in modes} for last, checks in tests.items()}

        def preference(last):
            return (-counts.get(last, 0), last)

        worst_by_last = {last: max(values.values()) for last, values in scores.items()}
        hidden_score = min(worst_by_last.values())
        optimal = sorted(c for c, worst in worst_by_last.items() if worst == hidden_score)
        hidden = min(optimal, key=preference)
        informed = {mode: min(tests, key=lambda c: (scores[c][mode], preference(c))) for mode in modes}
        informed_score = max(scores[last][mode] for mode, last in informed.items())
        row.update(
            hidden=hidden_score,
            informed=informed_score,
            bestLast=hidden,
            informedLast=informed,
            ambiguity=hidden_score - informed_score,
            optimalLast=optimal,
        )
    else:
        row["legalLast"] = sorted(tests)
    return row


def _tests(plans, defense):
    return {p["mode"]: evaluate(p["mode"], p["features"], defense, clear=p["clear"]) for p in plans}


def _opponent_plans(state, enemy, their_ends):
    plans = defaultdict(list)
    for plan in _plans(
        enemy,
        their_ends,
        state["scouts"]["S"]["counts"],
        state["tags"],
        state["rejoin"],
        state["sequential"],
    ):
        plans[plan["pair"]].append(plan)
    return plans


def _answer(games, fourth, pair, responses, opponent, plans, stats, counts):
    available = sorted(c for c in responses if c not in pair)
    tests = {c: _tests(plans, stats[c]) for c in available}
    row = _pair_result(pair, [p["mode"] for p in plans], tests, counts)
    alternatives = []
    for last in available:
        checks = {}
        for plan in plans:
            mode = plan["mode"]
            result = tests[last][mode]
            checks[mode] = dict(
                score=sum(result),
                tests=result,
                mapping=plan["mapping"],
                solo=plan["solo"],
                mover=plan["mover"],
                holder=plan["holder"],
            )
        alternatives.append(
            dict(
                last=last,
                hidden=max((v["score"] for v in checks.values()), default=None),
                checks=checks,
                cloud9=responses[last][0],
                flex=len(responses[last]),
                prior=counts.get(last, 0),
            )
        )
    best = row["bestLast"] or next(iter(available), None)
    visible = [*games[-1], fourth, *pair]
    replay = [*visible, best] if best is not None else None
    validate(games[:-1] + [replay if replay else visible])
    row.update(
        alternatives=alternatives,
        opponent=opponent,
        replay=replay,
        visible=visible,
        blockedLast=sorted(set(responses).intersection(pair)),
    )
    return row


def answer(state, fourth, pair):
    """All legal S5 answers for one visible, unordered F4/F5 pair."""
    if (
        not isinstance(pair, (list, tuple))
        or len(pair) != 2
        or any(not isinstance(c, str) for c in pair)
    ):
        raise ValueError("Choose a role-complete opponent pair.")
    pair = tuple(sorted(pair))
    ours, enemy, seconds, _, their_ends = _window(state)
    if not isinstance(fourth, str) or fourth not in seconds:
        raise ValueError("Choose a role-complete Cloud9 fourth pick.")
    if pair not in their_ends or fourth in pair:
        raise ValueError("Choose a role-complete opponent pair available after Cloud9's fourth.")
    responses = seconds[fourth]
    plans = _opponent_plans(state, enemy, {pair: their_ends[pair]})
    return _answer(
        state["games"],
        fourth,
        pair,
        responses,
        their_ends[pair][0],
        plans[pair],
        {c: features([*ours, fourth, c], state["tags"]) for c in responses},
        state["scouts"]["F"]["counts"],
    )


def _worst(rows, field):
    return max(
        (row for row in rows if row[field] is not None),
        key=lambda row: (row[field], len(row["plans"])),
        default=None,
    )


def _rank(row):
    return (
        not row["viable"],
        bool(row["roleGaps"]),
        row["hidden"] is None,
        row["hidden"],
        row["unscored"],
        row["informed"],
        -row["prior"],
        row["name"],
    )


def defense(state, selected=None):
    """Find min(S4) max(F4/F5) min(S5) max(hidden tactic) over modeled support."""
    ours, enemy, seconds, my_ends, their_ends = _window(state)
    search = dict(ourPairs=len(my_ends), theirPairs=len(their_ends), fourths=len(seconds))
    result = dict(
        search=search,
        fourths=[],
        selected=None,
        recommended=None,
        replies=[],
        worst=None,
        informedWorst=None,
    )
    if not my_ends:
        result["reason"] = "No role-complete finish for Cloud9. Widen the pools or revise the opening."
        return result
    if len(my_ends) > 1400 or len(my_ends) * len(their_ends) > 1_500_000:
        result["reason"] = (
            "This manual pool is too broad for a live search. Narrow a role or raise the pick threshold."
        )
        return result
    if selected is not None and (not isinstance(selected, str) or selected not in seconds):
        raise ValueError("Choose a role-complete Cloud9 fourth pick.")

    counts = state["scouts"]["F"]["counts"]
    opponent_plans = _opponent_plans(state, enemy, their_ends)
    stats = {pair: features(ours + list(pair), state["tags"]) for pair in my_ends}
    # Each friendly finish has two possible orders. Calculate its feature tests once
    # per opponent pair and reuse them for both legal S4/S5 orders.
    rows = {fourth: [] for fourth in seconds}
    for pair in sorted(their_ends):
        plans = opponent_plans[pair]
        compatible = defaultdict(dict)
        for our_pair in stats:
            a, b = our_pair
            if a in pair or b in pair:
                continue
            tests = _tests(plans, stats[our_pair])
            compatible[a][b] = compatible[b][a] = tests
        modes = [p["mode"] for p in plans]
        for fourth in seconds:
            if fourth not in pair:
                tests = compatible.get(fourth, {})
                rows[fourth].append(_pair_result(pair, modes, tests, counts))

    fourths = result["fourths"]
    for name, replies in rows.items():
        gaps = [r for r in replies if r["roleGap"]]
        unscored = [r for r in replies if not r["roleGap"] and not r["plans"]]
        hidden, informed = _worst(replies, "hidden"), _worst(replies, "informed")
        fourths.append(
            dict(
                name=name,
                replies=len(replies),
                scored=len(replies) - len(gaps) - len(unscored),
                unscored=len(unscored),
                roleGaps=len(gaps),
                viable=hidden is not None and not gaps,
                twoPlan=sum(len(r["plans"]) == 2 and not r["roleGap"] for r in replies),
                hidden=hidden["hidden"] if hidden else None,
                informed=informed["informed"] if informed else None,
                gap=gaps[0]["pair"] if gaps else None,
                coverageGap=unscored[0]["pair"] if unscored else None,
                prior=counts.get(name, 0),
            )
        )
    fourths.sort(key=_rank)
    best = fourths[0]
    if not their_ends:
        result["reason"] = (
            "No role-complete finish for the opponent. Widen the pools or revise the opening."
        )
    elif best["viable"]:
        result["recommended"] = best["name"]
    else:
        result["reason"] = "No fourth pick has both complete role coverage and a scored opponent finish."
    selected = selected or best["name"]
    replies = rows[selected]
    hidden, informed = _worst(replies, "hidden"), _worst(replies, "informed")
    result.update(
        selected=selected,
        replies=replies,
        worst=answer(state, selected, hidden["pair"]) if hidden else None,
        informedWorst=answer(state, selected, informed["pair"]) if informed else None,
    )
    return result


def _replay(case, before, player_minimum):
    from .draft import ARCHIVE
    from .lab import context

    state = context(dict(id=case["id"], before=before, playerMinimum=player_minimum))
    result = defense(state)
    # The finish is revealed after the solution is fixed. Actual S4 and S5
    # test menu coverage. They are never labels for a tactic or its utility.
    fourth, a, b, last = ARCHIVE[case["id"]]["actions"][16:]
    observed_pair = tuple(sorted((a, b)))
    fourths = {row["name"]: row for row in result["fourths"]}
    recommended = fourths.get(result["recommended"])
    observed = fourths.get(fourth)
    detail = None
    if observed:
        replies = (
            result["replies"] if fourth == result["selected"] else defense(state, fourth)["replies"]
        )
        if any(row["pair"] == observed_pair for row in replies):
            detail = answer(state, fourth, observed_pair)
    actual_answer = (
        next((r for r in detail["alternatives"] if r["last"] == last), None) if detail else None
    )
    return dict(
        case,
        cutoff=before,
        search=result["search"],
        reason=result.get("reason"),
        recommended=recommended,
        roleUnsafeFourths=sum(bool(r["roleGaps"]) for r in fourths.values()),
        actual=dict(
            fourth=fourth,
            pair=observed_pair,
            last=last,
            fourthCovered=observed is not None,
            pairCovered=detail is not None,
            lastCovered=actual_answer is not None,
            hidden=detail["hidden"] if detail else None,
            informed=detail["informed"] if detail else None,
            ambiguity=detail["ambiguity"] if detail else None,
            lastScore=actual_answer["hidden"] if actual_answer else None,
        ),
        localPenaltyPairs=sum(
            r["ambiguity"] > 0 for r in result["replies"] if r["ambiguity"] is not None
        )
        if recommended
        else 0,
    )


def audit(player_minimum=1):
    """Walk all second-selection games with series-frozen prior evidence."""
    from .draft import ARCHIVE, second_cases

    starts = {}
    for game in ARCHIVE:
        series = game["series"]
        starts[series] = min(game["at"], starts.get(series, game["at"]))
    records = [_replay(case, starts[case["series"]][:10], player_minimum) for case in second_cases()]
    viable = [row for row in records if row["recommended"]]
    paired_menus = [row for row in records if row["search"]["ourPairs"] and row["search"]["theirPairs"]]
    actual = [row["actual"] for row in records]
    return dict(
        playerMinimum=player_minimum,
        teamMinimum=2,
        cases=len(records),
        series=len({row["series"] for row in records}),
        pairedMenus=len(paired_menus),
        noCloud9Menu=sum(not row["search"]["ourPairs"] for row in records),
        noOpponentMenu=sum(not row["search"]["theirPairs"] for row in records),
        viable=len(viable),
        viableSeries=len({row["series"] for row in viable}),
        casesWithUnsafeFourths=sum(row["roleUnsafeFourths"] > 0 for row in records),
        casesWithUnscoredPairs=sum(row["recommended"]["unscored"] > 0 for row in viable),
        casesWithTwoPlanPairs=sum(row["recommended"]["twoPlan"] > 0 for row in viable),
        casesWithLocalPenalty=sum(row["localPenaltyPairs"] > 0 for row in viable),
        casesWithWorstPenalty=sum(
            row["recommended"]["hidden"] > row["recommended"]["informed"] for row in viable
        ),
        observed={
            key: sum(row[key] for row in actual)
            for key in ("fourthCovered", "pairCovered", "lastCovered")
        },
        observedScored=sum(row["lastScore"] is not None for row in actual),
        observedLocalPenalty=sum(row["ambiguity"] > 0 for row in actual if row["ambiguity"] is not None),
        observedRecommended=sum(r["actual"]["fourth"] == r["recommended"]["name"] for r in viable),
        records=records,
    )


if __name__ == "__main__":
    import argparse
    import json

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--player-minimum",
        type=int,
        choices=range(4),
        default=1,
        help="Use 0 for the catalog sensitivity audit.",
    )
    parser.add_argument("--full", action="store_true", help="Include each historical case.")
    args = parser.parse_args()
    report = audit(args.player_minimum)
    if not args.full:
        report.pop("records")
    print(json.dumps(report, indent=2))
