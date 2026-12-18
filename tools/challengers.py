"""Freeze two decisions before joining the separate 2026 observed answers."""

from __future__ import annotations
import argparse
from copy import copy
from datetime import datetime
import json
from pathlib import Path
from time import perf_counter

from metis.closing import Chronology, METHODS as CLOSING
from metis.closing_data import opening
from metis.closing_margin import board_rankings
from metis.closing_trial import DATA, WEIGHTS, coefficients, case
from metis.new_pair import FEATURES, FixtureQuery, History, passes
from metis.role_transfer import file_sha256, object_sha256
from tools.challenge_calendar import INVENTORY_SHA256
from tools.challenge_data import targets, prior

PROTOCOL = "860c48ced90113a2ea80a0ed430da6659c0fc3f3debf2bd6ad9527b1cd51d566"
FIT = "01e4dbf9c5782cf9d4a50a26b3c56f007bf49eda73c0cc0641091945582c932d"


def pair_weights():
    spec = json.loads((DATA / "first-pair-weights.json").read_bytes())
    docs = DATA.parents[1] / "docs"
    if (
        object_sha256(spec) != FIT
        or file_sha256(docs / "PAIR_FIT.md") != spec["plan"]
        or file_sha256(docs / "CHALLENGE_PROTOCOL.md") != PROTOCOL
        or tuple(spec["columns"]) != FEATURES
    ):
        raise ValueError("The registered model or protocol changed.")
    return spec["model"]["weights"]


def trace(board, ab):
    u = board.us
    h, f, lcl = board.known(ab)

    def witness(champ):
        last, seat = max(u.examples[champ], key=lambda g: (g[0].at, g[0].ref))
        return dict(
            ref=last.ref,
            day=last.at.date().isoformat(),
            number=last.number,
            vs=last.names[1 - seat],
            role=last.roles[seat][last.picks[seat].index(champ)]
            if last.roles[seat]
            else None,
        )

    return dict(
        pair=ab,
        picks=[u.season[c] for c in ab],
        recent=[u.recent[c] for c in ab],
        witness=[witness(c) for c in ab],
        past=passes(u, *ab),
        clubs=board.abroad(ab),
        home=lcl,
        away=f - lcl,
        weight=h,
    )


def forecast_pair(history, q, weights, blocked=False):
    # This API has no object describing the target fixture, draft or lineup.
    board = history.view(q)
    predictions = (
        {name: [] for name in ("model", "club", "local", "foreign", "combined")}
        if blocked
        else board.forecast(weights)
    )
    names = sorted({ab for choices in predictions.values() for ab in choices})
    return dict(
        team=q.club,
        vs=q.opponent,
        starts=board.us.n,
        fixtures=board.us.series_count,
        blocked=blocked,
        candidates=0 if blocked else len(board.options),
        pool=object_sha256([] if blocked else board.options),
        tips=predictions,
        evidence=[trace(board, ab) for ab in names],
    )


def forecast_map(history, op, version):
    if datetime.fromisoformat(version["date"]) > op.cutoff:
        raise ValueError("Attempt to use a later fit.")
    board = history.view(op)
    record = case(board, version)
    record.pop("transfer")
    order = [c for c, _, _ in board_rankings(board, version["weights"])]
    if record["tips"]["model"] != order[:2]:
        raise ValueError("Changed top two.")
    # Independent diagnostic only. The main score always uses tips verbatim.
    extra = {"model": order[2] if len(order) > 2 else None}
    for method in CLOSING[1:]:
        remainder = copy(board)
        remainder.options = [
            n for n in board.options if n not in record["tips"][method]
        ]
        following = remainder.controls()[method]
        extra[method] = following[0] if following else None
    return dict(state=record, reserves=extra, order=order, history=history.games)


def freeze(groups, external, weights, version):
    # Only eligible earlier maps are entered into either clock. The pair
    # competition can keep maps with a missing ban and complete legal picks.
    full = Chronology([*external, *(s.board for s in groups if not s.draft_issue)])
    clubs = History([*external, *(s.board for s in groups if not s.picks_issue)])
    full_count, clubs_count = len(full.pending), len(clubs.pending)
    result = []
    uncertified = set()
    for s in sorted(groups, key=lambda g: (g.board.cutoff, g.ref)):
        calendar = s.schedule[0]
        ids = sorted([calendar["first"], calendar["second"]])
        time = s.board.cutoff
        league = s.board.maps[0].league
        pairs = [
            forecast_pair(
                clubs,
                FixtureQuery(time, league, t, o),
                weights,
                (league, t) in uncertified,
            )
            for t, o in (ids, ids[::-1])
        ]
        if s.picks_issue:
            uncertified.update((league, club) for club in ids)
        drafts = []
        for i, slot in enumerate(s.schedule):
            draft = dict(
                ref=slot["ref"],
                public=slot["public"],
                number=slot["number"],
                first=slot["first"],
                team=slot["second"],
                redFirst=slot["redFirst"],
            )
            if not s.draft_issue:
                draft.update(forecast_map(full, opening(s.board, i), version))
            drafts.append(draft)
        result.append(
            dict(
                ref=s.ref,
                event=s.event,
                league=league,
                cutoff=time.isoformat(),
                pairs=pairs,
                drafts=drafts,
                draftIssue=s.draft_issue,
                earlier=dict(
                    pairs=clubs_count - len(clubs.pending),
                    drafts=None if s.draft_issue else full_count - len(full.pending),
                ),
            )
        )
    return dict(
        protocol=PROTOCOL,
        calendar=INVENTORY_SHA256,
        fixtureCount=len(result),
        pairFit=FIT,
        closingFit=WEIGHTS,
        fixtures=result,
    )


def check_sources(product, expected):
    if (
        object_sha256(product) != expected
        or product["protocol"] != PROTOCOL
        or product["calendar"] != INVENTORY_SHA256
        or product["pairFit"] != FIT
        or product["closingFit"] != WEIGHTS
    ):
        raise ValueError(
            "Use the registered forecast ledger and its pre-reveal digest."
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("calendar", type=Path)
    parser.add_argument("snapshots", type=Path)
    parser.add_argument("output", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--freeze", type=Path, metavar="EARLIER")
    mode.add_argument("--reveal", type=Path, metavar="FORECAST")
    parser.add_argument(
        "--expected", help="Frozen forecast object hash, required for reveal only."
    )
    args = parser.parse_args()
    if bool(args.reveal) != bool(args.expected) or args.output.exists():
        parser.error(
            "Provide a new output path and use --expected only together with --reveal."
        )
    then = perf_counter()
    weights = pair_weights()
    if args.freeze:
        seed = prior(args.freeze, args.snapshots)
        groups = targets(args.calendar, args.snapshots)
        product = freeze(groups, seed, weights, coefficients()["versions"][-1])
        print(
            "Series",
            product["fixtureCount"],
            "drafts quarantined",
            sum(len(s["drafts"]) for s in product["fixtures"] if s["draftIssue"]),
        )
    else:
        from metis.challenge_score import score

        source = json.loads(args.reveal.read_bytes())
        check_sources(source, args.expected)
        product = score(source, targets(args.calendar, args.snapshots))
        for k in ("pairs", "drafts"):
            section = product["summary"][k]
            print(k, section["pooled"], "passes", section["passes"])
    with args.output.open("x", encoding="utf-8") as out:
        json.dump(
            product, out, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        )
        out.write("\n")
    print("Object SHA-256", object_sha256(product))
    print("Seconds", round(perf_counter() - then, 2))


if __name__ == "__main__":
    main()
