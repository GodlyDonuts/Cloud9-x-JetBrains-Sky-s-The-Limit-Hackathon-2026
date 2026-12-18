"""Stress-test the June 13 game-three repair with more Liquid jungle choices.

The 14-turn prefix is observed. Annie, every subsequent action, all five
Liquid permissions and every additional Cloud9 permission are hypothetical.
Use the same pools and spell-job rules as reciprocal, with Twisted Fate
clearing before moving and both Jax and Ambessa credited as engage.

In a joint scenario every listed permission is available. In hidden-single
scenarios at most one is available, Cloud9 cannot tell which, and a fourth
pick must have one fixed Cloud9 assignment and plan across all active worlds.
Every active world must still have a legal last pick after Cloud9's pair.
These are draft and spell-credit tests, with no estimated effect on wins.

The default audit enumerates every subset of the five Liquid permissions,
every legal Cloud9 ban and each earlier-league Cloud9 single and double.
Blaber's archived jungle Gragas is included as an explicit exception.
The separate all-permissions comparison gives Cloud9 all 77 at once.

Reproduce offline:
    python3 -m metis.jungle_pressure
    python3 -m metis.jungle_pressure --liquid Maokai Poppy --hidden-single --all-cloud9 --forcing-menu
    python3 -m metis.jungle_pressure --ban Gragas --fourth Maokai --allow Jungle Qiyana
"""

import argparse
import json
from collections import defaultdict
from functools import lru_cache
from itertools import combinations

from .draft import completions, validate
from .reciprocal import common_bans, expanded, legal_bans, passing_bans
from .response_test import KENNEN, card
from .salvage import FIRST, GRAGAS, Audit
from .wave import credit, plans, threats
from .whole_book import hitting_sets, ids

RULE = "both_top_starts"
MAOKAI = ("Jungle", "Maokai")
POPPY = ("Jungle", "Poppy")
QIYANA = ("Jungle", "Qiyana")
PERMISSIONS = (GRAGAS, KENNEN, MAOKAI, POPPY, QIYANA)
ALL = tuple(p[1] for p in PERMISSIONS)
ARCHIVE = ("Gragas", "Kennen")


def subsets(items, bound=None):
    """Enumerate subsets by increasing size and with stable order."""
    for size in range((len(items) if bound is None else bound) + 1):
        yield from combinations(items, size)


