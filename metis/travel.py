"""How far back should staff scout a player? June LCS draft + prior LCK starts.

This module adds lineup permissions in an independent, retrospective sensitivity
analysis. All old appearance counts, positions and Cloud9's menu stay frozen.
The registered wave and closing-ban variants are deliberately unchanged.
"""

from collections import defaultdict
from functools import lru_cache
import json
from pathlib import Path

from . import hinge, whole_book
from .lab import DEFAULT
from .wave import Study
from .whole_book import ids

JOINS = ("Camille", "Shen")
RULE = "sequential"
PROBE = ("Annie", "Gragas", "Wukong")


def draft_order(state):
    """Opportunities use recorded roles in PRIOR games, never the held-out slots.

    Seeing a late top pick does not prove Liquid had committed to keeping top
    open at 17. Classify comparable earlier lineups after their games only.
    """
    from .draft import ARCHIVE
    from .opportunity import report

    scout = state["scouts"]["S"]
    by_id = {(g["series"], g["game"]): g for g in scout["games"]}
    closing = report(state, "S", 3)
    records = []
    for source, status in zip(
        closing["games"], closing["champions"]["Gwen"]["history"]
    ):
        game = by_id[source["series"], source["game"]]
        player, top, *_ = game["players"]["Top"]
        if player != scout["lineup"]["Top"]:
            continue
        actions = ARCHIVE[source["id"]]["actions"]
        jungler = game["players"]["Jungle"][1]
        top_at = actions.index(top) + 1
        jungle_at = actions.index(jungler) + 1
        free = status[0] not in ("unreleased", "locked")
        # A recorded Gwen pick would itself be an opportunity.
        open_top = free and "Gwen" not in actions[: top_at - 1]
        open_17 = free and "Gwen" not in actions[:16]
        open_last = free and "Gwen" not in actions[: source["lastTurn"]]
        late = source["seat"] == "S" and open_17 and top_at >= 17
        records.append(
            dict(
                **{
                    k: source[k]
                    for k in (
                        "at",
                        "game",
                        "patch",
                        "vs",
                        "seat",
                        "reference",
                        "series",
                    )
                },
                top=top,
                jungle=jungler,
                topAt=top_at,
                jungleAt=jungle_at,
                openAtTop=open_top,
                openAtLast=open_last,
                openAt17=open_17,
                late=late,
                both=late and jungle_at >= 17,
                fourth=game["picks"][3],
                last=game["picks"][4],
            )
        )
    return dict(
        games=records,
        eligible=sum(r["openAtTop"] for r in records),
        late=sum(r["late"] for r in records),
        paired=sum(r["both"] for r in records),
        topFirst=sum(r["both"] and r["topAt"] == 17 for r in records),
        at17=sum(r["late"] and r["topAt"] == 17 for r in records),
        final=sum(r["openAtLast"] for r in records),
    )


@lru_cache(maxsize=1)
def evidence():
    study = whole_book.cached(RULE).h.x
    team = study.s["scouts"]["S"]
    profile = json.loads(
        Path(__file__)
        .with_name("open")
        .joinpath("morgan.json")
        .read_text(encoding="utf-8")
    )
    if profile["name"] != team["lineup"]["Top"] or profile["role"] != "Top":
        raise ValueError("The LCK projection and the LCS starter disagree.")
    if profile["scope"]["end_utc_exclusive"][:10] >= study.s["before"][:10]:
        raise ValueError("Later series cannot supply prior appearances.")
    overseas = defaultdict(list)
    for game in profile["games"]:
        if game["at"][:10] >= study.s["before"][:10]:
            raise ValueError("An observation crosses the scouting cutoff.")
        overseas[game["champion"]].append(game)
    domestic = defaultdict(list)
    for g in team["games"]:
        player, name, *_ = g["players"]["Top"]
        if player == profile["name"]:
            domestic[name].append(
                {k: g[k] for k in ("game", "series", "at", "reference", "vs", "patch")}
            )
    pool = set(study.s["pools"]["S"]["Top"])
    rows = []
    for name in sorted(set(overseas) | set(domestic)):
        games = overseas[name]
        rows.append(
            dict(
                name=name,
                korean=len(games),
                series=len({g["series"] for g in games}),
                lcs=len(domestic[name]),
                team=team["counts"][name],
                home=name in pool,
                state="locked"
                if name in study.locked
                else "admitted"
                if name in pool
                else "extra",
                games=games,
                local=domestic[name],
            )
        )
    return dict(
        player=profile["name"],
        team=profile["team"],
        league=profile["league"],
        year=profile["year"],
        domestic=len(team["games"]),
        starts=sum(map(len, domestic.values())),
        prior=len(profile["games"]),
        order=draft_order(study.s),
        priorSeries=len({g["series"] for g in profile["games"]}),
        rows=rows,
        extras=[r["name"] for r in rows if r["state"] == "extra" and r["korean"]],
        repeated=[
            r["name"] for r in rows if r["state"] == "extra" and r["series"] >= 2
        ],
        cutoff=study.s["before"],
        patch=study.s["patch"],
    )


