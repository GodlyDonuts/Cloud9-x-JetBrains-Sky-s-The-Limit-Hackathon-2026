"""One visible fourth pick, two last picks. No later match enters this search.

Count a Cloud9 plan only if it works before the last pick across every hidden
Liquid permission consistent with the fourth. Certify Liquid's stronger claim
inside one fixed permission, choosing a last ONLY from the visible C9 pair.
"""

from collections import defaultdict
from functools import lru_cache
from itertools import permutations

from .catalog import ROLES
from .draft import completions, validate
from .opposing_grant import Audit, FIRST, RULE
from .reciprocal import QIYANA, expanded
from .wave import plans, threats
from .whole_book import hitting_sets, ids

BANS = ("Gragas", "K'Sante")
# Intervene on one side and one credit at a time.
WITHDRAW = {
    "none": (),
    "jax": ("S", "Jax", "start"),
    "maokai": ("S", "Maokai", "reset"),
    "neeko": ("S", "Neeko", "start"),
    "wall": ("F", "Qiyana", "zone"),
    "engage": ("F", "Qiyana", "start"),
    "xin": ("F", "Xin Zhao", "reset"),
}


def minimum_counters(lasts, failures):
    """A seat or route is private. One last must defeat ALL plans of a pair."""
    names = sorted(lasts)
    clauses = []
    for allowed, loss_lists in failures:
        common = set(allowed).intersection(*loss_lists)
        if not common:
            return []
        clauses.append(sum(1 << names.index(x) for x in common))
    if not clauses:
        return []
    masks = hitting_sets(clauses)
    size = min(m.bit_count() for m in masks)
    return [[names[i] for i in ids(m)] for m in masks if m.bit_count() == size]


