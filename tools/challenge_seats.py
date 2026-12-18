"""Separate post-reveal test of the two sources of first-pick order."""

from __future__ import annotations
import argparse
from collections import Counter
from dataclasses import replace
from html import unescape
import json
from pathlib import Path
import subprocess
from urllib.parse import urlencode

from metis.challenge_records import FORECAST, games
from metis.challenge_stats import report, DRAFT_CONTROLS
from metis.closing import Chronology
from metis.closing_data import opening
from metis.closing_trial import coefficients
from metis.role_transfer import file_sha256, object_sha256
from tools.challenge_calendar import API, INVENTORY_SHA256, canonical_name
from tools.challenge_data import targets, prior

WORLD = ("primary", "disputed", "drop", "allUnknown")
SCHEDULE = (
    "GameId,Blue,Red,Selection,PickSelection,FirstPick,FirstSelection,_pageName=Source"
)
DISPLAY = "GameId,Team1,Team2,SwitchedSides,Team1Pick1,Team2Pick1,_pageName=Source"
PINS = {
    "LCK CL/2026 Season/Kickoff": "987e5c4608fc3e77334e1466bef934f221b20e004175edaaef483a7e2cd185ba",
    "LCK CL/2026 Season/Rounds 1-2": "fa64c1f41c5ca3f1ef53e90c3e83edc257b38260e4d06caa48ff6b2d9465ccfa",
    "LCK CL/2026 Season/Rounds 3-4": "e49f49845b0d391f1ebce8d972050b310c401a47bf6499ef23d6a5d3a1ce735e",
    "LCK CL/2026 Season/Season Play-In": "535bf124fe15b9b50cdd32a89fddc5b98f0b7909aec0432c93ef922c95aa3744",
    "LCK CL/2026 Season/Season Playoffs": "367d1dbba3fffe6a667e4533ed941d6a527d8f19d335f47e42c45842aebfb4a3",
    "North American Challengers League/2026 Season/Spring Playoffs": "ded11e142c00463ac1484a9046ebffcc75b2997d7331294921df3c4f26787832",
    "North American Challengers League/2026 Season/Spring Season": "672650d4b8924c6aec683e2685eab53b7c110eb9e66c8075df3a326020ee2da5",
    "North American Challengers League/2026 Season/Summer Playoffs": "1d58ce702ffda9f73819c967171561d4aa553cd27676bc31b23707d096e9081e",
    "North American Challengers League/2026 Season/Summer Season": "cb253e385cf098bddca7258f3d8b4ee72bd943800faebdb354dad90f83359010",
    "render-LCKC": "0c7b930f267e599dfd1fe6bfc7b4f71e94f10358f31c23d8303a834c41079476",
    "render-NACL": "f70353cc09852bd2218c92880d856b654602cd68bcb3553471c3f420ff3ed99c",
}


def _read(folder, identifier, fetch, events=None):
    filename = folder / (identifier.replace("/", "_") + ".json")
    if fetch and not filename.exists():
        table = "PicksAndBansS7" if events else "MatchScheduleGame"
        where = (
            "OverviewPage IN (" + ", ".join(repr(e) for e in sorted(events)) + ")"
            if events
            else f"OverviewPage = {identifier!r}"
        )
        params = dict(
            action="cargoquery",
            tables=table,
            fields=DISPLAY if events else SCHEDULE,
            where=where,
            limit=500,
            order_by="GameId ASC,_pageName ASC",
            format="json",
        )
        data = json.loads(
            subprocess.check_output(
                ["curl", "-fsS", "--max-time", "25", API + "?" + urlencode(params)]
            )
        )
        payload = (json.dumps(data, sort_keys=True) + "\n").encode()
        from hashlib import sha256

        if sha256(payload).hexdigest() != PINS[identifier]:
            raise ValueError(
                f"Expected the pinned Leaguepedia projection for {identifier}."
            )
        filename.parent.mkdir(exist_ok=True, parents=True)
        with filename.open("xb") as out:
            out.write(payload)
    if file_sha256(filename) != PINS[identifier]:
        raise ValueError(f"Unexpected source hash for {identifier}.")
    rows = [r["title"] for r in json.loads(filename.read_bytes())["cargoquery"]]
    if len(rows) >= 500 or len({r["GameId"] for r in rows}) != len(rows):
        raise ValueError("Missing page or duplicate map.")
    return {r["GameId"]: r for r in rows}


def identify(schedule, display, red, game):
    """The schedule may be blank. The draft table renders Team1 as first."""

    def name(s):
        return canonical_name(unescape(s))

    swap = str(display["SwitchedSides"])
    if swap not in ("0", "1") or (swap == "1") != red:
        raise ValueError("Rendered side does not agree with draft order.")
    teams = (
        (name(schedule["Red"]), name(schedule["Blue"]))
        if red
        else (name(schedule["Blue"]), name(schedule["Red"]))
    )
    if teams != tuple(map(name, game.names)) or teams != tuple(
        name(display[t]) for t in ("Team1", "Team2")
    ):
        raise ValueError("Rendered names changed.")
    if any(
        display[f"Team{i + 1}Pick1"] != hand[0] for i, hand in enumerate(game.picks)
    ):
        raise ValueError("Opening picks do not match rendered order.")
    first = schedule["FirstPick"]
    if not first:
        return "blank"
    if name(first) not in teams:
        raise ValueError("Ambiguous first pick in schedule.")
    return "agree" if name(first) == teams[0] else "disputed"