class JunglePressure:
    def __init__(self):
        source = Audit(RULE)
        self.state = source.state
        self.own = source.base.own
        self.opponent = source.base.opponent
        self.cut = source.cut
        self.pool = source.pool
        self.codes = source.codes
        self.bans = source.bans
        self.all_bans = sum(self.codes.values())
        self.liquid_pool = self.state["pools"]["S"]
        self.evidence = {
            p: source.evidence(p) for p in source.candidates if source.league_starts[p]
        }
        self.evidence[GRAGAS] = source.evidence(GRAGAS)
        self.earlier_league = tuple(sorted(self.evidence.keys() - {GRAGAS}))
        self.candidates = tuple(sorted(self.evidence))
        self.liquid_evidence = {}
        scout = self.state["scouts"]["S"]
        for role, champion in PERMISSIONS:
            self.liquid_evidence[champion] = dict(
                role=role,
                player=scout["lineup"][role],
                playerStarts=scout["played"][role][champion],
                teamStarts=scout["counts"][champion],
                leagueStarts=source.league_starts[role, champion],
                alreadyInPool=champion in self.liquid_pool[role],
            )

        full = self.enemy_menu(ALL)
        self.fourths = tuple(sorted(full))
        self.offsets = {f: i * len(self.bans) for i, f in enumerate(self.fourths)}
        self.routes = []
        for route in self.own_routes(self.candidates):
            # Different assignments in the same route have identical matchup
            # behavior. Retain their individual permission requirements.
            requirements = {
                tuple(
                    sorted(
                        (role, c)
                        for role, c in seat["mapping"].items()
                        if c not in self.pool[role]
                    )
                )
                for seat in route.seats
            }
            self.routes.append((route, requirements))

    @lru_cache(maxsize=64)
    def enemy_menu(self, permissions, ban=None):
        grants = tuple(p for p in PERMISSIONS if p[1] in permissions)
        pool = expanded(self.liquid_pool, grants)
        opposed = completions(self.opponent, pool, self.cut | ({ban} if ban else set()))
        menu = defaultdict(dict)
        for pair, seats in sorted(opposed.items()):
            tools = {
                job: credit([*self.opponent, *pair], self.state["tags"], job)
                for job in ("start", "reset", "anchor", "side")
            }
            a, b = pair
            menu[a][b] = menu[b][a] = (tools, seats)
        return dict(menu)

    def own_routes(self, grants, ban=None):
        eligible = expanded(self.pool, grants)
        ends = completions(self.own, eligible, self.cut | ({ban} if ban else set()))
        return plans(ends, self.state, self.codes)

    def worlds(self, permissions, hidden):
        # Baseline is an explicit possibility in the hidden case. This matters
        # if blocking both remaining picks would leave no legal last there.
        ordered = tuple(c for c in ALL if c in permissions)
        return ((), *((c,) for c in ordered)) if hidden else (ordered,)

    @lru_cache(maxsize=64)
    def world_rows(self, world):
        menu = self.enemy_menu(world)
        needs = {
            f: legal_bans(menu.get(f, {}), self.codes, self.all_bans & ~self.codes[f])
            for f in self.fourths
        }
        route_rows = []
        for route, grants in self.routes:
            allowed = self.all_bans & ~route.denied
            pair = set(route.pair)
            passes = {}
            for fourth, required in needs.items():
                if not required or fourth in pair:
                    continue
                partners = menu[fourth]
                lasts = partners.keys() - pair
                losses = {
                    last for last in lasts if threats(route, partners[last][0], False)
                }
                passes[fourth] = passing_bans(
                    lasts, losses, self.codes, allowed & required
                )
            route_rows.append(passes)
        return needs, tuple(route_rows)

    @lru_cache(maxsize=64)
    def packed(self, worlds):
        """One coverage bit for each available second ban and visible fourth."""
        rows = {w: self.world_rows(w) for w in worlds}
        required = {f: 0 for f in self.fourths}
        for needs, _ in rows.values():
            for fourth, mask in needs.items():
                required[fourth] |= mask
        gains = defaultdict(int)
        for i, (_, grant_sets) in enumerate(self.routes):
            coverage = 0
            for f in self.fourths:
                if len(rows) == 1:
                    mask = rows[worlds[0]][1][i].get(f, 0)
                else:
                    mask = common_bans(
                        {w: needs[f] for w, (needs, _) in rows.items()},
                        {w: passes[i].get(f, 0) for w, (_, passes) in rows.items()},
                    )
                coverage |= mask << self.offsets[f]
            for grants in grant_sets:
                gains[grants] |= coverage
        needed = sum(mask << self.offsets[f] for f, mask in required.items())
        active = 0
        for mask in required.values():
            active |= mask
        return active, needed, dict(gains)

    def names(self, mask):
        return [c for c in self.bans if mask & self.codes[c]]

    def winning_bans(self, worlds, grants=()):
        if len(grants) != len(set(grants)) or set(grants) - set(self.candidates):
            raise ValueError(
                "Choose distinct Cloud9 permissions from the studied roles."
            )
        active, needed, gains = self.packed(worlds)
        covered = 0
        if len(grants) <= 2:
            for permission_subset in subsets(tuple(sorted(grants))):
                covered |= gains.get(permission_subset, 0)
        else:
            allowed = set(grants)
            for requirements, mask in gains.items():
                if allowed.issuperset(requirements):
                    covered |= mask
        missing = needed & ~covered
        uncovered = 0
        for offset in self.offsets.values():
            uncovered |= (missing >> offset) & self.all_bans
        return active & ~uncovered

    def search(self, worlds, candidates):
        """Every ban is tested for every zero, single or double permission set."""
        results = [[], [], []]
        affected = [0, 0, 0]
        for grants in subsets(candidates, 2):
            wins = self.winning_bans(worlds, grants)
            if wins:
                affected[len(grants)] |= wins
                results[len(grants)].append((grants, wins))
        return results, affected

    def literal_branches(self, worlds, ban, grants):
        """Construct legal responses from scratch after the concrete public ban."""
        partners = {w: self.enemy_menu(w, ban) for w in worlds}
        routes = self.own_routes(grants, ban)
        for fourth in sorted(set().union(*partners.values())):
            active = {w: menu[fourth] for w, menu in partners.items() if fourth in menu}
            trials = []
            for route in routes:
                if fourth in route.pair:
                    continue
                checks = {}
                for world, menu in active.items():
                    lasts = {
                        c: matchup for c, matchup in menu.items() if c not in route.pair
                    }
                    checks[world] = dict(
                        lasts=sorted(lasts),
                        losses={
                            c: reasons
                            for c, (tools, _) in sorted(lasts.items())
                            if (reasons := threats(route, tools, False))
                        },
                    )
                trials.append((route, checks))
            yield fourth, active, trials

    def replay(self, ban, fourth, pair, last):
        suffix = [FIRST, ban, fourth, *pair, last]
        observed = self.state["games"][-1]
        validate([*self.state["games"][:-1], [*observed, *suffix]])
        return suffix

    def witness(self, worlds, ban, grants, fourth_only=None):
        """Pass with an assignment per fourth, or return the smallest failed branch.

        The failure certificate uses one fourth and a minimum set of labeled
        last picks that defeats every tactical plan after discarding routes
        that already leave an active world without a legal last. For one
        joint world also test the stronger claim that Liquid can win using
        only the visible pair, even if Cloud9's map plan is hidden.
        """
        if ban not in self.codes:
            raise ValueError("Choose an available second ban.")
        expected = bool(self.winning_bans(worlds, grants) & self.codes[ban])
        responses = {}
        failures = []
        for fourth, active, trials in self.literal_branches(worlds, ban, grants):
            if fourth_only and fourth != fourth_only:
                continue
            winner = next(
                (
                    (r, checks)
                    for r, checks in trials
                    if all(c["lasts"] and not c["losses"] for c in checks.values())
                ),
                None,
            )
            if winner:
                route, checks = winner
                responses[fourth] = dict(
                    **card(route),
                    lasts=[dict(world=w, picks=c["lasts"]) for w, c in checks.items()],
                    exampleSuffix=self.replay(
                        ban, fourth, route.pair, next(iter(checks.values()))["lasts"][0]
                    ),
                )
            else:
                failures.append(self.failure(ban, fourth, active, trials, grants))
        if fourth_only:
            if not responses and not failures:
                raise ValueError("The specified fourth is unavailable in these worlds.")
            expected = bool(responses)
        elif expected != bool(responses and not failures):
            raise AssertionError("Packed and literal searches disagree.")
        if expected:
            return dict(passes=True, responses=responses)
        best = (
            min(failures, key=lambda r: (len(r["lastMenu"]), r["fourth"]))
            if failures
            else None
        )
        return dict(
            passes=False, failure=best, failingFourths=[r["fourth"] for r in failures]
        )

    def failure(self, ban, fourth, active, trials, grants):
        end_names = [(w, c) for w, menu in active.items() for c in sorted(menu)]
        indices = {key: i for i, key in enumerate(end_names)}
        tactical = defaultdict(list)
        clauses = []
        for route, checks in trials:
            tactical[route.pair].append(checks)
            if all(c["lasts"] for c in checks.values()):
                clauses.append(
                    sum(
                        1 << indices[w, c]
                        for w, row in checks.items()
                        for c in row["losses"]
                    )
                )
        minimum = ids(min(hitting_sets(clauses), key=lambda n: (n.bit_count(), n)))
        uses = dict.fromkeys(minimum)
        empty = []
        for route, checks in trials:
            absent = [w for w, c in checks.items() if not c["lasts"]]
            if absent:
                empty.append(dict(**card(route), activeWorldsWithoutLast=absent))
                continue
            i = next(
                i
                for i in minimum
                if end_names[i][1] in checks[end_names[i][0]]["losses"]
            )
            w, c = end_names[i]
            if uses[i] is not None:
                continue
            uses[i] = dict(
                world=w,
                last=c,
                reasons=checks[w]["losses"][c],
                plan=card(route),
                liquidAssignment=active[w][c][1][0],
                suffix=self.replay(ban, fourth, route.pair, c),
            )
        result = dict(
            fourth=fourth,
            tacticalPlans=len(trials),
            lastMenu=[uses[i] for i in minimum],
            rejectedWithoutLast=empty,
            liquidLasts=[
                dict(world=w, picks=sorted(menu)) for w, menu in active.items()
            ],
        )
        result["visiblePairByWorld"] = [
            dict(
                world=w,
                **self.visible_counters(ban, fourth, {w: menu}, tactical, grants),
            )
            for w, menu in active.items()
        ]
        return result

    def visible_counters(self, ban, fourth, active, tactical, grants):
        """Minimum last menu with a common counter for each public Cloud9 pair."""
        ((world, menu),) = active.items()
        lasts = sorted(menu)
        codes = {name: 1 << i for i, name in enumerate(lasts)}
        ends = completions(
            self.own, expanded(self.pool, grants), self.cut | {ban, fourth}
        )
        clauses = {}
        for pair in sorted(ends):
            losses = set(lasts) - set(pair)
            for checks in tactical[pair]:
                losses &= checks[world]["losses"].keys()
            clauses[pair] = sum(codes[c] for c in losses)
        options = hitting_sets(clauses.values())
        if not options or not clauses:
            return dict(
                force=False,
                pairs=len(clauses),
                noPublicCounter=[p for p, mask in clauses.items() if not mask],
            )
        best = min(options, key=lambda n: (n.bit_count(), n))
        return dict(
            force=True,
            pairs=len(clauses),
            lastMenu=[lasts[i] for i in ids(best)],
            replies=[
                self.replay(ban, fourth, pair, lasts[ids(mask & best)[0]])
                for pair, mask in clauses.items()
            ],
        )

    def forcing_fourths(self, worlds, grants):
        """Find replies that force a loss without observing Cloud9's map plan.

        For each possible Liquid fourth, precompute the common losing last
        picks for each role-complete Cloud9 pair. A single ban removes at
        most one counter. Include pairs that have no tactical plan and require
        a legal last pick for those pairs as well.
        """
        ends = completions(self.own, expanded(self.pool, grants), self.cut)
        routes = defaultdict(list)
        for route in plans(ends, self.state, self.codes):
            routes[route.pair].append(route)
        scripts = {}
        for world in worlds:
            for fourth, menu in sorted(self.enemy_menu(world).items()):
                possible = legal_bans(
                    menu, self.codes, self.all_bans & ~self.codes[fourth]
                )
                force = possible
                playable = 0
                counters = {}
                for pair in sorted(ends):
                    if fourth in pair:
                        continue
                    visible = possible & ~self.codes[pair[0]] & ~self.codes[pair[1]]
                    playable |= visible
                    common = menu.keys() - set(pair)
                    for route in routes[pair]:
                        common = {
                            c for c in common if threats(route, menu[c][0], False)
                        }
                    counters[pair] = common
                    if not common:
                        force &= ~visible
                    elif len(common) == 1:
                        force &= ~(visible & self.codes[next(iter(common))])
                force &= playable
                if force:
                    scripts[world, fourth] = (force, menu, counters)
        return scripts

    def forcing_menu(self, worlds, grants):
        """Minimize world/fourth choices, then minimize each assigned last menu.

        A hidden-world certificate can exhibit different possible worlds for
        different bans, but Liquid cannot switch world or fourth after
        observing Cloud9's final pair. A simultaneous certificate is a single
        playable response policy. Tie-break lexicographically before
        delegating overlapping bans to the earliest script in the menu.
        """
        options = self.forcing_fourths(worlds, grants)
        keys = tuple(sorted(options))
        clauses = {}
        for ban in self.bans:
            clauses[ban] = sum(
                1 << i
                for i, key in enumerate(keys)
                if options[key][0] & self.codes[ban]
            )
        coverable = {ban: mask for ban, mask in clauses.items() if mask}
        best = min(
            hitting_sets(coverable.values()), key=lambda n: (n.bit_count(), ids(n))
        )
        allocation = defaultdict(list)
        for ban, mask in coverable.items():
            allocation[ids(mask & best)[0]].append(ban)
        menu = []
        for i in ids(best):
            world, fourth = keys[i]
            _, partners, counters = options[world, fourth]
            lasts = sorted(partners)
            codes = {c: 1 << j for j, c in enumerate(lasts)}
            proofs = {}
            for ban in allocation[i]:
                for pair, common in counters.items():
                    if ban in pair:
                        continue
                    mask = sum(codes[c] for c in common if c != ban)
                    proofs.setdefault(mask, (ban, pair))
            chosen = min(hitting_sets(proofs), key=lambda n: (n.bit_count(), ids(n)))
            examples = {}
            for mask, (ban, pair) in sorted(
                proofs.items(), key=lambda row: (row[0].bit_count(), row[1])
            ):
                last = lasts[ids(mask & chosen)[0]]
                examples.setdefault(
                    last,
                    dict(
                        suffix=self.replay(ban, fourth, pair, last),
                        liquidAssignment=partners[last][1][0],
                    ),
                )
            menu.append(
                dict(
                    world=world,
                    fourth=fourth,
                    bans=allocation[i],
                    lastMenu=[
                        dict(champion=last, **example)
                        for last, example in sorted(examples.items())
                    ],
                )
            )
        return dict(
            coveredBans=len(coverable),
            uncoveredBans=[ban for ban in self.bans if ban not in coverable],
            minimumFourthMenu=len(menu),
            scripts=menu,
        )

    def ban_summary(self, mask):
        count = mask.bit_count()
        if count > len(self.bans) // 2:
            return dict(count=count, exceptBans=self.names(self.all_bans ^ mask))
        return dict(count=count, bans=self.names(mask))

    def summary(self, selected=ALL, hidden_only=False):
        """Report each subset by interpretation and keep the tested denominators."""
        interpretations = [(True, "hiddenSingle")]
        if not hidden_only:
            interpretations.insert(0, (False, "simultaneous"))
        reports = {}
        for hidden, label in interpretations:
            rows = []
            minimal = []
            for permissions in subsets(tuple(name for name in ALL if name in selected)):
                worlds = self.worlds(permissions, hidden)
                results, covered = self.search(worlds, self.candidates)
                all_granted = self.winning_bans(worlds, self.candidates)
                if not all_granted and not any(
                    set(p).issubset(permissions) for p in minimal
                ):
                    minimal.append(permissions)
                rows.append(
                    dict(
                        permissions=permissions,
                        liquidFourths={
                            "|".join(w) or "base": len(self.enemy_menu(w))
                            for w in worlds
                        },
                        legalPairs={
                            "|".join(w)
                            or "base": sum(len(p) for p in self.enemy_menu(w).values())
                            // 2
                            for w in worlds
                        },
                        originalPool=self.ban_summary(covered[0]),
                        singles=[
                            dict(permission=g[0], **self.ban_summary(mask))
                            for g, mask in results[1]
                        ],
                        doubles={
                            "earlierLeague": sum(
                                GRAGAS not in g for g, _ in results[2]
                            ),
                            "withBlaberGragas": sum(GRAGAS in g for g, _ in results[2]),
                            "coveringBans": self.ban_summary(covered[2]),
                        },
                        allCloud9Permissions=self.ban_summary(all_granted),
                    )
                )
            reports[label] = dict(scenarios=rows, minimalBlockingSets=minimal)
        return reports


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--liquid",
        nargs="*",
        choices=ALL,
        default=ALL,
        help="which Liquid permissions to include; omit names after --liquid for baseline",
    )
    parser.add_argument(
        "--hidden-single",
        action="store_true",
        help="allow zero or one named Liquid permission, unobserved by Cloud9",
    )
    parser.add_argument("--ban", help="audit one concrete Cloud9 ban")
    parser.add_argument(
        "--fourth", help="audit only this Liquid fourth alongside --ban"
    )
    parser.add_argument(
        "--allow", nargs=2, action="append", metavar=("ROLE", "CHAMPION")
    )
    parser.add_argument(
        "--all-cloud9",
        action="store_true",
        help="stress-test with all 77 Cloud9 permissions granted at once",
    )
    parser.add_argument(
        "--forcing-menu",
        action="store_true",
        help="minimize Liquid fourths that can counter public Cloud9 pairs across bans",
    )
    args = parser.parse_args()
    if args.fourth and not args.ban:
        parser.error("--fourth requires --ban")
    if args.ban and args.forcing_menu:
        parser.error("choose --ban or --forcing-menu")
    if args.allow and args.all_cloud9:
        parser.error("choose --allow or --all-cloud9")
    if (args.allow or args.all_cloud9) and not (args.ban or args.forcing_menu):
        parser.error("Cloud9 edits require --ban or --forcing-menu")
    study = JunglePressure()
    worlds = study.worlds(args.liquid, args.hidden_single)
    grants = (
        study.candidates if args.all_cloud9 else tuple(map(tuple, args.allow or ()))
    )
    if set(grants) - set(study.candidates) or len(set(grants)) != len(grants):
        parser.error(
            "choose different Cloud9 permissions with earlier league starts or Jungle Gragas"
        )
    report = dict(
        cutoff=study.state["before"],
        patch=study.state["patch"],
        observedPrefix=study.state["games"][-1],
        counterfactualFirstBan=FIRST,
        rule=RULE,
        bans=len(study.bans),
        liquidEvidence=study.liquid_evidence,
    )
    if args.ban or args.forcing_menu:
        report.update(
            worlds=worlds,
            cloud9Permissions=[study.evidence[p] for p in grants],
        )
        try:
            if args.ban:
                report["replay"] = study.witness(worlds, args.ban, grants, args.fourth)
            else:
                report["forcingMenu"] = study.forcing_menu(worlds, grants)
        except ValueError as error:
            parser.error(str(error))
    else:
        report["cloud9Search"] = dict(
            leagueSingles=len(study.earlier_league),
            leagueDoubles=len(study.earlier_league)
            * (len(study.earlier_league) - 1)
            // 2,
            extraSinglesWithGragas=1,
            extraDoublesWithGragas=len(study.earlier_league),
        )
        report["results"] = study.summary(args.liquid, args.hidden_single)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
