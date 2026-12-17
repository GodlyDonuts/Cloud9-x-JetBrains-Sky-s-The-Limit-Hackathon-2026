"""Rebuild the isolated September/October C9 replay track from public ChainCC tables."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from metis.draft import ARCHIVE, PICKS, SEATS, picks, validate  # noqa:E402
from metis.players import PLAYERS  # noqa:E402
from metis.reserve_forecast import CUTOFF, END, FILES, TARGET, provenance, read_window  # noqa:E402
from metis.role_transfer import csv_rows  # noqa:E402


def sequence(rows):
    if len(rows) != 2 or {r["first_pick"] for r in rows} != {"TRUE", "FALSE"}:
        raise ValueError("The two teams must have opposite draft seats.")
    a, b = sorted(rows, key=lambda x: x["first_pick"], reverse=True)
    result = []
    index = Counter()
    for i, seat in enumerate(SEATS):
        kind = "pick" if i in PICKS else "ban"
        index[seat, kind] += 1
        result.append((a if seat == "F" else b)[kind + str(index[seat, kind])])
    validate([result])
    return dict(
        at=a["date"][:16],
        first=a["team_name"],
        second=b["team_name"],
        side=a["side"].lower(),
        game=int(a["game_number"]),
        reference=a["game_id"],
        patch="2" + a["patch"][1:],
        actions=result,
    )


def rebuild(directory):
    provenance(directory)
    series, _ = read_window(directory, {TARGET}, CUTOFF, END)
    rows = defaultdict(list)
    for r in csv_rows(directory / FILES["teams"][0]):
        if r["league"] == TARGET:
            rows[r["game_id"]].append(r)
    earlier = Counter()
    for g in ARCHIVE:
        ref = PLAYERS[f"{g['series']}/{g['game']}"]["ref"]
        a = sequence(rows[ref])
        if any(g[k] != a[k] for k in ["first", "second", "side", "game", "patch"]):
            raise ValueError("Earlier independent archive disagrees with this game's identity.")
        for seat in "FS":

            def bans(game):
                return [c for i, c in enumerate(game["actions"]) if SEATS[i] == seat and i not in PICKS]

            if bans(g) != bans(a) or set(picks(g["actions"], seat)) != set(picks(a["actions"], seat)):
                raise ValueError("Bans or champion sets disagree.")
            old, new = (picks(x["actions"], seat) for x in (g, a))
            turns = [1, 3, 5] if seat == "F" else [2, 3, 4, 5]
            earlier[
                "exact"
                if old == new
                else "withinTurn"
                if all(set(old[:i]) == set(new[:i]) for i in turns)
                else "conflict"
            ] += 1
    later = []
    for group in series:
        if "Cloud9" not in group.first.fixture.pair:
            continue
        stages = []
        for game in group.games:
            line = sequence(rows[game.fixture.game_id])
            if line["patch"] != "26.17":
                raise ValueError("Review any new patch and normalize its name explicitly.")
            stages.append(line["actions"])
            validate(stages)
            later.append(dict(line, series=group.first.fixture.game_id))
    return dict(games=sorted(later, key=lambda x: x["at"]), crosscheck=dict(earlier))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    args = cli.parse_args()
    print(json.dumps(rebuild(args.directory), separators=(",", ":"), ensure_ascii=False))
