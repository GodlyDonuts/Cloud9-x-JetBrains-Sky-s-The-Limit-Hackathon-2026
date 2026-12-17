"""Assemble an auditable draft decision without looking at the held-back finish."""
from datetime import date
from functools import lru_cache
from itertools import combinations

from .catalog import CHAMPIONS, LANES, ROLES, TAGS
from .draft import (ARCHIVE, PICKS, SEATS, cases, completions, history, picks, pool,
                    scout, snapshot, validate)
from .players import enrich, played_pool
from .search import CHECKS, solve, role_evidence

DEFAULT = next(x["id"] for x in cases() if x["opponent"] == "Team Liquid"
               and x["at"].startswith("2026-06-13") and x["game"] == 3)


def metadata():
    return dict(cases=cases()[::-1], default=DEFAULT, roles=ROLES, champions=CHAMPIONS,
                lanes=LANES, tags=TAGS, checks=CHECKS, seats=SEATS, picks=PICKS,
                teams=sorted({g["first"] for g in ARCHIVE} - {"Cloud9"}))


def context(config):
    index = config.get("id", DEFAULT)
    if type(index) is not int or index not in {x["id"] for x in cases()}:
        raise ValueError("Choose a Cloud9 first-seat case.")
    case = ARCHIVE[index]
    games = config.get("games", snapshot(index))
    locked = validate(games)
    opponent = config.get("opponent", case["second"])
    if opponent not in metadata()["teams"]:
        raise ValueError("Select a listed opponent.")
    before = config.get("before", case["at"][:10])
    if date.fromisoformat(before).isoformat() != before or before > case["at"][:10]:
        raise ValueError("The cutoff cannot extend beyond the case date.")
    past = history(before, case["patch"] if config.get("patchOnly") else None)
    minimum = config.get("minimum", 2)
    if type(minimum) is not int or minimum not in (1, 2, 3, 4, 5):
        raise ValueError("Use a threshold of one to five picks.")
    first = config.get("first", "Cloud9")
    if first not in {"Cloud9",opponent}:
        raise ValueError("Select a valid first team.")
    opposition = config.get("opponentMinimum",minimum)
    if type(opposition) is not int or not 1 <= opposition <= 5:
        raise ValueError("Use a threshold of one to five opposing picks.")
    coverage = config.get("playerMinimum",1)
    if type(coverage) is not int or coverage not in (0,1,2,3):
        raise ValueError("Select the lane catalog or a supported player threshold.")
    for k in ("patchOnly","roleRule","sequential","rejoin"):
        if type(config.get(k,False)) is not bool:
            raise ValueError("Use a true or false assumption.")
    for key in ("edits","rosters"):
        if not isinstance(config.get(key,{}),dict) or set(config.get(key,{}))-{"F","S"}:
            raise ValueError("Use a recognized draft team.")
    scouts, pools = {}, {}
    for seat, team in zip("FS", ("Cloud9", opponent)):
        scouts[seat] = enrich(scout(team, past), config.get("rosters",{}).get(seat))
        opened = picks(games[-1][:16], "F" if team==first else "S")
        edits = config.get("edits", {}).get(seat)
        depth=opposition if seat=="S" else minimum
        pools[seat] = pool(scouts[seat],opened,depth,edits)
        if coverage:
            pools[seat] = played_pool(scouts[seat],opened,depth,coverage,edits)
        elif config.get("roleRule"):
            for role in ROLES:
                changes = config.get("edits", {}).get(seat, {}).get(role, {})
                pools[seat][role] = [c for c in pools[seat][role] if changes.get(c)
                    or role_evidence(scouts[seat]["games"], role, c)["counts"]["forced"]]
    tags = TAGS.copy()
    for name, values in config.get("traits", {}).items():
        if name not in CHAMPIONS or not isinstance(values, list) or len(set(values)) != len(values) or any(
                v not in {"start", "zone", "anchor", "side", "move", "clear", "reset", "reach"} for v in values):
            raise ValueError("Invalid champion tags.")
        tags[name] = values
    if config.get("side",case["side"]) not in ("blue","red"):
        raise ValueError("Choose blue or red side.")
    return dict(games=games, first=first, playerMinimum=coverage, opponentMinimum=opposition, sequential=config.get("sequential") is True, rejoin=config.get("rejoin") is True, scouts=scouts, pools=pools, tags=tags, locked=sorted(locked),
                historical=first=="Cloud9" and games == snapshot(index) and opponent == case["second"] and config.get("side", case["side"])==case["side"], before=before,
                patch=case["patch"], side=config.get("side",case["side"]), minimum=minimum, id=index)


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
                            return dict(changes=[dict(turn=i+1, old=action[i], new=c)
                                                 for i, c in zip(indices, bans)],
                                        fourth=fourth, witness=witness, backup=backup)
    return None


