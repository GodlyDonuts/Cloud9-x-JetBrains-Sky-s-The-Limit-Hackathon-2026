"""Find a forcing penultimate ban, then price a change in the wave assignment.

A dedicated suffix enumerator works forward from the first 14 actions. It
retains every valid player assignment and task split. Each S4 must admit an
answer that holds against *all* still available S5s, not one answer per S5.
"""

from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations_with_replacement, product
from pathlib import Path
import argparse
import json

from .catalog import ROLES, TAGS
from .draft import cases, completions, history, holdout_cases, picks, snapshot, validate
from .lab import DEFAULT, context

OTHER = "Other"
VARIANTS = (
    "default",
    "lower_team_gate",
    "sequential",
    "yunara_clear",
    "xin_no_reset",
    "gragas_no_start",
    "viktor_start",
    "player_two",
    "opponent_two",
    "duelist_veto",
    "ambessa_start",
    "jax_start",
    "both_top_starts",
)
BASE = VARIANTS[:4]
# Joint edits used in the interactive challenge only. Do not silently change
# the original 13-way sensitivity study, including the Xin Zhao switch.
COMBINED = {
    "yunara_" + key: key
    for key in ("ambessa_start", "jax_start", "both_top_starts")
}


def settings(key):
    if isinstance(key, str) and key in COMBINED:
        config = settings(COMBINED[key])
        config["sequential"] = False
        config["traits"].update(settings("yunara_clear")["traits"])
        return config
    if key not in VARIANTS:
        raise ValueError("Unknown timing or role assumption.")
    traits = {}
    if key == "yunara_clear":
        traits["Yunara"] = sorted(set(TAGS["Yunara"]) | {"clear"})
    if key == "xin_no_reset":
        traits["Xin Zhao"] = [v for v in TAGS["Xin Zhao"] if v != "reset"]
    if key == "gragas_no_start":
        traits["Gragas"] = [v for v in TAGS["Gragas"] if v != "start"]
    if key in ("ambessa_start", "both_top_starts"):
        traits["Ambessa"] = sorted(set(TAGS["Ambessa"]) | {"start"})
    if key in ("jax_start", "both_top_starts"):
        traits["Jax"] = sorted(set(TAGS["Jax"]) | {"start"})
    if key == "viktor_start":
        traits["Viktor"] = sorted(set(TAGS["Viktor"]) | {"start"})
    return dict(
        minimum=1 if key == "lower_team_gate" else 2,
        opponentMinimum=2 if key == "opponent_two" else 1,
        playerMinimum=2 if key == "player_two" else 1,
        sequential=key not in {"default", "lower_team_gate", "yunara_clear"},
        traits=traits,
    )


def first_seat():
    return cases() + [g for g in holdout_cases() if g["first"] == "Cloud9"]


def freeze(index, key):
    if type(index) is not int or index not in {g["id"] for g in first_seat()}:
        raise ValueError("Choose a recorded first-selection draft.")
    games = snapshot(index)
    games[-1] = games[-1][:14]
    return context(dict(id=index, games=games, **settings(key)))


def credit(names, tags, job):
    return tuple(c for c in names if job in tags[c])


def assignments(mapping, tags, stagger):
    """Do not assume a hero can leave side to help the other four."""
    names = tuple(mapping[r] for r in ROLES)
    if len(credit(names, tags, "start")) >= 2 and credit(names, tags, "zone"):
        yield dict(mode="river", solo=None, holder=None, mover=None)
    for lane in ("Top", "Mid"):
        solo = mapping[lane]
        if "side" not in tags[solo]:
            continue
        others = [c for c in names if c != solo]
        for hold, move in product(
            credit(others, tags, "clear"), credit(others, tags, "move")
        ):
            if hold != move or stagger:
                yield dict(mode="side", solo=solo, holder=hold, mover=move)


@dataclass
class Route:
    pair: tuple
    mode: str
    seats: list
    tags: dict
    denied: int


def plans(ends, state, codes):
    grouped = {}
    tags = state["tags"]
    for pair, seats in sorted(ends.items()):
        for mapping in seats:
            for action in assignments(mapping, tags, state["sequential"]):
                # At fixed mode and pair, identical reset supply is strategically
                # equivalent under this test. Keep every witness for inspection.
                present = [mapping[r] for r in ROLES if mapping[r] != action["solo"]]
                resources = {
                    job: credit(present, tags, job)
                    for job in ("reset", "start", "reach")
                }
                group = (pair, action["mode"], *resources.values())
                if group not in grouped:
                    grouped[group] = Route(
                        pair,
                        action["mode"],
                        [],
                        resources,
                        codes[pair[0]] | codes[pair[1]],
                    )
                grouped[group].seats.append(dict(mapping=mapping, **action))
    return list(grouped.values())


