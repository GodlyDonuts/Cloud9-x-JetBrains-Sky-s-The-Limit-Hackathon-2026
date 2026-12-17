"""Enumerate Cloud9's first-seat replays and test the frozen turn-12 policy."""

import argparse
import json
from collections import Counter
from pathlib import Path

from .catalog import ROLES
from .draft import (
    ARCHIVE,
    PLAYOFFS,
    REPLAYS,
    assignments,
    cases,
    completions,
    holdout_cases,
    picks,
    second_cases,
    snapshot,
    validate,
)
from .lab import context
from .playbook import Books, Window

DESTINATION = Path(__file__).parent / "public" / "book-audit.json"
TARGET = 3
CONTRACT = "jobs"


def gate(s, seat, champions):
    """Support from the cutoff lineup, allowing every admitted role assignment."""
    pools = s["pools"][seat]
    scout = s["scouts"][seat]
    absent = [
        dict(
            champion=c,
            teamPicks=scout["counts"][c],
            roles=[r for r in ROLES if scout["played"][r][c]],
        )
        for c in champions
        if all(c not in pools[r] for r in ROLES)
    ]
    if absent:
        return dict(allowed=False, reason="excluded-champions", excluded=absent)
    allowed = next(assignments(champions, pools), None) is not None
    return dict(
        allowed=allowed, reason=None if allowed else "role-conflict", excluded=[]
    )


def finish_options(s, bans):
    prefix = s["games"][-1]
    denied = set(s["locked"]).union(prefix, bans)
    return {
        seat: completions(picks(prefix, seat), s["pools"][seat], denied)
        for seat in "FS"
    }


def replay(x, menu, actions):
    """Read what happened only after the policy and menu have been chosen."""
    bans = actions[12:16]
    s4, f4, f5, s5 = actions[16:]
    # The observed bans are legal under the public draft, even if the model
    # discards a branch with no opponent role completion.
    masks = [0]
    for name in bans:
        masks.append(masks[-1] | x.codes.get(name, 0))
    kept = [x.active(b) for b in masks[1:]]
    won = x.success(menu)
    c14, c16 = masks[2], masks[4]
    safe14 = (
        all(x.finals[c14 | d] & won for d in x.next[c14]) if kept[1] and menu else None
    )
    safe16 = bool(won & (1 << x.index[c16])) if kept[3] and menu else None
    fourth = bool(x.needs.get(s4, 0) & (1 << x.index[c16]))
    options = x.response(menu, c16, s4) if fourth else []
    pair = tuple(sorted((f4, f5)))
    return dict(
        material=[name in x.codes for name in bans],
        active=kept,
        safeCloud9Bans=[safe14, safe16],
        playedPairInBook=any(x.plans[i]["pair"] == pair for i in menu),
        playedPairAnswersFourth=any(x.plans[i]["pair"] == pair for i in options),
        respondingCards=len(options),
        respondingModes=sorted({x.plans[i]["mode"] for i in options}),
    )


def audit_case(case, cohort):
    index = case["id"]
    games = snapshot(index)
    games[-1] = games[-1][:12]
    config = dict(id=index, games=games)
    s = context(config)
    wide_s = context(dict(config, opponentMinimum=1))
    prefix_options = finish_options(s, [])
    row = dict(
        id=index,
        cohort=cohort,
        opponent=case["opponent"],
        date=case["at"][:10],
        patch=case["patch"],
        game=case["game"],
        cutoff=s["before"],
        priorGames={seat: len(s["scouts"][seat]["games"]) for seat in "FS"},
        openingPairs={seat: len(items) for seat, items in prefix_options.items()},
    )
    x = None
    menu = ()
    try:
        x = Window(s)
    except ValueError as error:
        row.update(status="abstained", reason=str(error))
    else:
        x.prepare(TARGET, CONTRACT)
        engine = Books(x)
        menu = engine.solve()
        modes = Counter(x.plans[i]["mode"] for i in menu)
        row.update(
            status="book" if menu else "no-guarantee",
            plans=len(x.used),
            controls={k: v["force"] for k, v in engine.comparisons.items()},
            bookSize=len(menu),
            minimum=engine.minimum,
            modes=dict(modes),
            passive=bool(menu) and not bool(x.pressures(menu)[0]),
        )
        row["controls"]["fixedAt12"] = any(x.win(x.leaves[i]) for i in x.used)
        if menu:
            row["book"] = [
                dict(pair=x.plans[i]["pair"], mode=x.plans[i]["mode"]) for i in menu
            ]
        else:
            row.update(
                reason="No book can answer every modeled branch.",
                witness=engine.comparisons["react"]["witness"],
            )
        try:
            wide = Window(wide_s)
        except ValueError as error:
            row["wide"] = dict(status="abstained", reason=str(error))
        else:
            wide.prepare(TARGET, CONTRACT)
            if wide.plans != x.plans:
                raise RuntimeError("Widening changed the Cloud9 cards.")
            fixed = wide.success(menu) if menu else 0
            losses, fixes = wide.pressures(menu, fixed) if menu else (0, [])
            candidates = wide.passive(menu)
            row["wide"] = dict(
                status="tested",
                react=wide.win(wide.success(wide.used)),
                originalBook=wide.win(fixed) if menu else None,
                passiveLosses=losses.bit_count() if menu else None,
                passiveStates=candidates.bit_count() if menu else None,
                banRepairs=fixes,
            )

    # These names identify observed actions. They had no part in the proof,
    # choice of the minimum book, alternate test, or tie breaking.
    actions = REPLAYS[index]["actions"]
    validate(games[:-1] + [actions])
    bans = actions[12:16]
    s4, f4, f5, s5 = actions[16:]
    live_options = finish_options(s, bans)
    row["observed"] = dict(
        bans=bans,
        fourth=s4,
        cloud9Pair=[f4, f5],
        last=s5,
        opponentFourthSupported=any(s4 in pair for pair in live_options["S"]),
        cloud9PairGate=gate(s, "F", picks(actions, "F")),
        opponentPairGate=gate(s, "S", picks(actions, "S")),
        widerOpponentPairGate=gate(wide_s, "S", picks(actions, "S")),
    )
    if x is not None:
        row["observed"]["tree"] = replay(x, menu, actions)
    return row


