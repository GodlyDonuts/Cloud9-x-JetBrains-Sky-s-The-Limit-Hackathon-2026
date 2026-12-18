"""A final-pick briefing composed from a public prefix, never the last action.

A switch of ban at turn 16 holds the next three picks fixed deliberately.
The purpose is to price what reopens. The opposing bench can also change its
fourth pick. Use the separate partner search to examine that earlier decision.
"""

from __future__ import annotations

from .catalog import ROLES
from .patches import roster
from .draft import PICKS, REPLAYS, SEATS, picks, snapshot, validate
from .lab import DEFAULT, context
from .partners import Closing, DRAFTS, evidence
from .role_gap import diagnose
from .opportunity import report as opportunities


def active_prefix(config):
    """The caller can supply an arbitrary legal 19-action working draft."""
    s = context(config)
    if len(s["games"][-1]) != 19:
        raise ValueError("Stop after first selection takes both closing picks.")
    return s


def lost_to(state, champion):
    """Trace the first hard exclusion. An expired ban never qualifies."""
    for i, game in enumerate(state["games"], 1):
        if champion not in game:
            continue
        index = game.index(champion)
        old = i < len(state["games"])
        if old and index not in PICKS:
            continue
        return dict(
            kind="lock" if old else "pick" if index in PICKS else "ban",
            game=i,
            turn=index + 1,
            seat=SEATS[index],
        )
    return None


def prior_lines(scout, prefix, patch):
    """Earlier comparable openings, and all decisions from the previous series."""
    games = scout["games"]
    if not games:
        return [], []
    last = games[-1]["series"]
    recent, similar = [], []
    current = set(picks(prefix, "F")[:3])
    for g in games:
        actions = DRAFTS[g["series"], g["game"]]
        own = g["seat"]
        common = sorted(current.intersection(g["faced"][:3]))
        if g["series"] != last and len(common) < 2:
            continue
        late = [actions[i] for i in range(12, 16) if SEATS[i] == own]
        row = dict(
            **evidence(g, late),
            shared=common,
            us=g["picks"],
            them=g["faced"],
            bans=late,
            samePatch=g["patch"] == patch,
            sameSeat=own == "S",
        )
        if g["series"] == last:
            recent.append(row)
        if len(common) >= 2:
            similar.append(row)
    similar.sort(
        key=lambda v: (len(v["shared"]), v["sameSeat"], v["samePatch"], v["at"]),
        reverse=True,
    )
    return recent, similar


def role_starts(scout, name, roles):
    starts = []
    for g in scout["games"]:
        for role in roles:
            known = g.get("players", {}).get(role)
            if known and known[0] == scout["lineup"][role] and known[1] == name:
                starts.append(
                    dict(
                        **evidence(g, (name,)),
                        role=role,
                        teammates={
                            r: c[1] for r, c in g["players"].items() if r != role
                        },
                    )
                )
                break
    return starts


def last_available(opportunity, name):
    """All second-selection opportunities, irrespective of which role was open."""
    rows = opportunity["champions"][name]["history"]
    return dict(
        seen=len(rows),
        unreleased=sum(s[0] == "unreleased" for s in rows),
        open=sum(s[0] == "available" or s[1] == 19 and s[0] == "chosen" for s in rows),
        chosen=sum(s[:2] == ("chosen", 19) for s in rows),
        locked=sum(s[0] == "locked" for s in rows),
        earlier=sum(
            s[0] in ("removed", "before") or s[:2] == ("chosen", 16) for s in rows
        ),
    )


def prior_bans(scout, name):
    history = []
    for g in scout["games"]:
        actions = DRAFTS[g["series"], g["game"]]
        if any(actions[i] == name and SEATS[i] == g["seat"] for i in range(12, 16)):
            history.append(evidence(g, (name,)))
    return history


