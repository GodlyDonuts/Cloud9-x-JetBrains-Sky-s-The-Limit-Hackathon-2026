"""Read-only endpoints for the December roster rehearsal.

The graph is a necessary-condition proof. Picking a name always re-enters
the full game tree. A projected ending never supplies a prior decision.
"""

from dataclasses import replace
from functools import lru_cache

from .catalog import ROLES
from .clubs import CURRENT, earlier, evidence, lane_opponents, last_seats
from .draft import picks
from .fifth import inputs as fifth_inputs
from .relay import GOALS, MODES, PATCH, VARIANTS, exercise
from .relay_book import ledger, practice
from .relay_graph import FIRST, FOLLOW, OPEN, REPLY, opening
from .relay_study import report


@lru_cache(maxsize=1)
def comparisons():
    return report()


@lru_cache(maxsize=1)
def samples():
    return evidence(), earlier(), evidence(senior=True)


def card(name, champion):
    current, previous, senior = samples()
    if name not in current or champion not in exercise().tags:
        raise ValueError("Choose a known player and champion.")
    return dict(
        player=name,
        champion=champion,
        starts=current[name].get(champion, ()),
        earlier=previous[name].get(champion, ()),
        senior=len(senior[name].get(champion, ())),
        total=sum(map(len, current[name].values())),
    )


@lru_cache(maxsize=1)
def desk():
    study = exercise()
    current, past, senior = samples()

    def tally(player, rows):
        return sum(map(len, rows[player].values()))

    evidence_rows = {
        n: dict(
            total=tally(n, current),
            senior=tally(n, senior),
            past=tally(n, past),
            champs={
                c: [len(rows[n].get(c, ())) for rows in (current, senior, past)]
                for c in sorted(current[n].keys() | past[n].keys())
            },
        )
        for n in current
    }
    yeon = {g["ref"] for g in current["Yeon"]["Yunara"]}
    duo = [g for g in current["CoreJJ"]["Lulu"] if g["ref"] in yeon]
    return dict(
        **comparisons(),
        practice=practice(),
        graphs=opening(),
        players=CURRENT,
        lastSeats=last_seats(),
        fifth=fifth_inputs(),
        opponents=lane_opponents(),
        roles=ROLES,
        counts=evidence_rows,
        duo=duo,
        starts=card("Loki", OPEN)["starts"],
        patch=PATCH,
        prefix=study.prefix,
        previous=[picks(g) for g in study.previous],
        available=study.free,
    )


# Prioritize a short human-readable counter. Filter by the solved
# actions first, so a displayed preference never changes the answer.
BAN_PREFERENCE = (
    (FIRST, "Poppy", "Xin Zhao", "Kennen", "Zyra", "Gnar"),
    ("Poppy", "Gragas", "Maokai", "K'Sante", "Xin Zhao", "Gnar"),
    (FOLLOW, "Zyra", "Xin Zhao", "Poppy", "Gnar", "Jax"),
    ("Maokai", "Xin Zhao", "K'Sante", "Gragas", "Poppy", "Gnar", "Wukong"),
)
FOURTH_PREFERENCE = (
    "Gragas",
    "Poppy",
    "K'Sante",
    "Ambessa",
    "Wukong",
    "Ezreal",
    "Maokai",
)


def prefer(legal, ranking):
    return next((n for n in ranking if n in legal), legal[0])


def continuation(branch, goal, forced):
    """At each turn, keep all securing options. Tie-breaks only pick a witness."""
    policy = branch.policy(goal)
    path = []
    selected = []
    for i, ranking in enumerate(BAN_PREFERENCE):
        eligible = [n for n in branch.free if n not in selected]
        holds = policy.options(selected)
        good = holds if i % 2 else [n for n in eligible if n not in holds]
        # When both paths cannot be protected, keep at least one if possible.
        if i % 2 and not good and goal != "either":
            good = branch.policy("either").options(selected)
        auto = prefer(good or eligible, ranking)
        taken = forced[i] if i < len(forced) else auto
        path.append(
            dict(
                turn=13 + i,
                chosen=taken,
                preferred=auto,
                holds=holds,
                available=len(eligible),
                keeps=taken in holds,
            )
        )
        selected.append(taken)
    return path, selected


def after_last(rows):
    """A fixed full role vector and an instruction for each surviving last."""
    losses = {}
    for route, live, lost in rows:
        if not live:
            continue
        for seat in route.seats:
            lineup = tuple(seat["mapping"][role] for role in ROLES)
            calls = losses.setdefault(lineup, {})
            other = "side" if route.mode == "river" else "river"
            if not lost or any(not lost & x for x in calls.get(other, ())):
                return True
            calls.setdefault(route.mode, set()).add(lost)
    return False


def score(rows):
    passing = {
        mode: {r.pair for r, live, lost in rows if r.mode == mode and not lost}
        for mode in MODES
    }
    over = {
        mode: {
            tuple(seat["mapping"][role] for role in ROLES)
            for r, live, lost in rows
            if r.mode == mode and not lost
            for seat in r.seats
        }
        for mode in MODES
    }
    river, side = passing.values()
    return dict(
        river=len(river),
        side=len(side),
        both=bool(river and side and len(river | side) > 1),
        either=bool(river or side),
        react=bool(river or side or after_last(rows)),
        same=bool(over["river"] & over["side"]),
        pairs=len({r.pair for r, live, lost in rows}),
    )


