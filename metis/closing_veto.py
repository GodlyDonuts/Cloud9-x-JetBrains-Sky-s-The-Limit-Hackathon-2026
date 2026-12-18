"""Exploratory replay of a two-name hedge and the local public-evidence gate."""

import json
from collections import Counter
from functools import lru_cache
from itertools import combinations

from .closing_margin import ranked
from .closing_trial import DATA
from .draft import REPLAYS, assignments, picks, snapshot
from .lab import context
from .players import played_pool


def hedge(tips):
    """Lead with recent role popularity and use the other slot for team comfort."""
    return list(dict.fromkeys([*tips["role"][:1], *tips["comfort"], *tips["role"]]))[:2]


def _read(filename):
    return json.loads((DATA / filename).read_bytes())


def _tally(rows, attempts):
    hits = Counter(model=0, role=0, comfort=0, hedge=0, modelOnly=0, hedgeOnly=0)
    for tips, answer in rows:
        model_hit = answer in tips["model"]
        hedge_hit = answer in hedge(tips)
        hits["model"] += model_hit
        hits["role"] += answer in tips["role"]
        hits["comfort"] += answer in tips["comfort"]
        hits["hedge"] += hedge_hit
        hits["modelOnly"] += model_hit and not hedge_hit
        hits["hedgeOnly"] += hedge_hit and not model_hit
    return dict(n=attempts, **hits)


def _lcs_groups():
    rows = _read("closing-lcs.json")["rows"]
    return dict(
        cloud9Opponents=[row for row in rows if row["first"] == "Cloud9"],
        cloud9Closing=[row for row in rows if row["second"] == "Cloud9"],
        cloud9All=rows,
    )


def review_hedges():
    """Score frozen two-name lists and the same-budget hedge on the observed paths."""
    trial = _read("closing-forecasts.json")
    trial_answers = {
        label["ref"]: label["end"][-1]
        for label in _read("closing-results.json")["labels"]
    }
    trial_rows = [(r["tips"], trial_answers[r["ref"]]) for r in trial["rows"]]
    forecasts = _read("challenge-forecasts.json")["fixtures"]
    answers = {
        row["ref"]: row["end"][-1]
        for label in _read("challenge-results.json")["labels"]
        for row in label["drafts"]
        if row["end"]
    }
    replication = [draft for fixture in forecasts for draft in fixture["drafts"]]
    replication_rows = [
        (draft["state"]["tips"], answers[draft["ref"]])
        for draft in replication
        if "state" in draft
    ]
    groups = {
        key: _tally(((r["tips"], r["answer"]) for r in rows), len(rows))
        for key, rows in _lcs_groups().items()
    }
    return dict(
        trial2025=_tally(trial_rows, len(trial_rows) + len(trial["quarantine"])),
        replication2026=_tally(replication_rows, len(replication)),
        **groups,
    )


def _opening(replay_id):
    if (
        type(replay_id) is not int
        or not 0 <= replay_id < len(REPLAYS)
        or "Cloud9" not in (REPLAYS[replay_id]["first"], REPLAYS[replay_id]["second"])
    ):
        raise ValueError("Choose a Cloud9 replay.")
    games = snapshot(replay_id)
    games[-1] = REPLAYS[replay_id]["actions"][:17]
    state = context(dict(id=replay_id, games=games))
    bench = "S" if state["first"] == "Cloud9" else "F"
    return tuple(picks(games[-1], "S")), state["pools"][bench], state["scouts"][bench]


def _assignable(picks, pools):
    return next(assignments(picks, pools), None) is not None


def _obstruction(picks, pools):
    for size in range(2, len(picks) + 1):
        for group in combinations(picks, size):
            roles = [role for role in pools if any(c in pools[role] for c in group)]
            if len(roles) < size:
                return list(group), roles
    raise ValueError("An unassignable group must have a role conflict.")


