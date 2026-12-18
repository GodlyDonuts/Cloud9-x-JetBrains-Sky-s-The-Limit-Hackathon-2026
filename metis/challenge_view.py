"""Adapt the separate replication record to the same turn-by-turn replay."""

from functools import lru_cache

from .challenge_records import games, records, sensitivity
from .challenge_score import reserve_slot


@lru_cache(maxsize=1)
def clubs():
    return {
        d[who]: d["state"]["teams"][i]
        for _, _, d, _ in games()
        if "state" in d
        for i, who in enumerate(("first", "team"))
    }


def _region(stats):
    return dict(
        n=stats["n"],
        **{m: dict(hit=n) for m, n in stats["hits"].items()},
    )


@lru_cache(maxsize=1)
def replication():
    _, result = records()
    scored = result["summary"]
    grade = scored["drafts"]
    audit = sensitivity()
    names = clubs()
    lines, board = {}, []
    for flag, (key, f, d, label) in zip(
        audit["primary"]["status"], games(), strict=True
    ):
        public = dict(
            series=f["ref"], league=f["league"], day=f["cutoff"][:10], game=d["number"]
        )
        eligible = "state" in d
        slot = reserve_slot(d, label, "model")
        board.append(
            dict(
                **public,
                key=key if eligible else None,
                ref=d["ref"],
                opponent=names[d["team"]],
                hits=label["hits"],
                baseline="comfort",
                issue=f["draftIssue"],
                seat=flag,
                added=slot["added"],
                denied=slot["denied"],
            )
        )
        if eligible:
            state = d["state"]
            lines[key] = dict(
                **public,
                key=key,
                teams=state["teams"],
                row=state,
                end=label["end"],
                local=[],
                history=d["history"],
                redFirst=d["redFirst"],
                seat=flag,
            )
    visit = [
        {k: r[k] for k in ("key", "teams", "game", "league", "day", "series")}
        for r in lines.values()
    ]
    s = dict(
        pooled=_region(grade["pooled"]),
        leagues={
            name: dict(_region(data), series=scored["series"][name])
            for name, data in grade["leagues"].items()
        },
        later=_region(grade["later"]),
        draws=scored["draws"],
        passes=grade["passes"],
        comparisons={
            key: {
                **{k: v for k, v in c.items() if k != "leaveOneTeamOut"},
                "excluded": names[c["excluded"]],
            }
            for key, c in grade["comparisons"].items()
        },
    )
    s["pooled"]["quarantined"] = len(board) - len(lines)
    details = dict(
        ledger=board,
        summary=s,
        baseline="comfort",
        cost=result["diagnostics"]["drafts"]["cost"],
        quality=result["diagnostics"]["quality"],
        split=grade["firstSelection"],
        sensitivity={k: w["counts"]["pooled"] for k, w in audit.items()},
        pairs=dict(**scored["pairs"]["pooled"], **illustrations()),
    )
    return lines, visit, details


def illustrations():
    product, result = records()
    diagnostic = result["diagnostics"]["pairs"]
    names = clubs()
    keys = {d["ref"]: k for k, f, d, _ in games() if not f["draftIssue"]}
    examples = {}
    for name, locator in diagnostic["examples"].items():
        if not locator:
            continue
        i = next(
            i for i, f in enumerate(product["fixtures"]) if f["ref"] == locator["ref"]
        )
        f = product["fixtures"][i]
        j = next(j for j, c in enumerate(f["pairs"]) if c["team"] == locator["team"])
        c = f["pairs"][j]
        score = result["labels"][i]["pairs"][j]
        method = "model" if name == "alone" else diagnostic["best"]
        shown = next(r for r in score["played"] if r["pair"] in c["tips"][method])
        evidence = next(e for e in c["evidence"] if e["pair"] == shown["pair"])
        g = score["lineups"][shown["number"] - 1]
        examples[name] = dict(
            team=names[c["team"]],
            vs=names[c["vs"]],
            league=f["league"],
            day=f["cutoff"][:10],
            number=shown["number"],
            evidence=evidence,
            tips=c["tips"],
            hits=score["hits"],
            line=g["five"],
            ref=g["ref"],
            key=keys.get(g["ref"]),
            starts=c["starts"],
            pool=c["candidates"],
        )
    return dict(
        examples=examples, blank=diagnostic["blank"], spots=diagnostic["spots"]["model"]
    )
