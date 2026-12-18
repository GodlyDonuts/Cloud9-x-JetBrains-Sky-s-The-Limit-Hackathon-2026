"""A replay response never sends the next pick until the coach advances."""

from __future__ import annotations

from functools import lru_cache
import json

from .closing_trial import DATA, METHODS, score_rows
from .lab import DEFAULT
from .role_transfer import object_sha256

DEFAULT_KEY = f"c{DEFAULT - 1}"
FORECAST = "2d2fd27c3e780d426973581a274a8fc987321efdfedc7d8bb755a3f16fbdafbc"
REVEAL = "3d6b8849eb93a91899279c4a78065bde67c426ad81a7aa5626dcc9629fc2e5f3"
CLOUD9 = "7092c5895bea24130b95b400221fc10624111de6144bf44371083fdb45252c93"
# English LCS full series. Visible broadcast states, not pick timestamps.
FILM = {1: (310, 320, 350), 2: (2660, 2690, 2710), 3: (4670, 4690, 4720)}


@lru_cache(maxsize=1)
def tables():
    forecast = json.loads((DATA / "closing-forecasts.json").read_bytes())
    reveal = json.loads((DATA / "closing-results.json").read_bytes())
    if (
        object_sha256(forecast) != FORECAST
        or object_sha256(reveal) != REVEAL
        or reveal["forecasts"] != FORECAST
    ):
        raise ValueError(
            "The forecast and reveal ledgers do not match the fitted study."
        )
    archive = json.loads((DATA / "closing-lcs.json").read_bytes())
    if object_sha256(archive) != CLOUD9:
        raise ValueError("Local Cloud9 replays have changed.")
    lines = {}
    for r in archive["rows"]:
        key = f"c{r['id']}"
        row = {**r["forecast"]["row"], "patch": r["patch"], "ref": key}
        end = [*r["between"], r["answer"]]
        lines[key] = dict(
            key=key,
            series=r["series"],
            day=r["at"][:10],
            league="LCS",
            game=r["game"],
            teams=row["teams"],
            row=row,
            end=end,
            local=r["forecast"]["closing"],
            history=r["forecast"]["history"],
        )
    trial = {}
    for i, (r, result) in enumerate(zip(forecast["rows"], reveal["labels"])):
        key = f"t{i}"
        trial[r["ref"]] = key
        lines[key] = dict(
            key=key,
            series=r["series"],
            day=r["cutoff"][:10],
            league=r["league"],
            game=r["game"],
            teams=r["teams"],
            row=r,
            end=result["end"],
            local=[],
            history=None,
        )
    board = []
    for r in score_rows(forecast, reveal["labels"]):
        board.append(
            dict(
                key=trial.get(r["ref"]),
                series=r["series"],
                ref=r["ref"],
                day=r["cutoff"][:10],
                opponent=r["opponent"],
                league=r["league"],
                game=r["game"],
                hits=[k for k in METHODS if r[k]["hit"]],
            )
        )
    visit = [
        {k: r[k] for k in ("key", "teams", "game", "league", "day", "series")}
        for r in lines.values()
    ]
    return (
        lines,
        visit,
        dict(
            ledger=board,
            summary=reveal["summary"],
            c9={k: archive[k] for k in ("opponents", "ourselves", "all")},
        ),
    )


def api(query):
    mode = query.get("mode", "draft")
    if mode == "comparison":
        from .closing_margin import contrast, ranked

        if set(query) != {"mode", "key", "a", "b"}:
            raise ValueError("Choose two champions.")
        a, b, key = query["a"], query["b"], query["key"]
        if not all(isinstance(v, str) for v in (a, b, key)) or a == b:
            raise ValueError("Choose two different champions.")
        return dict(**contrast(key, a, b), order=ranked(key))
    if set(query) - {"mode", "key", "stage"}:
        raise ValueError("Unsupported replay option.")
    lines, visit, results = tables()
    from .challenge_view import replication

    if mode in ("ledger", "menu", "retest") and set(query) != {"mode"}:
        raise ValueError("Select either the archive or a single replay.")
    if mode == "ledger":
        return results
    if mode == "retest":
        return dict(**replication()[2], c9=results["c9"])
    if mode == "menu":
        return dict(cases=visit + replication()[1])
    key = query.get("key", DEFAULT_KEY)
    stage = query.get("stage", 0)
    if type(key) is str and key.startswith("r"):
        lines, visit, results = replication()
    if (
        mode not in ("draft", "call")
        or (mode == "call" and stage != 0)
        or type(key) is not str
        or key not in lines
        or type(stage) is not int
        or not 0 <= stage <= 2
    ):
        raise ValueError("Choose an available replay and one of its three stops.")
    record = lines[key]
    row = record["row"]
    if mode == "call":
        from .closing_margin import options

        return dict(
            **{
                k: record[k]
                for k in ("key", "series", "day", "league", "game", "teams")
            },
            stage=0,
            options=options(key),
            row={
                k: row[k]
                for k in ("patch", "first", "second", "bans", "locked", "cutoff")
            },
        )
    next_key = next(
        (
            v["key"]
            for v in visit
            if v["series"] == record["series"]
            and v["league"] == record["league"]
            and v["game"] == record["game"] + 1
        ),
        None,
    )
    result = {k: v for k, v in record.items() if k not in ("end", "row")}
    result.update(
        stage=stage,
        next=next_key if stage == 2 else None,
        featured=key == f"c{DEFAULT}",
        published=results["summary"]["pooled"]["n"],
        row={k: v for k, v in row.items() if k not in ("transfer", "pool")},
    )
    if key.startswith("c"):
        from .closing_veto import local_gate_review, review

        result["roleCheck"] = review(int(key[1:]))
        if stage == 2:
            side = "cloud9Opponents" if row["teams"][0] == "Cloud9" else "cloud9Closing"
            result["vetoStudy"] = local_gate_review()[side]
    if record["league"] == "LCS" and record["series"] == lines[DEFAULT_KEY]["series"]:
        t = FILM[record["game"]][stage]
        result["film"] = f"https://www.youtube.com/watch?v=tTy1WugTz4Y&t={t}s"
    if stage >= 1:
        result["between"] = record["end"][:2]
    if stage == 2:
        from .closing_margin import ranked

        if key.startswith("r"):
            result["public"] = record["row"]["ref"]
        result["answer"] = record["end"][-1]
        order = ranked(key)
        result["rank"] = (
            order.index(result["answer"]) + 1 if result["answer"] in order else None
        )
    return result