class Position:
    def __init__(self, ban=BANS[0], veto="none"):
        if ban not in BANS or veto not in WITHDRAW:
            raise ValueError("Choose one of the two last bans and a known credit.")
        tweak = WITHDRAW[veto]
        self.veto = veto
        self.ban = ban
        self.audit = a = Audit(
            RULE,
            second=ban,
            enemy_withdraw=(tweak[1:],) if tweak and tweak[0] == "S" else (),
        )
        state = a.state
        if tweak and tweak[0] == "F":
            _, name, job = tweak
            if job not in state["tags"][name]:
                raise ValueError("Missing Cloud9 credit")
            tags = {**state["tags"], name: [t for t in state["tags"][name] if t != job]}
            state = {**state, "tags": tags}

        self.own = completions(a.c9, expanded(state["pools"]["F"], (QIYANA,)), a.cut)
        self.routes = plans(self.own, state, dict.fromkeys(a.free, 0))
        # Union by fourth does not permit jointly adding two unobserved roles.
        # Retain the menu per world to catch empty or impossible replies.
        self.grants = [p for p in a.eligible if a.evidence(p)["leagueStarts"]]
        self.partners = defaultdict(lambda: defaultdict(set))
        self.assignments = defaultdict(set)
        self.ends = set()
        for grant in [None, *self.grants]:
            for pair, seats in a.ends(grant).items():
                for seat in seats:
                    self.ends.add((seat["Top"], seat["Jungle"]))
                    for fourth, last in permutations(pair):
                        self.partners[fourth][grant].add(last)
                        self.assignments[fourth, last].add(
                            (seat["Top"], seat["Jungle"])
                        )
        self.worlds = {
            f: sorted(set().union(*by_world.values()))
            for f, by_world in self.partners.items()
        }
        self.tools = {
            f: {last: a.enemy(tuple(sorted((f, last)))) for last in lasts}
            for f, lasts in self.worlds.items()
        }
        self.cover = {}
        self.losses = {}
        for fourth, menu in self.tools.items():
            holding = []
            for i, route in enumerate(self.routes):
                if fourth in route.pair:
                    continue
                lost = [
                    last
                    for last, opp in menu.items()
                    if last not in route.pair and threats(route, opp, False)
                ]
                self.losses[fourth, i] = lost
                if not lost and all(
                    not possible.issubset(route.pair)
                    for possible in self.partners[fourth].values()
                ):
                    holding.append(i)
            self.cover[fourth] = holding

    def fixed(self, partner):
        pair = tuple(sorted(("Qiyana", partner)))
        return next(
            (
                i
                for i, r in enumerate(self.routes)
                if r.pair == pair and r.mode == "river"
            ),
            None,
        )

    def advance_notice(self, fourth):
        """A diagnostic oracle. Keep every name the oracle says is possible.

        A yes fixes that last pick in advance, a no reserves every other
        name. A Cloud9 plan may not take one of the declared names itself.
        This stricter test measures information alone, without denial.
        """
        names = self.worlds[fourth]
        choices = {
            n: sum(
                1 << i
                for i, route in enumerate(self.routes)
                if fourth not in route.pair
                and n not in route.pair
                and n not in self.losses[fourth, i]
            )
            for n in names
        }

        def common(subset):
            if not subset:
                return []
            mask = (1 << len(self.routes)) - 1
            for n in subset:
                mask &= choices[n]
            return ids(mask)

        early = {
            n: dict(yes=ids(k), no=common(choices.keys() - {n}))
            for n, k in choices.items()
        }
        distinct = hitting_sets(k for k in choices.values() if k)
        best = min(distinct, key=lambda m: (m.bit_count(), ids(m)), default=0)
        return dict(
            answers=early,
            unanswerable=[n for n, v in choices.items() if not v],
            questions=[n for n, v in early.items() if v["yes"] and v["no"]],
            same=common(names),
            minimumMenu=ids(best),
        )

    def detail(self, fourth):
        if fourth not in self.partners:
            raise ValueError("Choose a supported fourth pick.")
        a = self.audit
        rows = {p: [] for p in self.own if fourth not in p}
        seats = []
        for i, r in enumerate(self.routes):
            if fourth in r.pair:
                continue
            lost = self.losses[fourth, i]
            rows[r.pair].append(lost)
            seats.append(
                dict(
                    id=i,
                    mode=r.mode,
                    pair=r.pair,
                    tools=r.tags,
                    assignment=r.seats[0],
                    lost=lost,
                    holds=i in self.cover[fourth],
                )
            )
        # Include route-less complete pairs. These cannot play the two plans, but
        # Liquid still needs an unblocked legal pick against every such pair.
        certificates = []
        seen = set()
        for grant, world in self.partners[fourth].items():
            key = tuple(sorted(world))
            if key in seen:
                continue
            seen.add(key)
            witnesses = minimum_counters(
                world, [(world.difference(p), losses) for p, losses in rows.items()]
            )
            if witnesses:
                certificates.append(dict(grant=grant, available=key, proofs=witnesses))
        certificates.sort(key=lambda c: len(c["proofs"][0]))
        for pair in rows:
            for last in self.worlds[fourth]:
                if last not in pair:
                    validate(
                        a.state["games"][:-1]
                        + [a.prefix + [FIRST, self.ban, fourth, *pair, last]]
                    )
        return dict(
            fourth=fourth,
            alternatives=self.tools[fourth],
            notice=self.advance_notice(fourth),
            assignments={
                last: sorted(self.assignments[fourth, last])
                for last in self.worlds[fourth]
            },
            pairs=len(rows),
            unplayable=[p for p, ls in rows.items() if not ls],
            certificates=certificates,
            trials=seats,
        )

    def rehearsal(self):
        """A smallest set of distinct plans covering the solvable fourths.

        Prefer fewer off-pool role assignments and then fewer champion-role
        switches between repetitions. Never pick a last to break a tie.
        """
        terms = {f: sum(1 << i for i in v) for f, v in self.cover.items() if v}
        if not terms:
            return dict(size=0, options=0, chosen=[], required={}, use={})

        def priority(mask):
            routes = [self.routes[i] for i in ids(mask)]
            roles = {(r, c) for x in routes for r, c in x.seats[0]["mapping"].items()}
            starts = self.audit.state["scouts"]["F"]["played"]
            return (
                len(routes),
                sum(starts[r][c] == 0 for r, c in roles),
                len(roles),
                -sum(starts[r][c] for r, c in roles),
                ids(mask),
            )

        menus = hitting_sets(terms.values())
        best = min(menus, key=priority)
        chosen = ids(best)
        return dict(
            size=len(chosen),
            options=sum(m.bit_count() == len(chosen) for m in menus),
            chosen=chosen,
            required={
                i: sorted(f for f, m in terms.items() if m & best == 1 << i)
                for i in chosen
            },
            use={
                f: next(i for i in chosen if m & 1 << i)
                for f, m in sorted(terms.items())
            },
        )

    def summary(self):
        a = self.audit
        own = a.state["scouts"]["F"]

        def describe(i):
            r = self.routes[i]
            seat = r.seats[0]
            return dict(
                id=i,
                pair=r.pair,
                mode=r.mode,
                roles={k: seat["mapping"][k] for k in ROLES},
                answers=sorted(f for f, v in self.cover.items() if i in v),
            )

        return dict(
            ban=self.ban,
            veto=self.veto,
            locked=a.state["locked"],
            observed=a.prefix,
            grants=[a.evidence(p) for p in self.grants],
            counts={f: len(self.cover[f]) for f in sorted(self.cover)},
            rolePairs=len(self.ends),
            orders=sum(map(len, self.worlds.values())),
            prior={k: len(a.state["scouts"][k]["games"]) for k in ("F", "S")},
            starts={
                k: {r: dict(s["played"][r]) for r in ROLES}
                for k, s in (("F", own), ("S", a.scout))
            },
            pools=a.state["pools"],
            rehearsal=self.rehearsal(),
            needsQiyana=sorted(
                f
                for f, v in self.cover.items()
                if v and all("Qiyana" in self.routes[i].pair for i in v)
            ),
            choices=[describe(i) for i in range(len(self.routes))],
        )


