"""Retrospective Cloud9 second-seat role concealment under the WAVE checks.

The recorded window stops at turn 16. Cloud9 can choose S5 after F4/F5.
When S4's role is known, the opposing pair may depend on that role. When
it is hidden, one pair must stop every role. Apply the same role and pair
menus in both information states. Scores concern the WAVE rule.
"""

import argparse
from collections import Counter, defaultdict
from itertools import combinations
from math import comb
import json

from .catalog import LANES, ROLES
from .draft import (
    completions,
    history,
    holdout_cases,
    picks,
    second_cases,
    snapshot,
    validate,
)
from .lab import context
from .patches import roster
from .visible import league, precedents, widen
from .wave import plans, threats

CONTROLS = {
    "simultaneous": {"minimum": 2, "opponentMinimum": 1},
    "sequential": {"minimum": 2, "opponentMinimum": 1, "sequential": True},
    "symmetric_two": {"minimum": 2, "opponentMinimum": 2},
    "symmetric_one": {"minimum": 1, "opponentMinimum": 1},
}


def compare(roles, opponent_routes, passing):
    """A fixed answer commits a pair and one of its plans.

    Passing maps (pair, S5) to the route IDs that pass. A stronger
    concealment certificate needs one S5 per pair that defeats all its
    plans, even if the opponent could adapt assignments after seeing S5.
    """
    if len(roles) < 2 or any(not lasts for lasts in roles.values()):
        raise ValueError("Compare at least two roles with partner choices.")
    roles = {role: tuple(sorted(lasts)) for role, lasts in sorted(roles.items())}
    stopping = {role: [] for role in roles}
    no_denial = {role: [] for role in roles}
    witnesses = {}
    common = []
    adaptive_common = []
    empty_roles = 0
    for pair, routes in sorted(opponent_routes.items()):
        fixed_by_role = {}
        defeats = []
        for role, lasts in roles.items():
            available = [c for c in lasts if c not in pair]
            if not available:
                empty_roles += 1
                continue
            scores = {c: passing.get((pair, c), set()) for c in available}
            defeats.extend((role, c) for c, modes in scores.items() if not modes)
            fixed = set.intersection(*(set(modes) for modes in scores.values()))
            fixed_by_role[role] = fixed
            if fixed:
                answer = dict(pair=pair, plans=sorted(fixed), legalLasts=available)
                stopping[role].append(answer)
                if len(available) == len(lasts):
                    no_denial[role].append(answer)
        if len(fixed_by_role) != len(roles):
            continue
        if set.intersection(*fixed_by_role.values()):
            common.append(pair)
        if routes and not defeats:
            adaptive_common.append(pair)
        if routes and defeats:
            witnesses[pair] = defeats

    informed = all(stopping.values())
    playable = bool(opponent_routes) and not empty_roles
    # If the role is revealed after F4, there must be a legal common first
    # champion from which the opponent can complete a fixed answer by role.
    f4 = set.intersection(
        *({c for ans in answers for c in ans["pair"]} for answers in stopping.values())
    )
    concealed = playable and informed and not adaptive_common
    return dict(
        partners=roles,
        opposingPairs=len(opponent_routes),
        scorablePairs=sum(bool(routes) for routes in opponent_routes.values()),
        emptyRoles=empty_roles,
        fixedAnswers=stopping,
        fixedAnswersWithoutDenial=no_denial,
        commonAnswers=common,
        adaptiveCommonAnswers=adaptive_common,
        firstChoicesBeforeReveal=sorted(f4),
        eligible=playable and informed,
        fixedPlanConcealment=playable and informed and not common,
        concealment=concealed,
        concealmentWithoutDenial=concealed and all(no_denial.values()),
        witnesses=[
            dict(pair=pair, replies=replies) for pair, replies in witnesses.items()
        ],
    )


def _fourths(ends):
    fourths = defaultdict(lambda: defaultdict(dict))
    for pair, mappings in sorted(ends.items()):
        for fourth, last in (pair, pair[::-1]):
            for mapping in mappings:
                role = next(r for r, champion in mapping.items() if champion == fourth)
                fourths[fourth][role].setdefault(last, []).append(mapping)
    return fourths


def _defense(champions, tags):
    return {
        job: [champion for champion in champions if job in tags[champion]]
        for job in ("anchor", "start", "reset", "side")
    }


def _cloud9_routes(fourth, roles, enemy_features, enemy_passing, state):
    """Check whether a single S5 leaves a Cloud9 route and stops enemy routes."""
    detail = {}
    for role, partners in sorted(roles.items()):
        our_ends = {tuple(sorted((fourth, c))): maps for c, maps in partners.items()}
        codes = dict.fromkeys((*partners, fourth), 0)
        routes = list(plans(our_ends, state, codes))
        answers = []
        for pair, enemy in enemy_features.items():
            passes = set()
            stops = set()
            for route in routes:
                last = next(c for c in route.pair if c != fourth)
                if last in pair or threats(route, enemy, duel=False):
                    continue
                passes.add(last)
                if not enemy_passing.get((pair, last)):
                    stops.add(last)
            answers.append(dict(pair=pair, passes=sorted(passes), both=sorted(stops)))
        fixed_last = (
            set.intersection(*(set(row["both"]) for row in answers))
            if answers
            else set()
        )
        detail[role] = dict(
            answers=answers,
            fixedLast=sorted(fixed_last),
            withRoute=sum(bool(row["passes"]) for row in answers),
            withRouteAndStop=sum(bool(row["both"]) for row in answers),
        )
    return detail