def threats(p, enemy, duel):
    if p.mode == "side":
        lost = []
        if len(p.tags["reset"]) < len(enemy["start"]):
            lost.append("exit")
        if duel and enemy["side"]:
            lost.append("duel")
        return lost
    if len(p.tags["start"]) > len(enemy["reset"]) or len(p.tags["reach"]) > len(
        enemy["anchor"]
    ):
        return []
    return ["river"]


class MissingPool(ValueError):
    pass


class Study:
    def __init__(self, index=DEFAULT, key="default", *, extra_tops=(), joins=(), last_only=()):
        self.key = key
        self.s = s = freeze(index, key)
        self.prefix = s["games"][-1]
        if len(self.prefix) != 14:
            raise ValueError("Use the first 14 turns.")
        self.locked = set(s["locked"]).union(self.prefix)
        # Exploratory interventions are separate from the registered
        # variants. Never count a staff permission as an observed start.
        if extra_tops:
            from .patches import roster

            free = roster(s["patch"]) - self.locked
            if set(extra_tops) - free:
                raise ValueError("Extra top must be on the patch and free at turn 14.")
            pools = s["pools"]["S"]
            pools["Top"] = sorted(set(pools["Top"]).union(extra_tops))
        self.own = picks(self.prefix, "F")
        self.opponent = picks(self.prefix, "S")
        self.us = completions(self.own, s["pools"]["F"], self.locked)
        self.them = completions(self.opponent, s["pools"]["S"], self.locked)
        if not self.us or not self.them:
            raise MissingPool(
                "Missing a role-complete finish for "
                + (
                    "both teams"
                    if not self.us and not self.them
                    else "Cloud9"
                    if not self.us
                    else s["scouts"]["S"]["team"]
                )
                + "."
            )
        self.names = sorted(set().union(*self.us, *self.them))
        # Prefer concrete examples seen on this patch before the cutoff.
        # A patch opener can use older evidence, never a future addition.
        seen = history(s["before"])
        current = {c for g in seen if g["patch"] == s["patch"] for c in g["actions"]}
        earlier = {c for g in seen for c in g["actions"]}
        self.neutral = sorted(
            earlier - self.locked - set(self.names), key=lambda c: (c not in current, c)
        )
        if len(self.neutral) < 2:
            raise ValueError(
                "The combined neutral class needs two distinct representatives."
            )
        self.codes = {c: 1 << j for j, c in enumerate(self.names)}
        self.codes[OTHER] = 0
        self.menu = plans(self.us, s, self.codes)
        self.enemy = {}
        self.partners = defaultdict(int)
        for a, b in sorted(self.them):
            group = self.opponent + [a, b]
            resources = {
                k: credit(group, s["tags"], k)
                for k in ("start", "reset", "anchor", "side")
            }
            if "Wukong" in (a, b) and joins:
                # An extra engage before the exit, conditional on the
                # Wukong pairing. Never edit the global champion tags.
                resources["start"] = tuple(
                    dict.fromkeys(
                        [*resources["start"], *(c for c in (a, b) if c in joins)]
                    )
                )
            self.enemy[a, b] = self.enemy[b, a] = resources
            self.partners[a] |= self.codes[b]
            self.partners[b] |= self.codes[a]
        # Last-only permissions rule out revealing a champion at 17 but
        # leave it in every possible final reply at 20.
        if set(last_only) - set(extra_tops):
            raise ValueError("Only a newly admitted top can be held until last.")
        self.fourths = sorted(set(self.partners) - set(last_only))
        self.routes = {}
        # A single failing S5 invalidates a line. Keep excluded and failed
        # endings separate so that deleting the last response never passes.
        for fourth in self.fourths:
            entries = []
            for i, p in enumerate(self.menu):
                if fourth in p.pair:
                    continue
                available = self.partners[fourth] & ~p.denied
                if not available:
                    continue
                bad = sum(
                    self.codes[c]
                    for c in self.decode(available)
                    if threats(p, self.enemy[fourth, c], key == "duelist_veto")
                )
                entries.append((i, p.denied, available, bad))
            self.routes[fourth] = tuple(entries)
        self.outcomes = {}
        self.matrix = {c: {} for c in self.codes}
        for a, b in combinations_with_replacement(self.codes, 2):
            if a == b and a != OTHER:
                continue
            blocked = self.codes[a] | self.codes[b]
            complete = self.decide(blocked)
            if not complete:
                continue
            self.outcomes[blocked] = complete
            failures = frozenset(c for c, answers in complete.items() if not answers)
            self.matrix[a][b] = self.matrix[b][a] = failures
        self.matrix = {a: row for a, row in self.matrix.items() if row}
        self.safe = {
            a: sorted(c for c, v in row.items() if not v)
            for a, row in self.matrix.items()
        }
        self.breaks = sorted(a for a, row in self.safe.items() if not row)

    def decode(self, bits):
        while bits:
            first = bits & -bits
            yield self.names[first.bit_length() - 1]
            bits ^= first

    def decide(self, blocked):
        result = {}
        for fourth in self.fourths:
            if blocked & self.codes[fourth] or not self.partners[fourth] & ~blocked:
                continue
            result[fourth] = tuple(
                i
                for i, denied, lasts, bad in self.routes[fourth]
                if not (denied & blocked or bad & ~blocked) and lasts & ~blocked
            )
        return result

    def summary(self):
        return dict(
            key=self.key,
            own=len(self.us),
            enemy=len(self.them),
            legal=len(self.matrix),
            routes=len({(p.mode, p.pair) for p in self.menu}),
            assignments=sum(len(p.seats) for p in self.menu),
            breaks=self.breaks,
            force=not self.breaks,
            choices=[
                dict(name=k, count=len(v), total=len(self.matrix[k]), safe=v)
                for k, v in self.safe.items()
            ],
        )

    def preference(self, i):
        p = self.menu[i]
        s = self.s["scouts"]["F"]
        return (
            -min(s["played"][role][c] for role, c in p.seats[0]["mapping"].items()),
            -sum(s["counts"][c] for c in p.pair),
            p.pair,
            p.mode,
            i,
        )

    def explain(self, first, second, fourth):
        if first not in self.matrix or second not in self.matrix[first]:
            raise ValueError("Choose two distinct available bans.")
        blocked = self.codes[first] | self.codes[second]
        if fourth not in self.outcomes[blocked]:
            raise ValueError("Choose a fourth pick with an available partner.")
        bans = [
            self.neutral[i] if c == OTHER else c for i, c in enumerate((first, second))
        ]
        denied = []
        for i, p in enumerate(self.menu):
            removed = next((c for c in bans + [fourth] if c in p.pair), None)
            if removed:
                denied.append(dict(id=i, mode=p.mode, pair=p.pair, by=removed))
        answers = []
        s = self.s["scouts"]["F"]
        for i, disallowed, lasts, bad in self.routes[fourth]:
            if disallowed & blocked:
                continue
            p = self.menu[i]
            allowed = list(self.decode(lasts & ~blocked))
            if not allowed:
                denied.append(dict(id=i, mode=p.mode, pair=p.pair, by=None))
                continue
            trials = []
            for c in allowed:
                needed = self.enemy[fourth, c]
                reasons = threats(p, needed, self.key == "duelist_veto")
                witness = self.prefix + bans + [fourth, *p.pair, c]
                validate(self.s["games"][:-1] + [witness])
                trials.append(
                    dict(
                        last=c,
                        reasons=reasons,
                        tools=needed,
                        enemy=self.them[tuple(sorted((fourth, c)))][0],
                    )
                )
            trials.sort(
                key=lambda r: (
                    not r["reasons"],
                    -len(r["tools"]["start"]),
                    -len(r["tools"]["side"]),
                    -self.s["scouts"]["S"]["counts"][r["last"]],
                    r["last"],
                )
            )
            observed = [
                dict(vs=g["vs"], at=g["at"], game=g["game"])
                for g in s["games"]
                if set(p.pair).issubset(g["picks"])
            ]
            answers.append(
                dict(
                    id=i,
                    pair=p.pair,
                    mode=p.mode,
                    tools=p.tags,
                    assignments=p.seats,
                    starts={
                        r: s["played"][r][c] for r, c in p.seats[0]["mapping"].items()
                    },
                    past=observed,
                    works=not bool(bad & ~blocked),
                    trials=trials,
                )
            )
        answers.sort(key=lambda r: (not r["works"], self.preference(r["id"])))
        return dict(denied=denied, answers=answers, concrete=bans)

    def response(self, first, second):
        if first not in self.matrix or second not in self.matrix[first]:
            raise ValueError("Choose a legal pair of last bans.")
        rows = self.outcomes[self.codes[first] | self.codes[second]]
        return [
            dict(
                name=c,
                answers=len({(self.menu[i].mode, self.menu[i].pair) for i in row}),
                modes=sorted({self.menu[i].mode for i in row}),
                required=sorted(
                    set.intersection(*(set(self.menu[i].pair) for i in row))
                )
                if row
                else [],
                history=self.s["scouts"]["S"]["counts"][c],
            )
            for c, row in rows.items()
        ]

    def next_bans(self, first):
        if first not in self.matrix:
            raise ValueError("Select a modeled opponent ban.")
        return [
            dict(
                name=k,
                failures=sorted(failed),
                fourths=len(self.outcomes[self.codes[first] | self.codes[k]]),
            )
            for k, failed in self.matrix[first].items()
        ]


