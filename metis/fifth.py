"""Public inputs for the four-lineup test. No policy or witness is embedded.

After the first selection locks Annie, the two sides' assigned lanes in
this particular prefix reduce to a two-seat and a three-seat problem.
Confirm that reduction rather than silently ignoring a flexible role.
"""

from functools import lru_cache
from itertools import permutations, product
import json
from pathlib import Path

from .clubs import CURRENT, ROLES, evidence, seats, window
from .relay import exercise, fifth_rules

OWN = ("Yunara", "Lulu", "Annie")
AWAY = ("Viktor", "Neeko")


def domain(study):
    def choices(seat, role):
        return [n for n in study.pools[seat][role] if n in study.free and n != "Annie"]

    return dict(
        top=choices("F", "Top"),
        jungle=choices("F", "Jungle"),
        enemyTop=choices("S", "Top"),
        enemyJungle=choices("S", "Jungle"),
        enemyBot=choices("S", "Bot"),
    )


def check_roles(study):
    d = domain(study)
    us = {
        (unit["Top"], unit["Jungle"], unit["Bot"], unit["Support"], unit["Mid"])
        for maps in study.openers["Annie"].values()
        for unit in maps
    }
    if us != {(t, j, *OWN) for t, j in product(d["top"], d["jungle"]) if t != j}:
        raise ValueError("Annie leaves a different set of Cloud9 assignments.")
    actual = {
        (unit["Top"], unit["Jungle"], unit["Bot"], unit["Mid"], unit["Support"])
        for n in study.thirds("Annie")
        for pair, maps in study.replies[n].items()
        if "Annie" not in pair
        for unit in maps
    }
    expected = {
        (t, j, b, *AWAY)
        for t, j, b in product(d["enemyTop"], d["enemyJungle"], d["enemyBot"])
        if len({t, j, b}) == 3
    }
    if actual != expected:
        raise ValueError("Liquid's supported assignments have changed.")
    return len(us), len({p for row in actual for p in permutations(row[:3], 2)})


def source_game(player="Josedeodo", champion="Skarner", ref="LOLTMNT01_382451"):
    """One start below threshold. Include both sides to distinguish this game."""
    matches = []
    for game in window()["games"]:
        found = {handle: name for handle, name, _ in seats(game)}
        if found.get(player) == champion:
            matches.append(game)
    if len(matches) != 1 or matches[0]["ref"] != ref:
        raise ValueError(f"Review the match cited for {player} on {champion}.")
    return matches[0]


def one_game(study):
    sample = evidence()
    return [
        dict(seat=seat, player=p, role=role, name=n, game=games[0])
        for seat, players in zip("FS", CURRENT.values())
        for role, p in zip(ROLES.values(), players)
        for n, games in sorted(sample[p].items())
        if len(games) == 1 and n in study.free and n not in study.pools[seat][role]
    ]


def archive():
    return json.loads(
        Path(__file__).with_name("open").joinpath("first-contact.json").read_bytes()
    )


@lru_cache(maxsize=1)
def inputs():
    study = exercise(fifth_rules(0))
    check_roles(study)
    pool = domain(study)
    singles = one_game(study)
    names = set(OWN + AWAY).union(*pool.values(), (g["name"] for g in singles))
    return dict(
        owner=OWN,
        liquid=AWAY,
        game=source_game(),
        ownGame=source_game("Blaber", "Lillia", "LOLTMNT02_479649"),
        singles=singles,
        archive=archive(),
        roles=pool,
        tags={n: study.tags[n] for n in sorted(names)},
    )
