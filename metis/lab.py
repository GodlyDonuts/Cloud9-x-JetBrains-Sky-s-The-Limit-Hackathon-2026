"""Assemble an auditable draft decision without looking at the held-back finish."""

from datetime import date, datetime, timedelta
from functools import lru_cache
from itertools import combinations

from .catalog import CHAMPIONS, LANES, ROLES, TAGS
from .patches import unavailable
from .draft import (
    ARCHIVE,
    REPLAYS,
    holdout_cases,
    PICKS,
    SEATS,
    cases,
    completions,
    history,
    picks,
    pool,
    scout,
    snapshot,
    validate,
    second_cases,
    team_side,
    prior_seats,
)
from .players import enrich, played_pool
from .search import CHECKS, solve, role_evidence

DEFAULT = next(
    x["id"]
    for x in cases()
    if x["opponent"] == "Team Liquid" and x["at"].startswith("2026-06-13") and x["game"] == 3
)


LAST_START = max(datetime.fromisoformat(g["at"]) for g in ARCHIVE)
LAST_CUTOFF = (LAST_START + timedelta(hours=6, days=1)).date().isoformat()


def metadata():
    return dict(
        cases=cases()[::-1],
        playoffs=holdout_cases(),
        defenseCases=second_cases()[::-1],
        default=DEFAULT,
        lastCutoff=LAST_CUTOFF,
        lastStart=LAST_START.date().isoformat(),
        roles=ROLES,
        champions=CHAMPIONS,
        lanes=LANES,
        tags=TAGS,
        checks=CHECKS,
        seats=SEATS,
        picks=PICKS,
        teams=sorted({g["first"] for g in ARCHIVE} - {"Cloud9"}),
    )


