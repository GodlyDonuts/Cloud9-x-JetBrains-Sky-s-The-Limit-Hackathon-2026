"""Cross-check the locked Challengers turn-17 forecasts on pinned public inputs."""

from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import replace
from datetime import datetime, timedelta
import json
from pathlib import Path

from metis.closing import Chronology
from metis.closing_data import opening
from metis.closing_margin import board_rankings
from metis.closing_trial import DATA, coefficients
from metis.role_transfer import ROLES, object_sha256
from tools.audit_closing import _missing_role, _project
from tools.challenge_data import prior, targets


FORECAST = "375a97bc5c363e81966f1e98c1ed33afb935d8cbe700437282f510d2d5322c0d"
CONTROLS = ("field", "team", "role", "comfort")
METHODS = ("model", *CONTROLS)
EMBARGO = timedelta(hours=6)
WINDOW = timedelta(days=42)


def check(actual, expected, context):
    if actual != expected:
        raise ValueError(f"Audit mismatch at {context}: {actual!r} != {expected!r}")


def ready_history(fixtures, cutoff):
    return [f for f in fixtures if f.maps[-1].at + EMBARGO <= cutoff]


def draft_issue(board):
    """Determine whole-fixture eligibility before counting any draft observations."""
    locks = set()
    issue = ""
    for game in board.maps:
        picks = (*game.picks[0], *game.picks[1])
        bans = (*game.bans[0], *game.bans[1])
        if "" in picks or len(set(picks)) != 10 or not locks.isdisjoint(picks):
            return "incomplete or repeated pick"
        if not issue:
            if "" in bans:
                issue = "missing ban"
            elif len(set(picks + bans)) != 20:
                issue = "repeated action"
            elif not locks.isdisjoint(bans):
                issue = "ban of earlier lock"
        locks.update(picks)
    return issue


class ControlHistory:
    """Raw counts from complete earlier series, shared across maps at a cutoff."""

    def __init__(self, fixtures, cutoff, clubs):
        self.picks = Counter()
        self.recent = Counter()
        self.old_role = Counter()
        self.recent_role = Counter()
        self.annual_club = {club: Counter() for club in clubs}
        self.recent_club = {club: Counter() for club in clubs}
        self.annual_club_role = {club: Counter() for club in clubs}
        since = cutoff - WINDOW
        for fixture in fixtures:
            for game in fixture.maps:
                recent = game.at >= since
                annual = game.at.year == cutoff.year
                roles_known = all(set(roles) == set(ROLES) for roles in game.roles)
                for club, picks, roles in zip(game.teams, game.picks, game.roles):
                    self.picks.update(picks)
                    if recent:
                        self.recent.update(picks)
                    if club in clubs:
                        if recent:
                            self.recent_club[club].update(picks)
                        if annual:
                            self.annual_club[club].update(picks)
                    if roles_known:
                        observations = tuple(zip(picks, roles))
                        (self.recent_role if recent else self.old_role).update(
                            observations
                        )
                        if annual and club in clubs:
                            self.annual_club_role[club].update(observations)

    def rankings(self, op):
        team = op.teams[1]
        visible = set((*op.first, *op.second, *op.bans[0], *op.bans[1]))
        check(len(visible), 17, f"{op.ref} visible actions")
        check(visible.isdisjoint(op.locked), True, f"{op.ref} unlocked actions")
        pool = sorted(self.picks.keys() - visible - op.locked)
        role = _missing_role(op.second, self.recent_role, self.old_role)
        order = {name: {} for name in CONTROLS}
        for champion in pool:
            field = (-self.recent[champion], -self.picks[champion], champion)
            position = (champion, role)
            lane = (-self.recent_role[position], *field)
            order["field"][champion] = field
            order["team"][champion] = (
                -self.annual_club[team][champion],
                -self.recent_club[team][champion],
                *field,
            )
            order["role"][champion] = lane
            order["comfort"][champion] = (-self.annual_club_role[team][position], *lane)
        return pool, {
            method: sorted(keys, key=keys.__getitem__)[:3]
            for method, keys in order.items()
        }