def _player_evidence(scout, fourth, roles):
    evidence = {}
    for role in sorted(roles):
        player = scout["lineup"][role]
        evidence[role] = [
            dict(
                at=g["at"],
                patch=g["patch"],
                series=g["series"],
                game=g["game"],
                reference=g["reference"],
            )
            for g in scout["games"]
            if tuple(g.get("players", {}).get(role, ())[:2]) == (player, fourth)
        ]
    return evidence


def _test_fourth(fourth, roles, enemy_ends, state, *, detail=True):
    opposing_pairs = {
        pair: maps for pair, maps in enemy_ends.items() if fourth not in pair
    }
    tags = state["tags"]
    lasts = sorted(set().union(*roles.values()))
    codes = dict.fromkeys((c for pair in opposing_pairs for c in pair), 0)
    routes = {pair: [] for pair in opposing_pairs}
    route_data = {}
    route_by_id = {}
    for route_id, route in enumerate(plans(opposing_pairs, state, codes)):
        routes[route.pair].append(route_id)
        route_by_id[route_id] = route
        route_data[route_id] = dict(
            pair=route.pair, mode=route.mode, tags=route.tags, assignments=route.seats
        )
    opened = picks(state["games"][-1], "S")
    cloud9_features = {last: _defense([*opened, fourth, last], tags) for last in lasts}
    passing = defaultdict(set)
    for pair, ids in routes.items():
        for last in lasts:
            if last in pair:
                continue
            for route_id in ids:
                if not threats(
                    route_by_id[route_id], cloud9_features[last], duel=False
                ):
                    passing[pair, last].add(route_id)
    result = compare(roles, routes, passing)
    if not detail:
        return result
    enemy_features = {
        pair: _defense(mappings[0].values(), tags)
        for pair, mappings in opposing_pairs.items()
    }
    scout = state["scouts"]["F"]
    return dict(
        fourth=fourth,
        opposingRoutes=route_data,
        cloud9Assignments=roles,
        cloud9Routes=_cloud9_routes(fourth, roles, enemy_features, passing, state),
        priorEvidence=_player_evidence(scout, fourth, roles),
        prior={
            role: dict(
                player=scout["lineup"][role], starts=scout["played"][role][fourth]
            )
            for role in sorted(roles)
        },
        **result,
    )


def solve(state, fourth=None):
    """Use the historical turn-16 state, or a hypothetical state at that turn."""
    games = state["games"]
    prefix = games[-1]
    if state["first"] == "Cloud9" or len(prefix) != 16:
        raise ValueError("Use a Cloud9 second-selection opening through turn 16.")
    denied = validate(games).union(prefix)
    own = completions(picks(prefix, "S"), state["pools"]["F"], denied)
    opponent = completions(picks(prefix, "F"), state["pools"]["S"], denied)
    fourths = _fourths(own)
    candidates = [
        _test_fourth(name, roles, opponent, state)
        for name, roles in sorted(fourths.items())
        if len(roles) >= 2 and (fourth is None or fourth == name)
    ]
    return dict(ownPairs=len(own), opponentPairs=len(opponent), candidates=candidates)


def windows():
    return second_cases() + [
        case for case in holdout_cases() if case["first"] != "Cloud9"
    ]


def study(index, control="simultaneous"):
    """Return an exact modeled report for one archived second-seat opening."""
    state = context({"id": index, **CONTROLS[control]})
    result = solve(state)
    case = next(case for case in windows() if case["id"] == index)
    return dict(
        case=case,
        cutoff=state["before"],
        observedPrefix=state["games"][-1],
        earlierLocks=state["locked"],
        **result,
    )


def audit(control="simultaneous"):
    return [study(case["id"], control) for case in windows()]


def summarize(rows):
    candidates = [candidate for row in rows for candidate in row["candidates"]]
    both_menus = [row for row in rows if row["ownPairs"] and row["opponentPairs"]]
    return dict(
        windows=len(rows),
        series=len({row["case"]["series"] for row in rows}),
        bothMenus=len(both_menus),
        bothMenusSeries=len({row["case"]["series"] for row in both_menus}),
        flexFourths=len(candidates),
        flexWithOpponent=sum(bool(row["opposingPairs"]) for row in candidates),
        flexWithRoleGap=sum(bool(row["emptyRoles"]) for row in candidates),
        **{
            field: sum(row[field] for row in candidates)
            for field in (
                "eligible",
                "fixedPlanConcealment",
                "concealment",
                "concealmentWithoutDenial",
            )
        },
    )


