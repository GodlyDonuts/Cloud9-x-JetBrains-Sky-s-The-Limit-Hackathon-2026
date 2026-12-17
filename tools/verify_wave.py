"""Verify the case 153 wave study with the turn-12 playbook bitsets.

Run python3 -m tools.verify_wave from the repository root. Add --matrix for
every legal ban-effect row, --witnesses for role-by-role decisive replays,
or --variant NAME to audit individual assumptions.
"""

import argparse
from collections import Counter
from itertools import chain, combinations, permutations, product
import json

from metis.catalog import ROLES, TAGS
from metis.draft import history, snapshot, validate
from metis.lab import DEFAULT, context
from metis.playbook import Window

OTHER = "Other"
VARIANTS = {
    "default": {},
    "lower_team_gate": {"minimum": 1},
    "sequential": {"sequential": True},
    "yunara_clear": {"traits": {"Yunara": [*TAGS["Yunara"], "clear"]}},
    "xin_no_reset": {
        "traits": {"Xin Zhao": [tag for tag in TAGS["Xin Zhao"] if tag != "reset"]},
        "sequential": True,
    },
    "gragas_no_start": {
        "traits": {"Gragas": [tag for tag in TAGS["Gragas"] if tag != "start"]},
        "sequential": True,
    },
    "viktor_start": {"traits": {"Viktor": [*TAGS["Viktor"], "start"]}, "sequential": True},
    "player_two": {"playerMinimum": 2, "sequential": True},
    "opponent_two": {"opponentMinimum": 2, "sequential": True},
    "duelist_veto": {"sequential": True},
    "ambessa_start": {"traits": {"Ambessa": [*TAGS["Ambessa"], "start"]}, "sequential": True},
    "jax_start": {"traits": {"Jax": [*TAGS["Jax"], "start"]}, "sequential": True},
    "both_top_starts": {
        "traits": {name: [*TAGS[name], "start"] for name in ("Jax", "Ambessa")},
        "sequential": True,
    },
}


def job_plans(window):
    """Preserve every role mapping and each permissible assignment of jobs."""
    tags = window.s["tags"]
    for pair, mappings in sorted(window.assignments.items()):
        all_tags = Counter(chain.from_iterable(tags[name] for name in (*window.ours, *pair)))
        for mapping in mappings:
            card = dict(pair=pair, mapping=mapping)
            if all_tags["start"] >= 2 and all_tags["zone"]:
                yield dict(card, mode="river", features=all_tags)
            for role in ("Top", "Mid"):
                solo = mapping[role]
                if "side" not in tags[solo]:
                    continue
                four = sorted(set(mapping.values()) - {solo})
                movers = [name for name in four if "move" in tags[name]]
                holders = [name for name in four if "clear" in tags[name]]
                resets = sum("reset" in tags[name] for name in four)
                for holder, mover in product(holders, movers):
                    if holder != mover or window.s["sequential"]:
                        yield dict(
                            card, mode="side", solo=solo, holder=holder, mover=mover, resets=resets
                        )


def audit_window(variant):
    """Build and score the unmodified turn-12 state space with the strict judge."""
    if DEFAULT != 153:
        raise RuntimeError("The default replay no longer identifies June 13 Game 3.")
    games = snapshot(DEFAULT)
    games[-1] = games[-1][:14]
    state = context({"id": DEFAULT, "games": games, "opponentMinimum": 1, **VARIANTS[variant]})
    window = Window(state)
    window.plans = list(job_plans(window))
    window.plan_codes = [sum(window.codes[name] for name in plan["pair"]) for plan in window.plans]
    enemy_tags = {
        pair: Counter(chain.from_iterable(state["tags"][name] for name in (*window.theirs, *pair)))
        for pair in window.enemy
    }

    def judge(plan, fourth, last):
        enemy = enemy_tags[tuple(sorted((fourth, last)))]
        if plan["mode"] == "river":
            ours = plan["features"]
            return (ours["start"] > enemy["reset"] or ours["reach"] > enemy["anchor"],)
        return (plan["resets"] >= enemy["start"] and (variant != "duelist_veto" or not enemy["side"]),)

    # Job-incomplete plans never enter the bitsets. The single judge check is
    # the opposed condition, and prepare separately requires a legal last pick.
    window.prepare(target=1, contract="score", judge=judge)
    return window