def reasons(visible, names, pools):
    def roles_for(name):
        return [role for role in pools if name in pools[role]]

    missing = [c for c in visible if not roles_for(c)]
    if missing:
        return [
            dict(
                name=name,
                reason="visible-pick-unsupported",
                champions=missing,
                roles=[],
            )
            for name in names
        ]
    if not _assignable(visible, pools):
        champions, roles = _obstruction(visible, pools)
        return [
            dict(
                name=name,
                reason="visible-role-collision",
                champions=champions,
                roles=roles,
            )
            for name in names
        ]

    result = []
    for name in names:
        roles = roles_for(name)
        reason = "candidate-unsupported"
        champions = [name]
        if roles:
            five = (*visible, name)
            placements = {
                role
                for row in assignments(five, pools)
                for role, champion in row.items()
                if champion == name
            }
            if placements:
                reason = "supported"
                roles = [role for role in roles if role in placements]
            else:
                reason = "role-collision"
                champions, roles = _obstruction(five, pools)
        result.append(dict(name=name, reason=reason, champions=champions, roles=roles))
    return result


def _lists(visible, order, pools):
    """Run both filters on the same ordering, before picks 18 and 19."""
    alone = [
        name for name in order if any(name in players for players in pools.values())
    ]
    accepted = (
        [name for name in alone if _assignable((*visible, name), pools)]
        if _assignable(visible, pools)
        else []
    )
    return dict(model=order[:2], complete=accepted[:2], individual=alone[:2])


@lru_cache(maxsize=128)
def review(replay_id):
    """Turn 17 only. No substitutions after the intervening two picks."""
    visible, pools, scout = _opening(replay_id)
    order = ranked(f"c{replay_id}")
    lists = _lists(visible, order, pools)
    return dict(
        reasons=reasons(visible, lists["model"], pools),
        gaps=[
            dict(
                name=champion,
                team=scout["counts"][champion],
                player=sum(pool[champion] for pool in scout["played"].values()),
            )
            for champion in visible
            if not any(champion in pool for pool in pools.values())
        ],
        lists=lists,
        ranks={
            name: order.index(name) + 1 for names in lists.values() for name in names
        },
    )


def _score(rows):
    counts = Counter()
    changes = []
    for row in rows:
        study = review(row["id"])
        lists = study["lists"]
        if (
            lists["model"] != row["tips"]["model"]
            or [v["reason"] == "supported" for v in study["reasons"]] != row["seen"]
        ):
            raise ValueError(
                "The reconstructed checks differ from the turn-17 archive."
            )
        answer = row["answer"]
        original = answer in lists["model"]
        for name, pair in lists.items():
            hit = answer in pair
            counts[name] += hit
            counts[name + "Boards"] += bool(pair)
            counts[name + "Full"] += len(pair) == 2
            counts[name + "Lost"] += original and not hit
            counts[name + "Added"] += hit and not original
        counts["supportedSlots"] += sum(row["seen"])
        counts.update(r["reason"] for r in study["reasons"])
        if original != (answer in lists["complete"]):
            changes.append(
                dict(
                    key=f"c{row['id']}",
                    day=row["at"][:10],
                    team=row["second"] if row["first"] == "Cloud9" else row["first"],
                    game=row["game"],
                    gain=not original,
                )
            )
    return dict(n=len(rows), **counts, changes=changes)


@lru_cache(maxsize=1)
def local_gate_review():
    """Compare a complete-five veto with a fifth-name-only veto."""
    return {key: _score(rows) for key, rows in _lcs_groups().items()}


def sensitivity():
    """Recut the team threshold after the fourth pick without adding a role start."""
    rows = _lcs_groups()["cloud9Opponents"]
    result = Counter()
    for row in rows:
        visible, _, scout = _opening(row["id"])
        order = ranked(f"c{row['id']}")
        for key, depth in (("visibleFour", 2), ("onePick", 1)):
            pools = played_pool(scout, visible, depth, 1, None)
            pair = _lists(visible, order, pools)["complete"]
            before, after = row["answer"] in order[:2], row["answer"] in pair
            result[key] += after
            result[key + "Boards"] += bool(pair)
            result[key + "Lost"] += before and not after
            result[key + "Added"] += after and not before
    return dict(n=len(rows), **result)


def main():
    print(
        json.dumps(
            dict(
                hedges=review_hedges(),
                localGate=local_gate_review(),
                sensitivity=sensitivity(),
            ),
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