def decision(config, with_rank=False):
    state = context(config)
    if len(state["games"][-1]) != 16:
        return state
    if state["first"] != "Cloud9":
        state["result"] = {"reason":"Cloud9 drafts second here. The two-finish search requires first selection. Continue the manual draft or change the starting team."}
        return state
    result = solve(state["games"], state["pools"], state["scouts"], state["tags"], state["rejoin"],state["sequential"])
    if "plans" in result:
        result["attack"] = break_plan(state["games"], result["plans"], state["pools"])
        result["unseen"] = []
        prior = history(state["before"], state["patch"] if config.get("patchOnly") else None)
        opponent = state["scouts"]["S"]["team"]
        if with_rank:
            from .replies import rank
            result["scouting"] = rank(prior,opponent,state["games"],[r["name"] for r in result["responses"]])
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
            result["unseen"].append(dict(eligible=len(eligible),
                                         series=len({g["series"] for g in eligible}),
                                         survived=sum(g["actions"][16] not in p["pair"] for g in eligible),
                                         games=[dict(at=g["at"], team=g["first"], game=g["game"], fourth=g["actions"][16],
                                                     pair=g["actions"][17:19]) for g in eligible],
                                         faced=sum(
                set(g["actions"][17:19]) == set(p["pair"]) for g in eligible)))
    state["result"] = result
    return state


def short_result(config):
    s = context(config)
    r = solve(s["games"], s["pools"], s["scouts"], s["tags"], s["rejoin"],s["sequential"])
    if "plans" not in r:
        return dict(minimum=s["minimum"], reason=r["reason"])
    return dict(minimum=s["minimum"], fixed=r["bestFixed"], same=r["same"]["value"], delayed=r["floor"], gaps=[len(c["gaps"]) for c in r["certificate"]],
                pairs=[p["pair"] for p in r["plans"]], replies=r["search"]["replies"])


def stress(config):
    """Remove one assumed job at a time for the ten visible/selected champions."""
    s = context(config)
    base = solve(s["games"], s["pools"], s["scouts"], s["tags"], s["rejoin"],s["sequential"])
    if not base.get("plans"):
        return []
    names = set(picks(s["games"][-1])).union(*(p["pair"] for p in base["plans"]))
    rows = []
    for name in sorted(names):
        for tag in s["tags"][name]:
            tags = {**s["tags"], name: [x for x in s["tags"][name] if x != tag]}
            result = solve(s["games"], s["pools"], s["scouts"], tags, s["rejoin"],s["sequential"])
            rows.append(dict(champion=name, tag=tag, floor=result.get("floor"),
                             same=result.get("same",{}).get("value")))
    return rows


def reveal(config):
    state = context(config)
    if not state["historical"]:
        raise ValueError("Reopen the original case to see its historical finish.")
    return dict(actions=ARCHIVE[state["id"]]["actions"][16:])


@lru_cache(maxsize=1)
def opening():
    return decision({}, with_rank=True)