def ending(branch, blocked, fourth):
    rows = branch.answers(blocked, fourth)
    study = branch.study
    trials = []
    for i, (r, possible, lost) in enumerate(rows):
        trials.append(
            dict(
                id=i,
                mode=r.mode,
                pair=r.pair,
                seats=r.seats,
                tools=r.tags,
                lasts=branch.names(possible),
                lost=branch.names(lost),
            )
        )
    enemies = {}
    for last, tools in sorted(branch.lasts[fourth].items()):
        if not branch.codes[last] & blocked:
            seats = study.replies[branch.third][tuple(sorted((fourth, last)))]
            enemies[last] = dict(seats=seats, tools=tools)
    return dict(trials=trials, enemies=enemies)


def clock_inputs(branch, selected, mask):
    """All inputs for comparing commitment times after the same 15 turns.

    The client uses this smaller, symmetric edge list to synthesize a
    verbal cue across all 17/20 orders. No recommended call is embedded.
    """
    available = dict(routes=[], edges=[])
    removed = dict(routes=[], edges=[])
    for r in branch.routes:
        group = removed if mask & r.denied else available
        group["routes"].append([r.pair, r.mode, r.seats, r.tags])
    for f, endings in branch.lasts.items():
        for n, tools in sorted(endings.items()):
            if n <= f:
                continue
            group = removed if mask & (branch.codes[f] | branch.codes[n]) else available
            group["edges"].append([f, n, tools])
    # Reconstitute the pre-ban game for the adversarial turn-13 search.
    # Each pair and assignment is sent once. No historical statistics or
    # policy choices are needed to compute a targeted denial.
    if (branch.opener, branch.third) == ("Sejuani", "Ezreal"):
        available["removed"] = removed
    return dict(early=branch.policy("either").options(selected[:3]), **available)


@lru_cache(maxsize=12)
def branch_for(key, mid, opener, third):
    rule = VARIANTS[key]
    if mid != rule.mid:
        rule = replace(rule, mid=mid)
    return exercise(rule).branch(opener, third)


@lru_cache(maxsize=48)
def play(key, mid, opener, third, goal, forced, fourth):
    branch = branch_for(key, mid, opener, third)
    study = branch.study
    branch.mask_of(forced)
    path, selected = continuation(branch, goal, forced)
    mask = branch.mask_of(selected)
    outcomes = {f: score(branch.answers(mask, f)) for f in branch.fourths(mask)}
    if fourth and fourth not in outcomes:
        raise ValueError("Choose a Liquid fourth with a possible last pick.")
    if not fourth and outcomes:
        # Show a real counterexample whenever the goal fails. Prefer the
        # same visible fourth when comparing multiple ban decisions.
        broken = [f for f, d in outcomes.items() if not d[goal]]
        fourth = prefer(
            broken or list(outcomes),
            FOURTH_PREFERENCE,
        )
    details = ending(branch, mask, fourth) if fourth else dict(trials=[], enemies={})
    guarantees = branch.guarantees()
    row = comparisons()["cases"].get(key, {}).get(opener)
    if row and mid == "Viktor":
        if any((third in row[g]) != guarantees[g] for g in GOALS):
            raise ValueError(
                "Live results differ from the comparison. Rebuild the study."
            )
    return dict(
        case=key,
        mid=mid,
        opener=opener,
        third=third,
        goal=goal,
        guarantees=guarantees,
        prefix=study.prefix,
        locks=sorted(study.locked),
        picks=study.picks,
        pools=study.pools,
        edits=study.edits,
        path=path,
        bans=selected,
        available=branch.free,
        fourths=outcomes,
        sheet=ledger(branch, mask),
        fourth=fourth,
        **(dict(clock=clock_inputs(branch, selected, mask)) if goal == "react" else {}),
        **details,
    )


def api(config):
    if not isinstance(config, dict):
        raise ValueError("Use a relay settings object.")
    if not config:
        return desk()
    if set(config) == {"player", "champion"} and all(
        type(n) is str for n in config.values()
    ):
        return card(config["player"], config["champion"])
    allowed = {"case", "mid", "opener", "third", "bans", "fourth", "goal"}
    if set(config) - allowed or any(
        type(value) is not str for k, value in config.items() if k != "bans"
    ):
        raise ValueError("Choose a valid study and actions.")
    key = config.get("case", "flex")
    if key not in VARIANTS:
        raise ValueError("Choose a known study.")
    mid = config.get("mid", "Viktor")
    if mid != "Viktor" and (key != "early" or not comparisons()["pivots"].get(mid)):
        raise ValueError("Choose an available mid from the earlier Maokai study.")
    goal = config.get("goal", "both")
    if goal not in GOALS:
        raise ValueError("Unknown guarantee.")
    bans = config.get("bans", [])
    if type(bans) is not list or len(bans) > 4 or any(type(n) is not str for n in bans):
        raise ValueError("Choose up to four distinct bans.")
    default = (
        "Annie"
        if key.startswith("fifth-")
        else "Twisted Fate" if key.startswith("tf") else OPEN
    )
    opener = config.get("opener", default)
    third = config.get("third", REPLY)
    return play(key, mid, opener, third, goal, tuple(bans), config.get("fourth"))