def restricted_matrix(window):
    recorded = window.s["games"][-1]
    fixed = sum(window.codes.get(name, 0) for name in recorded[12:14])
    if not window.active(fixed):
        raise ValueError("The recorded first two bans leave no modeled opposing lineup.")
    material = {
        name
        for pair in chain(window.assignments, window.enemy)
        if set(pair).isdisjoint(recorded[12:14])
        for name in pair
    }
    # Select concrete representatives only from public same-patch actions
    # available before the scouting cutoff, so later releases cannot pad a line.
    seen = {name for game in history(window.s["before"], window.s["patch"]) for name in game["actions"]}
    representatives = sorted(seen - material - window.taken - set(recorded[12:14]))
    if len(representatives) < 2:
        raise RuntimeError("Need two distinct historical representatives of the neutral effect.")
    labels = [*sorted(material), OTHER]
    covered_by_fourth = tuple(zip(window.calls, window.contributions(window.used)))
    won = window.success(window.used)
    matrix = {}
    for first in labels:
        first_name = representatives[0] if first == OTHER else first
        first_code = window.codes.get(first_name, 0)
        if first_code not in window.next[fixed]:
            continue
        third = fixed | first_code
        row = matrix[first] = {}
        for second in labels:
            if second == first and second != OTHER:
                continue
            second_name = representatives[1] if second == OTHER else second
            second_code = window.codes.get(second_name, 0)
            if second_code not in window.next[third]:
                continue
            blocked = third | second_code
            leaf = 1 << window.index[blocked]
            row[second] = frozenset(
                fourth for fourth, covered in covered_by_fourth if not covered & leaf
            )
        assert bool(window.finals[third] & won) == any(not misses for misses in row.values()), (
            f"Restricted final bans disagree with the full bitset for {first}"
        )
    return matrix, representatives[:2]


def turn_matrix(variant="default"):
    """Return t15 name -> t16 name -> frozenset of blocked fourth picks.

    A missing ban would exhaust all enemy role-complete lineups or repeat a
    real champion. An empty frozenset certifies coverage. Other denotes one
    legal neutral representative at each stage, with distinct champion names.
    """
    return restricted_matrix(audit_window(variant))[0]


def role_orders(pool, names):
    return {
        order
        for order in permutations(names)
        if all(name in pool[role] for role, name in zip(ROLES, order))
    }


