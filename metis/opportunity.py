"""Observed draft choices and availability at a team's turns in earlier games."""

from collections import Counter, defaultdict

from .catalog import CHAMPIONS
from .patches import unavailable
from .draft import ARCHIVE, PICKS, SEATS, validate

_PHASES = ((0, 6), (6, 12), (12, 16), (16, 20))
_TURNS = {
    (phase, seat): tuple(turn for turn in range(start, stop) if SEATS[turn] == seat)
    for phase, (start, stop) in enumerate(_PHASES)
    for seat in ("F", "S")
}
_GAME_IDS = {(g["series"], g["game"]): i for i, g in enumerate(ARCHIVE)}
_COUNT_FIELDS = {"unreleased": "unreleased", "locked": "locked", "before": "before", "chosen": "chosen", "removed": "removed"}


def report(state, bench, phase, seat=None):
    """Count each admitted game once for each champion. Turns are zero-based.

    Bench identifies the team, while seat optionally filters that team's
    historical selection order. Each champion's history aligns with games.
    """
    if bench not in ("F", "S") or seat not in (None, "F", "S"):
        raise ValueError("Choose a recognized bench and historical seat.")
    if type(phase) is not int or not 0 <= phase < len(_PHASES):
        raise ValueError("Choose one of the four draft phases.")

    scout = state["scouts"][bench]
    by_series = defaultdict(list)
    for game in scout["games"]:
        by_series[game["series"]].append(game)

    observed = []
    for series, games in by_series.items():
        games.sort(key=lambda game: game["game"])
        if [game["game"] for game in games] != list(range(1, len(games) + 1)):
            raise ValueError("Earlier series has a missing or duplicate draft.")
        ids = [_GAME_IDS.get((series, game["game"])) for game in games]
        if None in ids:
            raise ValueError("Earlier draft is missing from the archive.")
        actions = [ARCHIVE[index]["actions"] for index in ids]
        if any(len(draft) != len(SEATS) for draft in actions):
            raise ValueError("Earlier draft is incomplete.")
        validate(actions)

        prior = {}
        for game, index, draft in zip(games, ids, actions):
            if seat is None or game["seat"] == seat:
                turns = _TURNS[phase, game["seat"]]
                first, last = turns[0], turns[-1]
                absent = unavailable(game["patch"])
                if absent.intersection(draft):
                    raise ValueError("Recorded draft includes a champion absent from the patch.")
                states = {name: ("unreleased", None) for name in absent}
                states.update(prior)
                states.update({champion: ("before", turn) for turn, champion in enumerate(draft[:first])})
                states.update({
                    draft[turn]: ("chosen" if turn in turns else "removed", turn)
                    for turn in range(first, last + 1)
                })
                summary = {key: game[key] for key in ("series", "game", "at", "patch", "seat", "vs")}
                summary.update(id=index, reference=game.get("reference"), firstTurn=first, lastTurn=last)
                observed.append((summary, states))
            for turn in PICKS:
                prior[draft[turn]] = ("locked", turn, game["game"])

    observed.sort(key=lambda row: (row[0]["at"], row[0]["id"]), reverse=True)
    games = [game for game, _ in observed]
    counts = Counter(game["game"] for game in games)
    champions = {
        name: {
            "byGame": [
                dict(game=number, chosen=0, notChosen=counts[number], unreleased=0, locked=0, before=0, removed=0)
                for number in range(1, 6)
            ],
            "history": [("available", game["lastTurn"]) for game in games],
        }
        for name in CHAMPIONS
    }
    for position, (game, states) in enumerate(observed):
        number = game["game"]
        for name, evidence in states.items():
            row = champions[name]
            row["history"][position] = evidence
            bucket = row["byGame"][number - 1]
            bucket["notChosen"] -= 1
            bucket[_COUNT_FIELDS[evidence[0]]] += 1
    return dict(team=scout["team"], bench=bench, phase=phase, seat=seat, games=games, champions=champions)
