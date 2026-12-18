"""Transport the unchanged closing model into the coach's working draft.

Each request stops the ranking at action 17, including on a complete board.
Bench overrides affect the separate role check only.
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime
from functools import lru_cache
import json
from threading import Lock

from .catalog import ROLES as LANES
from .closing import Chronology, METHODS
from .closing_data import Opening, FixtureSet, Game
from .closing_trial import DATA, case, coefficients
from .draft import REPLAYS, PICKS, SEATS, assignments, picks, snapshot, prior_seats
from .lab import context
from .patches import roster
from .role_transfer import ROLES, file_sha256, object_sha256

INDEX = "e2ac99a2631ca8599802f0b369e01bab0456dc5f6adf19a6b4581f5802ff4d81"


@lru_cache(maxsize=1)
def source():
    path = DATA / "closing-history.json"
    if file_sha256(path) != INDEX:
        raise ValueError("Local draft history has changed.")
    raw = json.loads(path.read_bytes())
    names = raw["champions"]

    def unpack(seq, values):
        converted = tuple(values[x] for x in seq) if values else tuple(seq)
        return converted[:5], converted[5:]

    records = []
    for i, group in enumerate(raw["groups"]):
        games = []
        for j, row in enumerate(group):
            at, league, patch, ids, chosen, banned, slots, players = row
            games.append(
                Game(
                    f"prior/{i}/{j}",
                    datetime.fromisoformat(at),
                    league,
                    patch,
                    j + 1,
                    tuple(ids),
                    ("", ""),
                    unpack(chosen, names),
                    unpack(banned, names),
                    unpack(slots, ROLES),
                    unpack(players, None),
                )
            )
        records.append(FixtureSet(games[0].at, tuple(games)))
    if sum(len(s.maps) for s in records) != raw["games"]:
        raise ValueError("Incomplete local draft history.")
    return records, raw["clubs"]


def ban_order(actions, seat):
    return tuple(
        c for i, c in enumerate(actions) if i not in PICKS and SEATS[i] == seat
    )


def boundary(state, previous, clubs):
    first = state["first"]
    second = "Cloud9" if first != "Cloud9" else state["scouts"]["S"]["team"]
    names = (first, second)
    actions = state["games"][-1][:17]
    if len(actions) < 17:
        raise ValueError("Lock the fourth pick on turn 17 before ranking last picks.")
    known = 0
    expired = {key: [] for key in names}
    for g, record in zip(state["games"][:-1], previous):
        who = record.get("first") if isinstance(record, dict) else None
        if who not in names:
            continue
        known += 1
        for name in names:
            expired[name].extend(ban_order(g, "F" if who == name else "S"))
    return Opening(
        "working",
        datetime.fromisoformat(state["before"]),
        "LCS",
        "1" + state["patch"][1:],
        len(state["games"]),
        tuple(clubs[key] for key in names),
        names,
        tuple(picks(actions, "F")),
        tuple(picks(actions, "S")),
        tuple(ban_order(actions, key) for key in "FS"),
        frozenset(state["locked"]),
        tuple(tuple(expired[key]) for key in names),
    ), known


def local_roles(state, op, name):
    bench = "S" if op.names[1] != "Cloud9" else "F"
    local = state["scouts"][bench]
    placements = list(assignments(op.second + (name,), state["pools"][bench]))
    roles = [
        dict(role=r, player=local["lineup"][r], starts=local["played"][r][name])
        for r in LANES
        if any(p.get(r) == name for p in placements)
    ]
    return dict(
        name=name,
        roles=roles,
        starts=local["counts"][name],
        placements=placements,
        removed=name in state["games"][-1][17:19],
    )


class Ranking:
    def __init__(self):
        self.timeline = None
        self.mutex = Lock()

    def run(self, state, previous, compare=None):
        version = coefficients()["versions"][-1]
        if state["before"] < version["date"]:
            raise ValueError(
                "The transported model requires evidence on or after September 1, 2025."
            )
        with self.mutex:
            records, clubs = source()
            op, known = boundary(state, previous, clubs)
            if (
                self.timeline is None
                or self.timeline.clock
                and self.timeline.clock > op.cutoff
            ):
                self.timeline = Chronology(records)
            board = self.timeline.view(op)
            allowed = roster(state["patch"])
            board.options = [c for c in board.options if c in allowed]
            if compare is not None:
                from .closing_margin import board_contrast

                if (
                    not isinstance(compare, list)
                    or len(compare) != 2
                    or not all(isinstance(v, str) for v in compare)
                    or compare[0] == compare[1]
                ):
                    raise ValueError("Choose two different champions.")
                return dict(
                    **board_contrast(board, version["weights"], *compare),
                    order=board.options,
                )
            result = case(board, version)
            n = self.timeline.games
        return dict(
            row=result,
            expired=known,
            history=n,
            closing=[local_roles(state, op, c) for c in result["tips"]["model"]],
        )


_DESK = Ranking()


def api(body):
    if set(body) - {"config", "previous", "compare"}:
        raise ValueError("Choose the draft and prior selection order.")
    if not isinstance(body.get("config", {}), dict):
        raise ValueError("Choose a draft.")
    state = context(body.get("config", {}))
    prior = body.get("previous", [])
    if not isinstance(prior, list) or len(prior) >= len(state["games"]):
        raise ValueError("Choose earlier game seats.")
    index = state["id"]
    original = REPLAYS[index]
    if (
        not prior
        and not state["prospective"]
        and state["scouts"]["S"]["team"] in (original["first"], original["second"])
        and state["games"][:-1] == snapshot(index)[:-1]
    ):
        prior = prior_seats(index)
    result = _DESK.run(state, prior, body.get("compare"))
    if "row" in result:
        from .closing_veto import reasons

        bench = "S" if state["first"] == "Cloud9" else "F"
        row = result["row"]
        result["roleCheck"] = dict(
            reasons=reasons(row["second"], row["tips"]["model"], state["pools"][bench])
        )
    return result


def replays():
    """Expose held-out picks after the forecast has been committed to a row."""
    engine = Ranking()
    rows = []
    indices = [
        i for i, g in enumerate(REPLAYS) if "Cloud9" in (g["first"], g["second"])
    ]
    for i in sorted(indices, key=lambda j: REPLAYS[j]["at"]):
        games = snapshot(i)
        g = REPLAYS[i]
        games[-1] = g["actions"][:17]
        state = context(dict(id=i, games=games))
        result = engine.run(state, prior_seats(i))
        row = result["row"]
        rows.append(
            dict(
                id=i,
                forecast=result,
                game=g["game"],
                at=g["at"],
                first=g["first"],
                second=g["second"],
                patch=g["patch"],
                series=g["series"],
                tips=row["tips"],
                role=row["role"],
                answer=g["actions"][19],
                between=g["actions"][17:19],
                cutoff=state["before"],
                seen=[bool(c["roles"]) for c in result["closing"]],
            )
        )

    def tally(group):
        answer = Counter()
        for r in group:
            answer["n"] += 1
            for m in METHODS:
                answer[m] += r["answer"] in r["tips"][m]
            answer["taken"] += bool(set(r["tips"]["model"]).intersection(r["between"]))
            answer["firstName"] += r["answer"] == r["tips"]["model"][0]
            answer["supported"] += sum(r["seen"])
        return dict(answer)

    return dict(
        rows=rows,
        all=tally(rows),
        opponents=tally(r for r in rows if r["first"] == "Cloud9"),
        ourselves=tally(r for r in rows if r["second"] == "Cloud9"),
    )


def main():
    import argparse
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--write", type=Path, help="Also save the rebuilt LCS replay to a new file."
    )
    args = parser.parse_args()
    report = replays()
    if args.write:
        with args.write.open("x", encoding="utf-8") as stream:
            json.dump(
                report,
                stream,
                separators=(",", ":"),
                sort_keys=True,
                ensure_ascii=False,
            )
            stream.write("\n")
    for key in ("opponents", "ourselves", "all"):
        print(key, report[key])
    print("Object SHA-256", object_sha256(report))
    if object_sha256(report) != object_sha256(
        json.loads((DATA / "closing-lcs.json").read_bytes())
    ):
        raise SystemExit("Replay changed. Compare the rebuilt file with the archive.")
    print("Every replay matched.")


if __name__ == "__main__":
    main()