@lru_cache(maxsize=12)
def load(index, key):
    return Study(index, key)


def roles(s, seat, name):
    team = s["scouts"][seat]
    return [
        dict(
            role=r,
            player=team["lineup"][r],
            starts=team["played"][r][name],
            games=[
                dict(
                    at=g["at"],
                    vs=g["vs"],
                    game=g["game"],
                    order=g["picks"].index(name) + 1,
                )
                for g in team["games"]
                if g.get("players", {}).get(r, ())[:2] == [team["lineup"][r], name]
            ],
        )
        for r in ROLES
        if name in s["pools"][seat][r]
    ]


def api(body):
    index = body.get("id", DEFAULT)
    key = body.get("variant", "default")
    if type(index) is not int or key not in (*VARIANTS, *COMBINED):
        raise ValueError("Choose a replay and a timing assumption.")
    x = load(index, key)
    first, second, fourth = (body.get(k) for k in ("first", "second", "fourth"))
    if any(v is not None and not isinstance(v, str) for v in (first, second, fourth)):
        raise ValueError("Choose ban and pick names from this study.")
    if (fourth is not None and second is None) or (
        second is not None and first is None
    ):
        raise ValueError("Set the earlier turns before choosing the next one.")
    data = dict(
        **x.summary(),
        id=index,
        cutoff=x.s["before"],
        us=x.own,
        them=x.opponent,
        prefix=x.prefix,
        inventory=[
            dict(id=i, mode=p.mode, pair=p.pair, assignments=p.seats)
            for i, p in enumerate(x.menu)
        ],
        witnesses=x.neutral[:2],
        players={k: s["lineup"] for k, s in x.s["scouts"].items()},
        history={
            name: {seat: roles(x.s, seat, name) for seat in "FS"}
            for name in x.names + [c for c in x.own + x.opponent if c not in x.names]
        },
        locked=x.s["locked"],
        side=x.s["side"],
        patch=x.s["patch"],
        opponent=x.s["scouts"]["S"]["team"],
    )
    if first is not None:
        data.update(final=x.next_bans(first))
    if second is not None:
        data["replies"] = x.response(first, second)
    if fourth is not None:
        data["line"] = x.explain(first, second, fourth)
    return data


@lru_cache(maxsize=1)
def population():
    rows = []
    for case in sorted(first_seat(), key=lambda x: x["id"]):
        row = dict(
            id=case["id"],
            opponent=case["opponent"],
            date=case["at"][:10],
            game=case["game"],
            series=case["series"],
        )
        for key in BASE:
            try:
                x = Study(case["id"], key)
                row[key] = dict(
                    force=not x.breaks,
                    failures=len(x.breaks),
                    ours=len(x.us),
                    theirs=len(x.them),
                )
            except MissingPool as ex:
                row[key] = dict(reason=str(ex))
        rows.append(row)
    totals = {}
    for key in BASE:
        ok = [r for r in rows if r[key].get("force")]
        totals[key] = dict(
            answered=len(ok),
            series=len({r["series"] for r in ok}),
            unsolved=sum("reason" in r[key] for r in rows),
            changed=sum(r[key].get("force") != r["default"].get("force") for r in rows),
        )
    return dict(total=len(rows), totals=totals, rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = json.dumps(population(), separators=(",", ":"), ensure_ascii=False) + "\n"
    if args.output:
        args.output.write_text(result, encoding="utf-8")
    else:
        print(result, end="")
