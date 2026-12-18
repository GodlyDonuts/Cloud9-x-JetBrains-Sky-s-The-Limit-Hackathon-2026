"""Named roster crosswalk for the December replay. Never match on handle alone."""

from .catalog import ROLES as LABELS

ROLES = dict(zip(("top", "jng", "mid", "bot", "sup"), LABELS))

CURRENT = {
    "Cloud9": ["Frog", "Blaber", "Loki", "Yeon", "CoreJJ"],
    "Team Liquid": ["Morgan", "Josedeodo", "Quid", "FBI", "Ackerman"],
}
# Club and league on the observation, not the name on the new roster.
DOMESTIC = ("EWC", "LCS", "MSI", "WLDs")
CLUBS = {
    "Frog": {"Kiwoom DRX": ("LCK",), "Kiwoom DRX Challengers": ("LCKC",)},
    "Blaber": {"Cloud9": ("LCS", "WLDs", "AC", "EWC")},
    "Loki": {"HANJIN BRION": ("LCK",), "Cloud9": ("LCS", "WLDs")},
    **{
        name: {"Team Liquid": DOMESTIC}
        for name in ("Yeon", "CoreJJ", "Morgan", "Josedeodo", "Quid")
    },
    "FBI": {"Dignitas": ("LCS", "EWC")},
    "Ackerman": {"LØS": ("CBLOL", "CBLOL Promotion", "EWC", "WLDs")},
}
POSITION = {
    name: role for squad in CURRENT.values() for role, name in zip(ROLES, squad)
}


def attributed(row):
    name = row["playername"]
    return (
        name in POSITION
        and row["position"] == POSITION[name]
        and row["league"] in CLUBS[name].get(row["team_name"], ())
    )


def seats(game):
    """A new team can contain players on opposing sides of the same map."""
    for side in game["sides"]:
        for pos, (name, champion) in zip(ROLES, side["roles"]):
            if attributed(
                dict(
                    playername=name,
                    position=pos,
                    league=game["league"],
                    team_name=side["team"],
                )
            ):
                yield name, champion, side


def window():
    from pathlib import Path
    import json

    return json.loads(
        Path(__file__)
        .with_name("open")
        .joinpath("roster-window.json")
        .read_text(encoding="utf-8")
    )


def evidence(senior=False):
    from collections import defaultdict

    starts = {n: defaultdict(list) for n in POSITION}
    for g in window()["games"]:
        if senior and g["league"] in {"LCKC", "CBLOL Promotion"}:
            continue
        for n, c, side in seats(g):
            opponent = next(t for t in g["sides"] if t != side)
            starts[n][c].append(
                dict(
                    day=g["at"][:10],
                    ref=g["ref"],
                    league=g["league"],
                    game=g["game"],
                    club=side["team"],
                    vs=opponent["team"],
                    won=side["won"],
                )
            )
    return {n: dict(cs) for n, cs in starts.items()}


def pools(minimum=2, senior=False):
    records = evidence(senior)
    return {
        key: {
            role: sorted(
                c for c, games in records[name].items() if len(games) >= minimum
            )
            for role, name in zip(LABELS, names)
        }
        for key, names in zip(("F", "S"), CURRENT.values())
    }


def earlier():
    """Separate older rolodex. No records are silently pooled across years."""
    from collections import defaultdict
    from pathlib import Path
    import json

    rows = json.loads(
        Path(__file__)
        .with_name("open")
        .joinpath("earlier-roles.json")
        .read_text(encoding="utf-8")
    )
    history = {name: defaultdict(list) for name in POSITION}
    for day, name, champion, league, club, opponent, game, ref in rows:
        history[name][champion].append(
            dict(day=day, ref=ref, league=league, game=game, club=club, vs=opponent)
        )
    return {name: dict(entries) for name, entries in history.items()}


def historical_edits(free, minimum=2):
    """Admit a role with at least k older starts, independent of current starts."""
    before = earlier()
    current = pools(minimum)
    return tuple(
        (seat, role, c, True)
        for seat, names in zip(("F", "S"), CURRENT.values())
        for role, player in zip(LABELS, names)
        for c, games in sorted(before[player].items())
        if c in free and c not in current[seat][role] and len(games) >= minimum
    )


def last_seats():
    """Observed 17/20 role order, from the game-start assignments.

    Never infer a draft role from the physical map side. Neither this list
    nor the final assignments are inputs to the counterfactual solver.
    """
    import json
    from pathlib import Path

    orders = json.loads(
        Path(__file__).with_name("open").joinpath("last-seats.json").read_bytes()
    )
    game_rows = []
    for g in window()["games"]:
        if g["ref"] not in orders:
            continue
        a, b = g["sides"]
        sequence = orders[g["ref"]]
        by_name = {n: (role, p) for role, (p, n) in zip(ROLES.values(), b["roles"])}
        game_rows.append(
            dict(
                ref=g["ref"],
                day=g["at"][:10],
                league=g["league"],
                game=g["game"],
                team=b["team"],
                vs=a["team"],
                actions=sequence,
                roles=[by_name[sequence[i]][0] for i in (16, 19)],
                players=[by_name[sequence[i]][1] for i in (16, 19)],
            )
        )
    if len(game_rows) != len(orders):
        raise ValueError("Incomplete second-seat role evidence")
    return game_rows


def lane_opponents():
    """Opposing role assignments faced by Cloud9's two incoming bot players.

    Use the same club, competition and role crosswalk as the pool builder.
    Keep both teams on the record. The simulator never consults these results.
    """
    duo = CURRENT["Cloud9"][-2:]
    matches = []
    for game in window()["games"]:
        by_handle = {name: side for name, _, side in seats(game)}
        if not all(name in by_handle for name in duo):
            continue
        club = by_handle[duo[0]]
        if by_handle[duo[1]] is not club:
            continue
        (enemy,) = (side for side in game["sides"] if side is not club)
        matches.append(
            dict(
                ref=game["ref"],
                day=game["at"][:10],
                league=game["league"],
                game=game["game"],
                patch=game["patch"],
                home=club,
                away=enemy,
            )
        )
    return matches
