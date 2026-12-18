"""Join the sealed forecasts to the 2026 observations, without re-ranking.

No fitting, external history, candidate feature calculation or prediction
module is needed to score a previously issued forecast. Reconstruct each
club's eligibility independently, directly from its earlier games.
"""

from __future__ import annotations
from collections import Counter, defaultdict
from datetime import timedelta
from itertools import combinations

from metis.challenge_stats import DRAWS, DRAFT_CONTROLS, PAIR_CONTROLS, report
from metis.closing_data import opening
from metis.role_transfer import object_sha256


def require(valid, reason):
    if not valid:
        raise ValueError(reason)


def _check_lengths(choices, pool, controls):
    require(set(choices) == {"model", *controls}, "A comparison disappeared.")
    members = set(pool)
    require(len(members) == len(pool), "Candidate duplicated.")
    for choices_for_method in choices.values():
        require(
            len(choices_for_method) == len(set(choices_for_method)) == min(2, len(pool))
            and members.issuperset(choices_for_method),
            "Missing, repeated or ineligible suggestion.",
        )


def _club_check(call, earlier, now):
    """Validate the complete choice set, activity and evidence against the past."""
    require(all(s.board.ready <= now for s in earlier), "Club embargo violation.")
    blocked = any(s.picks_issue for s in earlier)
    known = [s for s in earlier if not s.picks_issue]
    prior = [(g, g.teams.index(call["team"])) for s in known for g in s.board.maps]
    frequency, recent = Counter(), Counter()
    seen = set()
    witnesses = {}
    for g, seat in prior:
        five = g.picks[seat]
        frequency.update(five)
        if g.at >= now - timedelta(days=42):
            recent.update(five)
        seen.update(combinations(sorted(five), 2))
        for c in five:
            witnesses[c] = g.ref

    possible = sorted(c for c in frequency if frequency[c] >= 2)
    pool = [] if blocked else [ab for ab in combinations(possible, 2) if ab not in seen]
    require(
        call["blocked"] == blocked
        and call["starts"] == len(prior)
        and call["fixtures"] == len(known)
        and call["candidates"] == len(pool)
        and call["pool"] == object_sha256(pool),
        "Changed historical choice set.",
    )
    tips = {key: list(map(tuple, seq)) for key, seq in call["tips"].items()}
    _check_lengths(tips, pool, PAIR_CONTROLS)
    supported = sorted({ab for seq in tips.values() for ab in seq})
    require(
        [tuple(e["pair"]) for e in call["evidence"]] == supported,
        "Missing pair evidence.",
    )
    for e, ab in zip(call["evidence"], supported):
        require(
            e["picks"] == [frequency[c] for c in ab]
            and e["recent"] == [recent[c] for c in ab]
            and [w["ref"] for w in e["witness"]] == [witnesses[c] for c in ab],
            "Pre-series trace does not agree with past lineups.",
        )
    return tips


def _club(call, earlier, series):
    team = call["team"]
    tips = _club_check(call, earlier, series.board.cutoff)
    lineups = []
    landed = {}
    if not series.picks_issue:
        for g in series.board.maps:
            seat = g.teams.index(team)
            five = g.picks[seat]
            lineups.append(
                dict(ref=g.ref, number=g.number, five=five, roles=g.roles[seat])
            )
            for a, b in combinations(sorted(five), 2):
                landed[a, b] = g.number
    played = [
        dict(pair=e["pair"], number=landed[tuple(e["pair"])])
        for e in call["evidence"]
        if tuple(e["pair"]) in landed
    ]
    hits = [m for m in ("model", *PAIR_CONTROLS) if any(ab in landed for ab in tips[m])]
    return dict(team=team, hits=hits, played=played, lineups=lineups)


def _draft(call, series, i):
    game, slot = series.board.maps[i], series.schedule[i]
    require(
        call["first"] == game.teams[0]
        and call["team"] == game.teams[1]
        and call["ref"] == game.ref
        and call["redFirst"] == slot["redFirst"]
        and call["number"] == game.number
        and call["public"] == slot["public"],
        "A map, side or first selection changed.",
    )
    result = dict(
        team=game.teams[1],
        number=game.number,
        ref=game.ref,
        redFirst=slot["redFirst"],
        hits=[],
        rank=None,
        end=[],
    )
    if series.draft_issue:
        require(not (set(call) & {"state", "reserves", "order"}), "Quarantine ignored.")
        return result
    op = opening(series.board, i)
    state, order = call["state"], call["order"]
    boundary = dict(
        ref=op.ref,
        first=op.first,
        second=op.second,
        teams=op.names,
        league=op.league,
        patch=op.patch,
        game=op.number,
        cutoff=op.cutoff.isoformat(),
        bans=op.bans,
        locked=sorted(op.locked),
        candidates=len(order),
        pool=object_sha256(sorted(order)),
    )
    require(
        object_sha256(boundary) == object_sha256({key: state[key] for key in boundary})
        and not op.taken.intersection(order),
        "A forecast is inconsistent with the first 17 actions.",
    )
    tips, third = state["tips"], call["reserves"]
    _check_lengths(tips, order, DRAFT_CONTROLS)
    require(
        tips["model"] == order[:2]
        and set(third) == set(tips)
        and third["model"] == (order[2] if len(order) > 2 else None),
        "Changed top of the list.",
    )
    for method, reserve in third.items():
        require(
            (len(order) < 3 and reserve is None)
            or (reserve in order and reserve not in tips[method]),
            "Invalid extra preparation slot.",
        )
    answer = game.picks[1][-1]
    return dict(
        result,
        hits=[m for m in ("model", *DRAFT_CONTROLS) if answer in tips[m]],
        rank=order.index(answer) + 1 if answer in order else None,
        end=[*game.picks[0][-2:], answer],
    )