def context(config):
    index = config.get("id", DEFAULT)
    if type(index) is not int or index not in {
        x["id"] for x in cases() + second_cases() + holdout_cases()
    }:
        raise ValueError("Choose a Cloud9 replay.")
    case = REPLAYS[index]
    holdout = index >= len(ARCHIVE)
    prospective = config.get("prospective", False)
    games = config.get("games", [[]] if prospective else snapshot(index))
    locked = validate(games)
    original_opponent = case["second"] if case["first"] == "Cloud9" else case["first"]
    opponent = config.get("opponent", original_opponent)
    if opponent not in metadata()["teams"]:
        raise ValueError("Select a listed opponent.")
    # Freeze the entire series on its first UTC date, including games after midnight.
    maximum = (
        LAST_CUTOFF
        if prospective or holdout
        else min(g["at"][:10] for g in ARCHIVE if g["series"] == case["series"])
    )
    before = config.get("before", maximum)
    if (
        not isinstance(before, str)
        or date.fromisoformat(before).isoformat() != before
        or before > maximum
        or before < "2000-01-01"
    ):
        raise ValueError("Choose a cutoff no later than the evidence window.")
    patch = ARCHIVE[-1]["patch"] if prospective else case["patch"]
    unreleased = unavailable(patch)
    if any(unreleased.intersection(game) for game in games):
        raise ValueError("This draft uses a champion unavailable on its patch.")
    past = history(before, patch if config.get("patchOnly") else None)
    minimum = config.get("minimum", 2)
    if type(minimum) is not int or minimum not in (1, 2, 3, 4, 5):
        raise ValueError("Use a threshold of one to five picks.")
    first = config.get("first", "Cloud9" if prospective or case["first"] == "Cloud9" else opponent)
    if first not in {"Cloud9", opponent}:
        raise ValueError("Select a valid first team.")
    opposition = config.get("opponentMinimum", minimum)
    if type(opposition) is not int or not 1 <= opposition <= 5:
        raise ValueError("Use a threshold of one to five opposing picks.")
    coverage = config.get("playerMinimum", 1)
    if type(coverage) is not int or coverage not in (0, 1, 2, 3):
        raise ValueError("Select the lane catalog or a supported player threshold.")
    for k in ("prospective", "patchOnly", "roleRule", "sequential", "rejoin"):
        if type(config.get(k, False)) is not bool:
            raise ValueError("Use a true or false assumption.")
    for key in ("edits", "rosters"):
        if not isinstance(config.get(key, {}), dict) or set(config.get(key, {})) - {"F", "S"}:
            raise ValueError("Use a recognized draft team.")
    scouts, pools = {}, {}
    for seat, team in zip("FS", ("Cloud9", opponent)):
        scouts[seat] = enrich(scout(team, past), config.get("rosters", {}).get(seat))
        opened = picks(games[-1][:16], "F" if team == first else "S")
        edits = config.get("edits", {}).get(seat)
        depth = opposition if seat == "S" else minimum
        pools[seat] = pool(scouts[seat], opened, depth, edits)
        if coverage:
            pools[seat] = played_pool(scouts[seat], opened, depth, coverage, edits)
        elif config.get("roleRule"):
            for role in ROLES:
                changes = config.get("edits", {}).get(seat, {}).get(role, {})
                pools[seat][role] = [
                    c
                    for c in pools[seat][role]
                    if changes.get(c)
                    or role_evidence(scouts[seat]["games"], role, c)["counts"]["forced"]
                ]
        if unreleased.intersection(c for names in pools[seat].values() for c in names):
            raise ValueError("This role pool includes a champion unavailable on the patch.")
    tags = TAGS.copy()
    for name, values in config.get("traits", {}).items():
        if (
            name not in CHAMPIONS
            or not isinstance(values, list)
            or len(set(values)) != len(values)
            or any(
                v not in {"start", "zone", "anchor", "side", "move", "clear", "reset", "reach"}
                for v in values
            )
        ):
            raise ValueError("Invalid champion tags.")
        tags[name] = values
    side = config.get("side", "blue" if prospective else team_side(case))
    if side not in ("blue", "red"):
        raise ValueError("Choose blue or red side.")
    historical = (
        not prospective
        and first == case["first"]
        and games == snapshot(index)
        and opponent == original_opponent
        and side == team_side(case)
    )
    return dict(
        games=games,
        first=first,
        playerMinimum=coverage,
        opponentMinimum=opposition,
        sequential=config.get("sequential") is True,
        rejoin=config.get("rejoin") is True,
        scouts=scouts,
        pools=pools,
        tags=tags,
        locked=sorted(locked),
        historical=historical,
        holdout=holdout and not prospective,
        before=before,
        prospective=prospective,
        maximum=maximum,
        priorSeats=prior_seats(index) if historical else [],
        patch=patch,
        unreleased=sorted(unreleased),
        side=side,
        minimum=minimum,
        id=index,
    )


def break_plan(games, plans, pools):
    """Minimum changed S bans plus one legal S4 that denies both exact finishes.

    Keep the rest of the prefix fixed. Demand a witness with two complete lineups.
    Other completions for Cloud9 are deliberately allowed.
    """
    locked = validate(games)
    action = games[-1]
    pairs = [set(p["pair"]) for p in plans]
    targets = sorted(set.union(*pairs))
    for changes in range(3):
        for indices in combinations((14, 12), changes):
            for bans in combinations(targets, changes):
                revised = action.copy()
                for i, champion in zip(indices, bans):
                    revised[i] = champion
                denied = locked.union(revised)
                enemy = completions(picks(revised, "S"), pools["S"], denied)
                allies = completions(picks(revised, "F"), pools["F"], denied)
                for pair in sorted(enemy):
                    for fourth, last in (pair, pair[::-1]):
                        if not all(p.intersection((*bans, fourth)) for p in pairs):
                            continue
                        backup = next((p for p in sorted(allies) if not set(p).intersection(pair)), None)
                        if backup:
                            witness = revised + [fourth, *backup, last]
                            validate(games[:-1] + [witness])
                            return dict(
                                changes=[
                                    dict(turn=i + 1, old=action[i], new=c) for i, c in zip(indices, bans)
                                ],
                                fourth=fourth,
                                witness=witness,
                                backup=backup,
                            )
    return None


