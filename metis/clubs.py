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