def controls(body):
    if not isinstance(body, dict) or set(body) - {"allow", "joins", "gwenLast"}:
        raise ValueError(
            "Choose the opponent's prior top picks and conditional engage tools."
        )

    def valid(k, names):
        items = body.get(k, [])
        if (
            not isinstance(items, list)
            or len(items) > len(names)
            or any(not isinstance(c, str) or c not in names for c in items)
            or len(set(items)) != len(items)
        ):
            raise ValueError("Choose distinct names from the observed study.")
        return tuple(sorted(items))

    allow = valid("allow", evidence()["extras"])
    late = body.get("gwenLast", False)
    if type(late) is not bool or (late and "Gwen" not in allow):
        raise ValueError("Allow Gwen before restricting her to the final pick.")
    return allow, valid("joins", JOINS), late


def identity(c):
    job = c.assignment
    return tuple(sorted(job["mapping"].items())), tuple(
        job[k] for k in ("mode", "solo", "holder", "mover")
    )


@lru_cache(maxsize=8)
def model(allow, joins, gwen_last=False):
    base = whole_book.cached(RULE)
    if not allow and not joins and not gwen_last:
        return base
    result = whole_book.WholeBook(
        RULE,
        source=hinge.Hinge(
            Study(
                DEFAULT,
                RULE,
                extra_tops=allow,
                joins=joins,
                last_only=("Gwen",) if gwen_last else (),
            )
        ),
    )
    # Any fixed-menu or edit comparison by ID requires this invariant.
    if [identity(c) for c in base.h.cards] != [identity(c) for c in result.h.cards]:
        raise ValueError(
            "Home assignments changed during an opponent-only intervention."
        )
    return result


def compact(m, mask):
    return dict(
        ids=ids(mask), newPairs=m.novelty(mask).bit_count(), plans=mask.bit_count()
    )


def base_menu():
    base = whole_book.cached(RULE)
    return min(base.frontier, key=base.novel_first)


def best(m, objective):
    if not m.frontier:
        return None
    winner = min(m.frontier, key=objective)
    ties = [u for u in m.frontier if objective(u)[:2] == objective(winner)[:2]]
    return dict(**compact(m, winner), ties=sorted(ids(u) for u in ties))


def cost(m):
    return dict(
        familiar=best(m, m.novel_first),
        compact=best(m, m.size_first),
        frontier=len(m.frontier),
        defeated=m.defeats(m.all),
    )


def repairs(m, original):
    """First minimize total new pairings. Preserve the most prepared cards on ties."""
    if not m.frontier:
        return None

    def delta(mask):
        return dict(
            **compact(m, mask), add=ids(mask & ~original), drop=ids(original & ~mask)
        )

    ties = best(m, m.novel_first)["ties"]
    candidates = [sum(1 << i for i in values) for values in ties]
    replace = min((original & ~n).bit_count() for n in candidates)
    closest = [delta(n) for n in candidates if (original & ~n).bit_count() == replace]
    pinned = {n | original for n in m.frontier}
    minimum = min(m.size_first(mk)[:2] for mk in pinned)
    intact = [
        delta(n)
        for n in sorted(pinned, key=m.size_first)
        if m.size_first(n)[:2] == minimum
    ]
    return dict(change=closest, preserve=intact)


def clause(m, first, second):
    row = next(f for f in m.incoming if f.name == first)
    return row, next(t for t in row.seconds if t.name == second)


def one_pair_proof(m):
    """Grant every prior card for free. Separate contesting a pick from countering it."""
    first, second, fourth = PROBE
    f, r = clause(m, first, second)
    trial = dict(r.fourths)
    fourth_mask = trial.get(fourth, 0)
    rows = []
    for roles, choices in m.by_pair.items():
        if choices & m.played:
            continue
        full = m.played | choices
        blockers = m.obstructions(full)
        gaps = r.gaps(full)
        rows.append(
            dict(
                roles=dict(roles),
                ids=ids(choices),
                passes=not blockers,
                fourthOK=bool(full & fourth_mask),
                firsts=[q["name"] for q in blockers],
                collision=sorted({c for _, c in roles} & set(gaps)),
                misses=gaps,
                witnesses=blockers[:1],
            )
        )
    return dict(
        first=first,
        second=second,
        fourth=fourth,
        possible=[s.name for s in f.valid(m.all)],
        literal=sum(s.count for s in f.valid(m.all)),
        replyCount=sum(s.count for s in f.seconds),
        bans=[
            dict(
                name=s.name,
                count=s.count,
                gaps=s.gaps(m.all),
                plan=s.gaps(base_menu()),
                fourths=len(s.fourths),
            )
            for s in f.seconds
        ],
        prior=ids(m.played),
        priorGaps=r.gaps(m.played),
        fourths=len(r.fourths),
        plans=ids(fourth_mask),
        passing=[dict(r["roles"]) for r in rows if r["passes"]],
        rows=rows,
    )