def decision(config, with_rank=False):
    state = context(config)
    if len(state["games"][-1]) != 16:
        return state
    from .bridge import opening_approvals

    state["approvals"] = opening_approvals(state, config)
    if state["first"] != "Cloud9":
        from .coverage import practice_menu
        from .defense import defense

        state["result"] = {"reason": "Cloud9 drafts second. Use the defensive analysis."}
        result = defense(state, config.get("fourth"))
        result["practice"] = practice_menu(result["replies"], state["scouts"]["F"]["counts"])
        state["defense"] = result
        return state
    result = solve(
        state["games"],
        state["pools"],
        state["scouts"],
        state["tags"],
        state["rejoin"],
        state["sequential"],
    )
    if "plans" in result:
        result["attack"] = break_plan(state["games"], result["plans"], state["pools"])
        result["unseen"] = []
        prior = history(state["before"], state["patch"] if config.get("patchOnly") else None)
        opponent = state["scouts"]["S"]["team"]
        if with_rank:
            from .replies import rank

            result["scouting"] = rank(
                prior, opponent, state["games"], [r["name"] for r in result["responses"]]
            )
        for p in result["plans"]:
            eligible = []
            for g in prior:
                if g["second"] != opponent:
                    continue
                unavailable = set(g["actions"][:16])
                for h in prior:
                    if h["series"] == g["series"] and h["game"] < g["game"]:
                        unavailable.update(picks(h["actions"]))
                if not unavailable.intersection(p["pair"]):
                    eligible.append(g)
            result["unseen"].append(
                dict(
                    eligible=len(eligible),
                    series=len({g["series"] for g in eligible}),
                    survived=sum(g["actions"][16] not in p["pair"] for g in eligible),
                    games=[
                        dict(
                            at=g["at"],
                            team=g["first"],
                            game=g["game"],
                            fourth=g["actions"][16],
                            pair=g["actions"][17:19],
                        )
                        for g in eligible
                    ],
                    faced=sum(set(g["actions"][17:19]) == set(p["pair"]) for g in eligible),
                )
            )
    state["result"] = result
    return state


def short_result(config):
    s = context(config)
    if s["first"] != "Cloud9":
        raise ValueError("Select Cloud9 first for the two-plan comparison.")
    r = solve(s["games"], s["pools"], s["scouts"], s["tags"], s["rejoin"], s["sequential"])
    if "plans" not in r:
        return dict(minimum=s["minimum"], reason=r["reason"])
    return dict(
        minimum=s["minimum"],
        fixed=r["bestFixed"],
        same=r["same"]["value"],
        delayed=r["floor"],
        gaps=[len(c["gaps"]) for c in r["certificate"]],
        pairs=[p["pair"] for p in r["plans"]],
        replies=r["search"]["replies"],
    )


def stress(config):
    """Remove one assumed job at a time for the ten visible/selected champions."""
    s = context(config)
    if s["first"] != "Cloud9":
        raise ValueError("Select Cloud9 first to test the two-plan assumptions.")
    base = solve(s["games"], s["pools"], s["scouts"], s["tags"], s["rejoin"], s["sequential"])
    if not base.get("plans"):
        return []
    names = set(picks(s["games"][-1])).union(*(p["pair"] for p in base["plans"]))
    rows = []
    for name in sorted(names):
        for tag in s["tags"][name]:
            tags = {**s["tags"], name: [x for x in s["tags"][name] if x != tag]}
            result = solve(s["games"], s["pools"], s["scouts"], tags, s["rejoin"], s["sequential"])
            rows.append(
                dict(
                    champion=name,
                    tag=tag,
                    floor=result.get("floor"),
                    same=result.get("same", {}).get("value"),
                )
            )
    return rows


def reveal(config):
    state = context(config)
    if not state["historical"]:
        raise ValueError("Reopen the original case to see its historical finish.")
    return dict(actions=REPLAYS[state["id"]]["actions"][16:])


@lru_cache(maxsize=1)
def opening():
    return decision({}, with_rank=True)