def summarize(rows):
    solved = [r for r in rows if "controls" in r]
    books = [r for r in solved if r["status"] == "book"]
    wider = [r for r in solved if r["wide"]["status"] == "tested"]
    paired = [r for r in wider if r["status"] == "book"]

    def fraction(subset, condition):
        return dict(
            count=sum(bool(condition(row)) for row in subset), total=len(subset)
        )

    def gain(row):
        c = row["controls"]
        return c["react"] and not c["river"] and not c["side"]

    def replay_tree(row):
        return row["observed"]["tree"]

    return dict(
        cases=len(rows),
        abstained=len(rows) - len(solved),
        noGuarantee=len(solved) - len(books),
        offeredBook=fraction(rows, lambda r: r["status"] == "book"),
        openingPoolGaps=dict(
            cloud9=fraction(rows, lambda r: not r["openingPairs"]["F"]),
            opponent=fraction(rows, lambda r: not r["openingPairs"]["S"]),
            both=fraction(rows, lambda r: not any(r["openingPairs"].values())),
        ),
        controls={
            key: fraction(solved, lambda r: r["controls"][key])
            for key in ("river", "side", "fixedAt12", "fixed", "react")
        },
        beatBothSingleTactics=fraction(solved, gain),
        beatFixedBeforeFourth=fraction(
            solved, lambda r: r["controls"]["react"] and not r["controls"]["fixed"]
        ),
        minimumProven=fraction(books, lambda r: r["minimum"] is not None),
        bookSizeCounts=dict(sorted(Counter(r["bookSize"] for r in books).items())),
        wide=dict(
            solved=fraction(solved, lambda r: r["wide"]["status"] == "tested"),
            anyBook=fraction(wider, lambda r: r["wide"]["react"]),
            originalTested=fraction(books, lambda r: r["wide"]["status"] == "tested"),
            originalSurvives=fraction(paired, lambda r: r["wide"]["originalBook"]),
        ),
        observed=dict(
            opponentFourth=fraction(
                rows, lambda r: r["observed"]["opponentFourthSupported"]
            ),
            opponentPair=fraction(
                rows, lambda r: r["observed"]["opponentPairGate"]["allowed"]
            ),
            widerOpponentPair=fraction(
                rows, lambda r: r["observed"]["widerOpponentPairGate"]["allowed"]
            ),
            cloud9Pair=fraction(
                rows, lambda r: r["observed"]["cloud9PairGate"]["allowed"]
            ),
            bansInTree=fraction(solved, lambda r: all(replay_tree(r)["active"])),
            bothCloud9BansSafe=fraction(
                books, lambda r: all(replay_tree(r)["safeCloud9Bans"])
            ),
            playedPairInBook=fraction(
                books, lambda r: replay_tree(r)["playedPairInBook"]
            ),
            playedPairAnswersFourth=fraction(
                books, lambda r: replay_tree(r)["playedPairAnswersFourth"]
            ),
            bookAnswersFourth=fraction(
                books, lambda r: replay_tree(r)["respondingCards"] > 0
            ),
            **{
                key + "Misses": dict(
                    Counter(
                        r["observed"][key]["reason"]
                        for r in rows
                        if not r["observed"][key]["allowed"]
                    )
                )
                for key in (
                    "cloud9PairGate",
                    "opponentPairGate",
                    "widerOpponentPairGate",
                )
            },
        ),
    )


def audit():
    later_cases = holdout_cases()
    archive = [audit_case(c, "archive") for c in cases()]
    playoffs = [
        audit_case(c, "playoffs") for c in later_cases if c["first"] == "Cloud9"
    ]
    rows = archive + playoffs
    return dict(
        schemaVersion=1,
        evidence="post-hoc-replay",
        contract=CONTRACT,
        target=TARGET,
        population=dict(
            allDrafts=len(ARCHIVE) + len(PLAYOFFS),
            cloud9Drafts=len(archive) + len(second_cases()) + len(later_cases),
            cloud9FirstSeat=len(rows),
        ),
        summary=summarize(rows),
        cohorts=dict(archive=summarize(archive), playoffs=summarize(playoffs)),
        cases=rows,
        sources=dict(
            drafts="LoL-Draft v2026.08 by DeusExMachina1993, adapted from Leaguepedia contributors",
            roles="ChainCC. League of Legends esports match dataset. Accessed 2026-12-17.",
            license="CC BY-SA 4.0",
            notice="metis/open/NOTICE.md",
        ),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DESTINATION)
    args = parser.parse_args()
    args.output.write_text(
        json.dumps(audit(), separators=(",", ":")) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
