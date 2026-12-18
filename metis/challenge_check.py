"""Recompute Challengers grades and simultaneous bounds from the offline ledgers."""

from __future__ import annotations
from collections import Counter, defaultdict
from itertools import combinations
from math import fsum

from .challenge_records import records, games, sensitivity
from .challenge_score import _calls, _reserves, _strongest, require
from .challenge_stats import DRAFT_CONTROLS, PAIR_CONTROLS, report
from .closing_margin import _row, _replication
from .role_transfer import object_sha256


def check_pairs():
    product, result = records()
    seen = defaultdict(set)
    counts = defaultdict(Counter)
    n = 0
    for f, s in zip(product["fixtures"], result["labels"], strict=True):
        require(not s["picksIssue"], "Incomplete picks need the public source check.")
        for c, actual in zip(f["pairs"], s["pairs"], strict=True):
            ident = f["league"], c["team"]
            require(c["team"] == actual["team"], "Club switched.")
            n += 1
            prior = counts[ident]
            pool = sorted(x for x in prior if prior[x] >= 2)
            options = [ab for ab in combinations(pool, 2) if ab not in seen[ident]]
            require(
                object_sha256(options) == c["pool"] and len(options) == c["candidates"],
                "Pair eligibility changed.",
            )
            for e in c["evidence"]:
                require(
                    [prior[a] for a in e["pair"]] == e["picks"],
                    "Historical count changed.",
                )
            pairs = {}
            for g, d in zip(actual["lineups"], f["drafts"], strict=True):
                require(
                    g["ref"] == d["ref"] and len(set(g["five"])) == 5,
                    "A lineup changed.",
                )
                prior.update(g["five"])
                for ab in combinations(sorted(g["five"]), 2):
                    pairs[ab] = g["number"]
            seen[ident].update(pairs)
            for m, choices in c["tips"].items():
                require(all(tuple(ab) in options for ab in choices), "Invalid pair.")
                hit = any(tuple(ab) in pairs for ab in choices)
                require(hit == (m in actual["hits"]), "Wrong pair grade.")
            require(
                [
                    dict(pair=e["pair"], number=pairs[tuple(e["pair"])])
                    for e in c["evidence"]
                    if tuple(e["pair"]) in pairs
                ]
                == actual["played"],
                "The example game does not contain this pair.",
            )
    return n


def check_drafts():
    ranked = 0
    available = set()
    original = []
    _, result = records()
    aligned = {
        g["ref"]: {p["team"]: p["lineups"][i]["five"] for p in s["pairs"]}
        for s in result["labels"]
        for i, g in enumerate(s["drafts"])
    }
    for key, f, d, lbl in games():
        original.append([d["ref"], d["team"], lbl["hits"]])
        if f["draftIssue"]:
            require(
                not lbl["end"] and not lbl["hits"] and "state" not in d,
                "A quarantine received credit.",
            )
            continue
        available.add(key)
        row = d["state"]
        a, b, c = lbl["end"]
        require(
            row["first"] + [a, b] == aligned[d["ref"]][d["first"]]
            and row["second"] + [c] == aligned[d["ref"]][d["team"]],
            "Opening and ending disagree with team lineups.",
        )
        for m, names in row["tips"].items():
            require((c in names) == (m in lbl["hits"]), "Wrong last-pick grade.")
        scores = _row(key)
        order = [name for name, _, _ in scores]
        require(
            order == d["order"]
            and order[:2] == row["tips"]["model"]
            and order[2] == d["reserves"]["model"],
            "Frozen order changed.",
        )
        require(
            (order.index(c) + 1 if c in order else None) == lbl["rank"], "Wrong rank."
        )
        require(
            sorted(scores, key=lambda r: (-r[1], r[0])) == list(scores)
            and all(abs(score - fsum(terms)) < 1e-12 for _, score, terms in scores),
            "Score explanation changed.",
        )
        ranked += len(scores)
    require(available == set(_replication()[1]), "Rank archive changed.")
    review = sensitivity()["primary"]
    require(
        len(original) == len(review["status"])
        and object_sha256(original) == review["alignment"],
        "Different first-pick universe.",
    )
    return len(original), len(available), ranked


def verify():
    product, result = records()
    n = check_pairs()
    drafts, active, ranks = check_drafts()
    stats = report(result["labels"])
    require(stats == result["summary"], "A registered comparison changed.")
    pairs = stats["pairs"]
    closing = stats["drafts"]
    for task, scoring, section, controls in (
        ("pairs", _calls, pairs, PAIR_CONTROLS),
        ("drafts", _reserves, closing, DRAFT_CONTROLS),
    ):
        observed = scoring(
            product["fixtures"], result["labels"], _strongest(section, controls)
        )
        require(observed == result["diagnostics"][task], "Diagnostic mismatch.")
    return dict(
        clubs=n,
        drafts=drafts,
        active=active,
        ranks=ranks,
        draws=stats["draws"],
        pairs=pairs["pooled"]["hits"],
        closing=closing["pooled"]["hits"],
    )


if __name__ == "__main__":
    import json

    print(json.dumps(verify(), indent=2))