def _join(product, groups):
    require(
        product["fixtureCount"] == len(product["fixtures"]) == len(groups),
        "Changed forecast denominator.",
    )
    past = defaultdict(list)
    results = []
    for f, s in zip(
        product["fixtures"], sorted(groups, key=lambda g: (g.board.cutoff, g.ref))
    ):
        now = s.board.cutoff
        league = s.board.maps[0].league
        clubs = sorted(s.board.maps[0].teams)
        require(
            f["ref"] == s.ref
            and f["event"] == s.event
            and f["league"] == league
            and f["cutoff"] == now.isoformat()
            and f["draftIssue"] == s.draft_issue
            and len(f["drafts"]) == len(s.board.maps)
            and [c["team"] for c in f["pairs"]] == clubs
            and [c["vs"] for c in f["pairs"]] == clubs[::-1],
            "Fixture, club or availability changed.",
        )
        current = dict(
            ref=s.ref,
            cutoff=f["cutoff"],
            league=league,
            picksIssue=s.picks_issue,
            pairs=[_club(c, past[now.year, league, c["team"]], s) for c in f["pairs"]],
            drafts=[_draft(c, s, i) for i, c in enumerate(f["drafts"])],
        )
        results.append(current)
        for club in clubs:
            past[now.year, league, club].append(s)
    return results


def _strongest(section, controls):
    # Fixed order in the protocol resolves ties between controls.
    return max(controls, key=section["pooled"]["hits"].__getitem__)


def _calls(fixtures, labels, best):
    counts = {
        m: dict(offered=0, fielded=0, abroad=0, abroadFielded=0)
        for m in ("model", *PAIR_CONTROLS)
    }
    blocked = blank = 0
    examples = dict(alone=None, missed=None)
    for f, answers in zip(fixtures, labels):
        for call, row in zip(f["pairs"], answers["pairs"]):
            blank += call["candidates"] == 0
            blocked += call["blocked"]
            landed = {tuple(e["pair"]) for e in row["played"]}
            abroad = {tuple(e["pair"]) for e in call["evidence"] if e["clubs"] >= 2}
            for method, tips in call["tips"].items():
                selected = set(map(tuple, tips))
                counter = counts[method]
                counter["offered"] += len(selected)
                counter["fielded"] += len(selected & landed)
                counter["abroad"] += len(selected & abroad)
                counter["abroadFielded"] += len(selected & abroad & landed)
            example = dict(ref=f["ref"], team=call["team"])
            if row["hits"] == ["model"] and not examples["alone"]:
                examples["alone"] = example
            if (
                best in row["hits"]
                and "model" not in row["hits"]
                and not examples["missed"]
            ):
                examples["missed"] = example
    for counter in counts.values():
        n = counter["offered"]
        counter["false"] = n - counter["fielded"]
        counter["falsePerSpot"] = counter["false"] / n if n else None
        counter["unused"] = 4 * len(fixtures) - n
    return dict(
        best=best, spots=counts, blank=blank, blocked=blocked, examples=examples
    )


def reserve_slot(draft, answer, method):
    """Apply a fixed, additional third choice only after a denial at 18–19."""
    third = draft.get("reserves", {}).get(method)
    end = answer["end"]
    if third is None or not end:
        return dict(prepared=False, denied=False, callable=False, added=False)
    denied = bool(set(end[:2]).intersection(draft["state"]["tips"][method]))
    callable_now = denied and third not in end[:2]
    return dict(
        prepared=True,
        denied=denied,
        callable=callable_now,
        added=callable_now and third == end[-1],
    )


def _reserves(fixtures, labels, best):
    result = {}
    for method in ("model", *DRAFT_CONTROLS):
        rows = [
            reserve_slot(draft, answer, method)
            for f, answers in zip(fixtures, labels)
            for draft, answer in zip(f["drafts"], answers["drafts"])
        ]
        result[method] = {
            key: sum(row[key] for row in rows)
            for key in ("prepared", "denied", "callable", "added")
        }
    return dict(best=best, cost=result)


def _quality(fixtures, groups):
    missing = sum(not all(g.roles) for s in groups for g in s.board.maps)
    ban = Counter()
    for s in groups:
        if s.draft_issue:
            ban[s.draft_issue] += len(s.board.maps)
    earlier = {}
    for task in ("pairs", "drafts"):
        counts = [
            f["earlier"][task] for f in fixtures if f["earlier"][task] is not None
        ]
        earlier[task] = [min(counts), max(counts)] if counts else []
    return dict(
        mapsWithoutRoles=missing,
        quarantinedMaps=dict(ban),
        incompleteFixtures=sum(bool(s.picks_issue) for s in groups),
        priorSeriesRange=earlier,
    )


def score(product, groups, *, draws=DRAWS):
    labels = _join(product, groups)
    summary = report(labels, draws=draws)
    fixtures = product["fixtures"]
    return dict(
        forecast=object_sha256(product),
        summary=summary,
        labels=labels,
        diagnostics=dict(
            quality=_quality(fixtures, groups),
            pairs=_calls(fixtures, labels, _strongest(summary["pairs"], PAIR_CONTROLS)),
            drafts=_reserves(
                fixtures, labels, _strongest(summary["drafts"], DRAFT_CONTROLS)
            ),
        ),
    )