def inspect_reply(window, matrix, second, fourth):
    """Replay every Cloud9 pair and role map on a decisive Annie line."""
    first = "Annie"
    recorded = window.s["games"][-1]
    prefix = [*recorded, first, second, fourth]
    unavailable = set(window.s["locked"]).union(prefix)
    blocked = sum(window.codes.get(name, 0) for name in prefix[12:16])
    plans = window.response(window.used, blocked, fourth)
    enemy_pool = window.s["pools"]["S"]
    enemy_lasts = set()
    for last in sorted(set().union(*enemy_pool.values()) - unavailable):
        actual = role_orders(enemy_pool, [*window.theirs, fourth, last])
        expected = window.enemy.get(tuple(sorted((fourth, last))), ())
        assert actual == {tuple(mapping[role] for role in ROLES) for mapping in expected}
        if actual:
            enemy_lasts.add(last)
    assert enemy_lasts and enemy_lasts == set(window.responses[fourth]) - unavailable
    ally_pool = window.s["pools"]["F"]
    possible = sorted(set().union(*ally_pool.values()) - unavailable)
    ally_completions = {
        pair: roles
        for pair in combinations(possible, 2)
        if (roles := role_orders(ally_pool, [*window.ours, *pair]))
    }
    assert set(ally_completions) == {pair for pair in window.assignments if unavailable.isdisjoint(pair)}
    scout = window.s["scouts"]["F"]
    answers = []
    for pair, actual in ally_completions.items():
        mappings = window.assignments[pair]
        assert actual == {tuple(mapping[role] for role in ROLES) for mapping in mappings}
        assert len(actual) == len(mappings), "Duplicate ally role mapping"
        legal = sorted(enemy_lasts - set(pair))
        for last in legal:
            validate([*window.s["games"][:-1], [*prefix, *pair, last]])
        for mapping in mappings:
            by_role = {role: name for role, name in mapping.items() if name in pair}
            for role, name in by_role.items():
                starts = sum(
                    game.get("players", {}).get(role, [])[:2] == [scout["lineup"][role], name]
                    for game in scout["games"]
                )
                assert starts == scout["played"][role][name] >= window.s["playerMinimum"]
                assert scout["counts"][name] >= window.s["minimum"]
            jobs = []
            for idx, plan in enumerate(window.plans):
                if plan["pair"] != pair or plan["mapping"] != mapping:
                    continue
                failures = tuple(last for last in legal if not all(window.checks(plan, fourth, last)))
                passes = bool(legal) and not failures
                assert passes == (idx in plans)
                jobs.append(
                    dict(
                        mode=plan["mode"],
                        solo=plan.get("solo"),
                        holder=plan.get("holder"),
                        mover=plan.get("mover"),
                        passes=passes,
                        lastPickFailures=failures,
                    )
                )
            answers.append(
                dict(
                    pair=pair,
                    mapping=mapping,
                    jobChecks=jobs,
                    legalLastPicks=legal,
                    closerSupport={
                        role: dict(
                            name=name,
                            player=scout["lineup"][role],
                            priorPlayerStarts=scout["played"][role][name],
                            priorTeamStarts=scout["counts"][name],
                        )
                        for role, name in by_role.items()
                    },
                )
            )
    assert bool(plans) == (fourth not in matrix[first][second]), "Replay disagrees with bitsets."
    return answers


def report(variant, include_matrix=False, include_witnesses=False):
    window = audit_window(variant)
    matrix, representatives = restricted_matrix(window)
    wins = {
        first: [second for second, misses in row.items() if not misses] for first, row in matrix.items()
    }
    result = dict(
        scope="Model-derived, recorded turns 1–14 of case 153",
        cutoff=window.s["before"],
        patch=window.s["patch"],
        legalTerminalBanEffects=sum(len(row) for row in matrix.values()),
        neutralRepresentatives=representatives,
        losingTurn15=[first for first, choices in wins.items() if not choices],
        annieNamedBanEffect="Annie" in matrix,
        annieCoveringTurn16=wins.get("Annie", []),
    )
    if include_matrix:
        result["matrix"] = {
            first: {second: sorted(misses) for second, misses in row.items()}
            for first, row in matrix.items()
        }
    if variant in ("default", "sequential", "yunara_clear"):
        result["annieBlockedFourths"] = {
            second: sorted(misses) for second, misses in matrix["Annie"].items()
        }
        witnesses = inspect_reply(window, matrix, "Gragas", "Wukong")
        result["annieGragasWukong"] = dict(
            roleAssignments=len(witnesses),
            passing=[row for row in witnesses if any(job["passes"] for job in row["jobChecks"])],
        )
        if include_witnesses:
            result["annieGragasWukong"]["assignments"] = witnesses
            result["annieWukongGragas"] = inspect_reply(window, matrix, "Wukong", "Gragas")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--variant", choices=VARIANTS, action="append")
    parser.add_argument("--matrix", action="store_true")
    parser.add_argument("--witnesses", action="store_true")
    args = parser.parse_args()
    print(
        json.dumps(
            {name: report(name, args.matrix, args.witnesses) for name in args.variant or VARIANTS},
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