def grade(names, reserve, ending):
    """Grade two locked suggestions and a separately priced reserve."""
    taken = sum(name in ending[:2] for name in names)
    available = bool(taken and reserve is not None and reserve not in ending[:2])
    return dict(
        hit=int(ending[-1] in names),
        first=int(ending[-1] in names[:1]),
        taken=taken,
        prepared=int(reserve is not None),
        denied=int(reserve is not None and taken > 0),
        callable=int(available),
        added=int(available and reserve == ending[-1]),
    )


def check_opening(board, index):
    """Perturb all hidden turns and omit all later maps from the live projection."""
    current = board.maps[index]
    first, second = current.picks
    hidden = (first[3], first[4], second[4])
    changed = replace(
        current,
        picks=((*first[:3], hidden[2], hidden[1]), (*second[:4], hidden[0])),
        roles=((), ()),
        players=((), ()),
    )
    altered = replace(board, maps=(*board.maps[:index], changed), best_of=None)
    independent = _project(board, index)
    check(opening(board, index), independent, f"{current.ref} live projection")
    check(
        opening(altered, index), independent, f"{current.ref} hidden turn independence"
    )
    return independent


def audit(groups, external, forecast, results, version):
    groups = sorted(groups, key=lambda s: (s.board.cutoff, s.ref))
    history = [*external, *(s.board for s in groups if not draft_issue(s.board))]
    model = Chronology(history)
    summary = results["summary"]["drafts"]
    labels = results["labels"]
    check(len(forecast["fixtures"]), len(groups), "forecast fixture count")
    check(len(labels), len(groups), "revealed fixture count")
    totals = {m: Counter() for m in METHODS}
    quality = Counter()
    buckets = {}
    history_range = []
    model_date = datetime.fromisoformat(version["date"])
    for s, fixture, label in zip(groups, forecast["fixtures"], labels):
        board = s.board
        cutoff = board.cutoff
        league = board.maps[0].league
        issue = draft_issue(board)
        check(s.draft_issue, issue, f"{s.ref} loader quarantine")
        check(fixture["draftIssue"], issue, f"{s.ref} forecast quarantine")
        identity = (s.ref, league, cutoff.isoformat())
        for row in (fixture, label):
            check(tuple(row[k] for k in ("ref", "league", "cutoff")), identity, s.ref)
            check(len(row["drafts"]), len(board.maps), f"{s.ref} map count")
        check(len(s.schedule), len(board.maps), f"{s.ref} scheduled map count")
        eligible = ready_history(history, cutoff) if not issue else []
        check(
            fixture["earlier"]["drafts"],
            None if issue else len(eligible),
            f"{s.ref} prior fixtures",
        )
        if issue:
            quality[issue] += len(board.maps)
        else:
            check(model_date <= cutoff, True, f"{s.ref} model release")
            controls = ControlHistory(eligible, cutoff, board.maps[0].teams)
            past_maps = sum(len(f.maps) for f in eligible)
            history_range.append(past_maps)
        for i, (game, slot, call, observed) in enumerate(
            zip(board.maps, s.schedule, fixture["drafts"], label["drafts"])
        ):
            ref = game.ref
            metadata = dict(
                ref=ref,
                team=game.teams[1],
                number=game.number,
                redFirst=slot["redFirst"],
            )
            check({k: call[k] for k in metadata}, metadata, ref)
            check(call["first"], game.teams[0], f"{ref} first selection")
            check(call["public"], slot["public"], f"{ref} calendar ID")
            quality["missing roles"] += not all(game.roles)
            ending, hits, rank = [], [], None
            if issue:
                check(
                    set(call) & {"state", "order", "reserves", "history"},
                    set(),
                    f"{ref} quarantine",
                )
            else:
                op = check_opening(board, i)
                pool, shortlists = controls.rankings(op)
                check(call["history"], past_maps, f"{ref} prior maps")
                check(sorted(call["order"]), pool, f"{ref} exact pool")
                state = call["state"]
                boundary = dict(
                    ref=ref,
                    first=list(op.first),
                    second=list(op.second),
                    teams=list(op.names),
                    league=league,
                    patch=op.patch,
                    game=op.number,
                    cutoff=cutoff.isoformat(),
                    bans=[list(seat) for seat in op.bans],
                    locked=sorted(op.locked),
                    candidates=len(pool),
                    pool=object_sha256(pool),
                    version=version["date"],
                )
                check({k: state[k] for k in boundary}, boundary, f"{ref} opening")
                # Reuse the frozen model only after independently projecting the opening.
                model_board = model.view(op)
                check(model.games, past_maps, f"{ref} live history boundary")
                order = [
                    name
                    for name, _, _ in board_rankings(model_board, version["weights"])
                ]
                check(call["order"], order, f"{ref} model replay")
                shortlists["model"] = order[:3]
                check(set(state["tips"]), set(METHODS), f"{ref} forecast methods")
                check(set(call["reserves"]), set(METHODS), f"{ref} reserve methods")
                ending = [*game.picks[0][3:], game.picks[1][4]]
                if ending[-1] in order:
                    rank = order.index(ending[-1]) + 1
                quality["unseen answer"] += rank is None
                for method in METHODS:
                    names = shortlists[method][:2]
                    reserve = next(iter(shortlists[method][2:]), None)
                    check(
                        state["tips"][method], names, f"{ref} {method} primary ranking"
                    )
                    check(
                        call["reserves"][method],
                        reserve,
                        f"{ref} {method} reserve ranking",
                    )
                    score = grade(names, reserve, ending)
                    totals[method].update(score)
                    if score["hit"]:
                        hits.append(method)
            check(
                observed,
                dict(metadata, end=ending, hits=hits, rank=rank),
                f"{ref} revealed label",
            )
            side = "red" if slot["redFirst"] else "blue"
            keys = [("pooled",), ("leagues", league), ("firstSelection", side)]
            if game.number > 1:
                keys.append(("later",))
            for key in keys:
                aggregate = buckets.setdefault(
                    key, dict(n=0, hits=dict.fromkeys(METHODS, 0))
                )
                aggregate["n"] += 1
                for method in hits:
                    aggregate["hits"][method] += 1
    for key, expected in buckets.items():
        actual = summary[key[0]] if len(key) == 1 else summary[key[0]][key[1]]
        check(actual, expected, f"hits for {' / '.join(key)}")
    best = max(CONTROLS, key=buckets[("pooled",)]["hits"].__getitem__)
    cost = {
        m: {k: totals[m][k] for k in ("prepared", "denied", "callable", "added")}
        for m in METHODS
    }
    check(
        results["diagnostics"]["drafts"], dict(best=best, cost=cost), "reserve totals"
    )
    return dict(
        fixtures=len(groups),
        maps=buckets[("pooled",)]["n"],
        quality=dict(quality),
        map_history=[min(history_range), max(history_range)],
        methods=totals,
    )


def run(calendar, snapshots, earlier, forecast_path, results_path):
    forecast = json.loads(forecast_path.read_bytes())
    results = json.loads(results_path.read_bytes())
    check(object_sha256(forecast), FORECAST, "sealed forecast digest")
    check(results["forecast"], FORECAST, "reveal forecast digest")
    return audit(
        targets(calendar, snapshots),
        prior(earlier, snapshots),
        forecast,
        results,
        coefficients()["versions"][-1],
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("calendar", "snapshots", "earlier", "results"):
        parser.add_argument(arg, type=Path)
    parser.add_argument(
        "--forecast", type=Path, default=DATA / "challenge-forecasts.json"
    )
    args = parser.parse_args()
    report = run(
        args.calendar, args.snapshots, args.earlier, args.forecast, args.results
    )
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