def slate(state, allow_bans=False):
    prefix = state["games"][-1]
    room = Closing({**state, "games": [*state["games"][:-1], prefix[:16]]})
    scout = room.them
    x = prefix[16]
    two = prefix[17:19]
    earlier, similar = prior_lines(scout, prefix, state["patch"])
    partners = room.partner_list(x)
    by_name = {r["name"]: r for r in partners}
    old = []
    for row in partners:
        if row["games"]:
            old.append(dict(**row, blocked=lost_to(state, row["name"])))
    candidates = []
    opportunity = opportunities(state, room.second, 3, "S")
    for name, seats in sorted(room.lasts[x].items()):
        if name in two:
            continue
        roles = [r for r in ROLES if any(m[r] == name for m in seats)]
        starts = role_starts(scout, name, roles)
        candidates.append(
            dict(
                name=name,
                roles=roles,
                starts=starts,
                at20=last_available(opportunity, name),
                lateBans=prior_bans(scout, name),
                team=scout["counts"][name],
                last=sum(r["turns"][name] == 20 for r in starts),
                priorBans=sum(name in r["bans"] for r in earlier),
                priorTogether=len(by_name[name]["games"]),
            )
        )
    remaining = [r for r in old if r["blocked"] is None and not r["unavailable"]]
    # Make the alternatives to the fourth action visible. A controlled ban
    # switch above the line can also make new fourth picks possible.
    pairs = room.ours.get(tuple(sorted(two)), [])
    assignments_ok = bool(pairs)
    out = dict(
        prefix=prefix,
        game=len(state["games"]),
        locks=state["locked"],
        cutoff=state["before"],
        patch=state["patch"],
        first=room.us["team"],
        second=scout["team"],
        prior=earlier,
        similar=similar,
        players=scout["lineup"],
        old=old,
        open=len(remaining),
        candidates=candidates,
        theirGames=len(scout["games"]),
        theirSecond=sum(g["seat"] == "S" for g in scout["games"]),
        theirSeries=len({g["series"] for g in scout["games"]}),
        priorFourth=[evidence(g, (x,)) for g in scout["games"] if x in g["picks"]],
        room=assignments_ok,
        left=diagnose(state)[room.first],
        right=diagnose(state)[room.second],
        alternatives=[r for r in room.menu() if r["fourth"] != x],
        lastPool=room.s["opponentMinimum" if room.second == "S" else "minimum"],
    )
    if allow_bans:
        # All variants share the earlier picks and banned champions through
        # turn 15. Test any replacement not in conflict with those 18 names.
        used = set(state["locked"]) | set(prefix[:15] + prefix[16:])
        out["bans"] = [c for c in sorted(roster(state["patch"])) if c not in used]
        out["recorded"] = False
    return out


def replay(query):
    """Keep the eligible inputs independent of the withheld pick."""
    if set(query) - {"id", "ban", "depth"}:
        raise ValueError("Choose a recorded case, one ban and a player pool rule.")
    ident = query.get("id", DEFAULT)
    depth = query.get("depth", 1)
    if type(depth) is not int or depth not in (1, 2):
        raise ValueError("Use one or two earlier team picks.")
    if type(ident) is not int or not 0 <= ident < len(REPLAYS):
        raise ValueError("Select a Cloud9 case.")
    case = REPLAYS[ident]
    if case["first"] != "Cloud9":
        raise ValueError("Use a Cloud9 first-selection replay.")
    games = snapshot(ident)
    kept = case["actions"][:19]
    ban = query.get("ban", kept[15])
    games[-1] = [*kept[:15], ban, *kept[16:]]
    validate(games)
    config = dict(
        id=ident, games=games, opponentMinimum=depth, playerMinimum=1, sequential=True
    )
    result = slate(active_prefix(config), True)
    result.update(
        id=ident,
        recorded=kept == games[-1],
        original=kept[15],
        at=case["at"],
        side=case["side"],
        firsts=[
            g["first"]
            for g in REPLAYS
            if g["series"] == case["series"] and g["game"] <= case["game"]
        ],
    )
    return result


def reveal(ident):
    if type(ident) is not int or not 0 <= ident < len(REPLAYS):
        raise ValueError("Select a Cloud9 case.")
    record = REPLAYS[ident]
    if record["first"] != "Cloud9":
        raise ValueError("Use a Cloud9 first-selection replay.")
    return {"id": ident, "last": record["actions"][19]}


def api(query):
    if "config" in query:
        return slate(active_prefix(query["config"]))
    return replay(query)