def alternative_costs():
    data = evidence()
    trials = [
        ("Domestic", ()),
        ("Two series", tuple(data["repeated"])),
        ("All starts", tuple(data["extras"])),
    ]
    trials += [(name, (name,)) for name in data["extras"]]
    return [dict(name=name, allow=add, **cost(model(add, ()))) for name, add in trials]


def card(m, c):
    row = m.describe(c)
    our = m.h.x.s["scouts"]["F"]
    row["starts"] = {
        role: our["played"][role][value] for role, value in row["mapping"].items()
    }
    row["coFive"] = sum(
        all(
            g["players"][role][:2] == [our["lineup"][role], name]
            for role, name in row["mapping"].items()
        )
        for g in our["games"]
    )
    return row


def study(allow, joins, gwen_last=False):
    m = model(allow, joins, gwen_last)
    original = base_menu()
    proof = one_pair_proof(m)
    first, second, fourth = PROBE
    f, r = clause(m, first, second)
    # A squad can only react to 17 with its pair. Pick one card for all
    # available lasts, including those introduced by the intervention.
    checks = []
    for name, mask in r.fourths:
        answers = m.h.x.outcomes[m.h.blocked(first, second)][name]
        checks.append(
            dict(
                name=name,
                passed=ids(mask),
                original=ids(mask & original),
                prior=ids(mask & m.played),
                routes=list(answers),
            )
        )
    base = whole_book.cached(RULE)
    original_answers = base.h.line(first, second, fourth)["answers"]
    now = m.h.line(first, second, fourth)["answers"]
    challenged = []
    for a in original_answers:
        if not a["works"]:
            continue
        other = next(z for z in now if z["id"] == a["id"])
        challenged.append(
            dict(
                pair=a["pair"],
                works=other["works"],
                resets=a["tools"]["reset"],
                stops=[
                    dict(
                        last=t["last"], tools=t["tools"]["start"], reasons=t["reasons"]
                    )
                    for t in other["trials"]
                    if t["reasons"]
                ],
            )
        )
    return dict(
        allow=allow,
        joins=joins,
        gwenLast=gwen_last,
        evidence=evidence(),
        base=compact(base, original),
        minimum=cost(m),
        proof=proof,
        players={k: s["lineup"] for k, s in m.h.x.s["scouts"].items()},
        priorStarts={
            role: {
                name: [
                    {k: g[k] for k in ("game", "at", "vs", "reference", "patch")}
                    for g in m.h.x.s["scouts"]["F"]["games"]
                    if g["players"][role][:2] == [player, name]
                ]
                for name in sorted({c.assignment["mapping"][role] for c in m.h.cards})
            }
            for role, player in m.h.x.s["scouts"]["F"]["lineup"].items()
        },
        originalGaps=m.obstructions(original),
        forcing=m.obstructions(m.all),
        repair=repairs(m, original),
        checks=checks,
        challenged=challenged,
        oldGaps=r.gaps(original),
        cards=[card(m, c) for c in m.h.cards],
        incoming=len(m.h.legal),
        effects=len(m.incoming),
    )


@lru_cache(maxsize=1)
def summary():
    return alternative_costs()


def api(body):
    if set(body) - {"situation", "kind", "query"}:
        raise ValueError("Unknown travel study option.")
    allow, joins, gwen_last = controls(body.get("situation", {}))
    query = body.get("query", {})
    kind = body.get("kind", "study")
    if (
        not isinstance(query, dict)
        or query.get("variant", RULE) != RULE
        or query.get("id", DEFAULT) != DEFAULT
    ):
        raise ValueError("This audit uses the June study and sequential clearance.")
    if kind == "whole":
        return whole_book.api(query, source=model(allow, joins, gwen_last))
    if kind == "hinge":
        return hinge.api(query, source=model(allow, joins, gwen_last).h)
    if query:
        raise ValueError("Include a draft query only when checking a line or menu.")
    if kind == "summary":
        return summary()
    if kind == "study":
        return study(allow, joins, gwen_last)
    raise ValueError("Choose an analysis in the player history study.")