def compare(groups, folder, fetch=False):
    stages = {s.event: s.board.maps[0].league for s in groups}
    schedule = {}
    display = {}
    for stage in sorted(stages):
        schedule.update(_read(folder, stage, fetch))
    for league in sorted(set(stages.values())):
        display.update(
            _read(
                folder,
                "render-" + league,
                fetch,
                [e for e, t in stages.items() if t == league],
            )
        )
    public = {slot["public"] for s in groups for slot in s.schedule}
    if set(schedule) != public or set(display) != public:
        raise ValueError("Source coverage changed.")
    return {
        g.ref: identify(
            schedule[slot["public"]], display[slot["public"]], slot["redFirst"], g
        )
        for s in groups
        for slot, g in zip(s.schedule, s.board.maps, strict=True)
    }


def reverse(g):
    return replace(
        g,
        teams=g.teams[::-1],
        names=g.names[::-1],
        picks=g.picks[::-1],
        bans=g.bans[::-1],
        roles=g.roles[::-1],
        players=g.players[::-1],
    )


def alternative(groups, status, world):
    if world not in WORLD:
        raise ValueError("Unknown analysis.")
    changed = {
        "primary": set(),
        "disputed": {"disputed"},
        "drop": set(),
        "allUnknown": {"disputed", "blank"},
    }[world]
    for s in groups:
        if world == "drop" and any(status[g.ref] == "disputed" for g in s.board.maps):
            continue
        maps = tuple(
            reverse(g) if status[g.ref] in changed else g for g in s.board.maps
        )
        yield replace(s, board=replace(s.board, maps=maps))


def replay(groups, background, status, world):
    series = list(alternative(groups, status, world))
    h = Chronology([*background, *(s.board for s in series if not s.draft_issue)])
    weights = coefficients()["versions"][-1]["weights"]
    rows = []
    for s in series:
        drafts = []
        for i, g in enumerate(s.board.maps):
            hits = []
            if not s.draft_issue:
                forecast = h.view(opening(s.board, i)).forecast(weights)
                hits = [
                    m
                    for m in ("model", *DRAFT_CONTROLS)
                    if g.picks[1][-1] in forecast[m]
                ]
            red = s.schedule[i]["redFirst"]
            if s.schedule[i]["first"] != g.teams[0]:
                red = not red
            drafts.append(
                dict(
                    team=g.teams[1], ref=g.ref, number=g.number, redFirst=red, hits=hits
                )
            )
        rows.append(
            dict(
                ref=s.ref,
                league=g.league,
                cutoff=s.board.cutoff.isoformat(),
                drafts=drafts,
            )
        )
    return rows


def analyze(rows, status, world):
    if world == "primary":
        recorded = {d["ref"]: label for _, _, d, label in games()}
        if any(
            any(d[k] != recorded[d["ref"]][k] for k in d)
            for f in rows
            for d in f["drafts"]
        ):
            raise ValueError(
                "Replaying original seats did not recover the locked grades."
            )
    by_source = {}
    for group in ("agree", "disputed", "blank"):
        subset = [d for f in rows for d in f["drafts"] if status[d["ref"]] == group]
        by_source[group] = dict(
            n=len(subset),
            hits={
                m: sum(m in d["hits"] for d in subset)
                for m in ("model", *DRAFT_CONTROLS)
            },
        )
    metrics = report(rows)
    result = metrics["drafts"]
    result.pop("passes")
    for item in result["comparisons"].values():
        for field in ("passes", "checks", "leaveOneTeamOut"):
            item.pop(field)
    return dict(
        analysis=world,
        forecast=FORECAST,
        calendar=INVENTORY_SHA256,
        source=by_source,
        series=metrics["series"],
        counts=result,
        status=list(status.values()) if world == "primary" else None,
        alignment=object_sha256(
            [[d["ref"], d["team"], d["hits"]] for f in rows for d in f["drafts"]]
        ),
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("calendar", "snapshots", "earlier", "seats", "output"):
        p.add_argument(name, type=Path)
    p.add_argument("--world", choices=WORLD, help="By default rebuild all four.")
    p.add_argument("--fetch", action="store_true")
    args = p.parse_args()
    if args.output.exists():
        p.error("Use a fresh destination.")
    repo = Path(__file__).resolve().parents[1]
    if repo in args.seats.resolve().parents or repo == args.seats.resolve():
        p.error("Use a separate public source folder outside the repository.")
    groups = targets(args.calendar, args.snapshots)
    status = compare(groups, args.seats, args.fetch)
    print(args.world, Counter(status.values()), flush=True)
    background = prior(args.earlier, args.snapshots)

    def study(world):
        rows = replay(groups, background, status, world)
        result = analyze(rows, status, world)
        print(world, result["counts"]["pooled"], object_sha256(result), flush=True)
        return result

    result = study(args.world) if args.world else {w: study(w) for w in WORLD}
    with args.output.open("x", encoding="utf-8") as out:
        json.dump(
            result, out, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        )
        out.write("\n")
    print("Output SHA-256", object_sha256(result))


if __name__ == "__main__":
    main()