@lru_cache(maxsize=14)
def position(ban, veto):
    return Position(ban, veto)


@lru_cache(maxsize=1)
def archives():
    """Sweep pre-series grants. This heavier proof is opened on demand."""
    from .reciprocal import Reciprocal, HIDDEN, GRAGAS

    study = Reciprocal(RULE)
    group = sorted(study.groups["earlier_league"])
    viable = []
    for grant in group:
        if mask := study.wins(HIDDEN, (grant,)):
            viable.append(dict(**study.evidence[grant], bans=study.names(mask)))
    menus = []
    for ban in study.names(study.wins(HIDDEN, (QIYANA,))):
        menu = study.menu(ban)
        for row in menu["cards"] + menu["otherSingletons"]:
            row["ordered"] = sum(
                len(set().union(*worlds.values())) for worlds in row["use"].values()
            )
        menus.append(menu)
    return dict(
        tested=len(group),
        winning=viable,
        menus=menus,
        oldGragas=study.names(study.wins(HIDDEN, (GRAGAS,))),
        bans=len(study.bans),
    )


def api(config):
    if config == {"mode": "archives"}:
        return archives()
    if set(config) - {"ban", "veto", "fourth"}:
        raise ValueError("Use a last ban, one job ruling and a visible fourth.")
    ban = config.get("ban", BANS[0])
    fourth = config.get("fourth", "Maokai")
    veto = config.get("veto", "none")
    if not all(type(x) is str for x in (ban, fourth, veto)):
        raise ValueError("Expected champion and coaching labels.")
    study = position(ban, veto)
    return dict(**study.summary(), **study.detail(fourth))


if __name__ == "__main__":
    import json
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ban", choices=BANS, default=BANS[0])
    parser.add_argument("--veto", choices=WITHDRAW, default="none")
    parser.add_argument("--fourth", default="Maokai")
    print(json.dumps(api(vars(parser.parse_args())), indent=2))