def _exceptions(state, seat):
    """Yield a missing player-role edge with a club-gated champion."""
    prefix = state["games"][-1]
    blocked = set(prefix).union(state["locked"])
    opened = set(picks(prefix, "S" if seat == "F" else "F"))
    scout = state["scouts"][seat]
    threshold = state["minimum" if seat == "F" else "opponentMinimum"]
    potential = {
        c for c, n in scout["counts"].items() if n >= threshold
    } - blocked | opened
    league_starts = league(state["before"], None)
    for champion in sorted(potential):
        for role in ROLES:
            source = league_starts.get(champion, {}).get(role, 0)
            if champion in state["pools"][seat][role] or (
                not source and role not in LANES[champion]
            ):
                continue
            yield dict(
                seat=seat,
                champion=champion,
                role=role,
                player=scout["lineup"][role],
                clubStarts=scout["counts"][champion],
                priorLCSSeries=source,
                catalogSupport=role in LANES[champion],
            )


def explore(control="simultaneous"):
    """Test a single permission supported by the catalog or an earlier LCS start.

    A Cloud9 permission retains the opponent's original player pool. An
    opponent permission can repair a missing reply pool or test a wider one
    when Cloud9 already has a flexible fourth pick.
    """
    rows = []
    for case in windows():
        state = context({"id": case["id"], **CONTROLS[control]})
        baseline = solve(state)
        tested = []
        hits = []
        for seat, relevant in (
            ("F", baseline["opponentPairs"]),
            ("S", baseline["candidates"]),
        ):
            if not relevant:
                continue
            for exception in _exceptions(state, seat):
                tested.append(exception)
                champion, role = exception["champion"], exception["role"]
                amended = widen(state["pools"][seat], [(role, champion)])
                solve_state = {**state, "pools": {**state["pools"], seat: amended}}
                for result in solve(solve_state)["candidates"]:
                    if result["fixedPlanConcealment"]:
                        evidence = precedents(history(state["before"]), champion, role)
                        hits.append(
                            dict(
                                exception=dict(**exception, precedent=evidence),
                                **result,
                            )
                        )
        rows.append(
            dict(case=case, cutoff=state["before"], exceptions=tested, hits=hits)
        )
    return rows


def _classes(free, relevant):
    """Yield distinct effects and their unordered multiplicity."""
    outside = len(free - relevant)
    if outside > 1:
        yield set(), comb(outside, 2)
    if outside:
        for name in sorted(relevant):
            yield {name}, outside
    for pair in combinations(sorted(relevant), 2):
        yield set(pair), 1


def ban_audit(control="simultaneous"):
    """Does any alternative pair of legal bans buy role concealment?

    Only menu deletion is possible after 14. A flex missing there cannot
    appear at 16. The question is existence, so ban order is immaterial.
    """
    rows = []
    for case in windows():
        games = snapshot(case["id"])
        games[-1] = prefix = games[-1][:14]
        state = context(dict(id=case["id"], games=games, **CONTROLS[control]))
        denied = validate(games) | set(prefix)
        free = roster(state["patch"]) - denied
        ours = completions(picks(prefix, "S"), state["pools"]["F"], denied)
        theirs = completions(picks(prefix, "F"), state["pools"]["S"], denied)
        for fourth, roles in _fourths(ours).items():
            opponents = {k: v for k, v in theirs.items() if fourth not in k}
            if len(roles) < 2 or not opponents:
                continue
            relevant = set().union(*roles.values(), *opponents)
            counts = Counter(checked=0, classes=0, eligible=0, common=0, concealed=0)
            for banned, weight in _classes(free - {fourth}, relevant):
                remaining = {
                    r: {c: m for c, m in lasts.items() if c not in banned}
                    for r, lasts in roles.items()
                }
                flex = {r: m for r, m in remaining.items() if m}
                replies = {
                    p: m for p, m in opponents.items() if not banned.intersection(p)
                }
                if len(flex) < 2 or not replies:
                    continue
                result = _test_fourth(fourth, flex, replies, state, detail=False)
                counts["classes"] += 1
                counts["checked"] += weight
                counts["eligible"] += weight * result["eligible"]
                counts["common"] += weight * (
                    result["eligible"] and bool(result["commonAnswers"])
                )
                counts["concealed"] += weight * result["concealment"]
            rows.append(dict(id=case["id"], fourth=fourth, **counts))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--full", action="store_true", help="Show each recorded opening."
    )
    parser.add_argument(
        "--explore", action="store_true", help="Test single lane exceptions."
    )
    parser.add_argument(
        "--bans", action="store_true", help="Enumerate both remaining bans."
    )
    args = parser.parse_args()
    data = {}
    for control in CONTROLS:
        rows = audit(control)
        data[control] = dict(totals=summarize(rows))
        if args.bans:
            data[control]["bans"] = ban_audit(control)
        if args.explore:
            explorations = explore(control)
            data[control]["exceptions"] = {
                seat: sum(
                    edge["seat"] == seat
                    for row in explorations
                    for edge in row["exceptions"]
                )
                for seat in ("F", "S")
            }
            data[control]["exceptionHits"] = [r for r in explorations if r["hits"]]
        if args.full:
            data[control]["rows"] = rows
    print(json.dumps(data, indent=2))


if __name__ == "__main__":
    main()
