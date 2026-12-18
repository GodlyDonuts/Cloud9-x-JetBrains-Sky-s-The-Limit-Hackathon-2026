"""Search Cloud9 role permissions against either of Liquid's archived roles.

Freeze the June game-three prefix after 14 observed turns. Annie, all
subsequent actions, and the role permissions are counterfactual. In the
hidden-permission test a fixed plan can depend on the visible fourth pick
only. The two Liquid permissions are separate worlds, never granted together.
"""

import argparse
import json
from collections import defaultdict
from itertools import combinations

from .catalog import ROLES
from .draft import completions, validate
from .rescue_menu import signature
from .response_test import OPTIONS, card
from .salvage import Audit, FIRST, GRAGAS
from .wave import credit, plans, threats
from .whole_book import hitting_sets, ids

RULES = ("both_top_starts", "jax_start")
WORLDS = tuple(OPTIONS)
HIDDEN = "Hidden"
QIYANA = ("Jungle", "Qiyana")
DIANA = ("Jungle", "Diana")


def expanded(pool, grants):
    return {
        role: sorted(set(pool[role]).union(name for r, name in grants if r == role))
        for role in ROLES
    }


def legal_bans(lasts, columns, allowed):
    """A ban cannot eliminate the fourth pick's entire closing menu."""
    if not lasts:
        return 0
    if len(lasts) == 1:
        allowed &= ~columns[next(iter(lasts))]
    return allowed


def passing_bans(lasts, losses, columns, allowed):
    """Delete one ban from the legal and failing last picks."""
    allowed = legal_bans(lasts, columns, allowed)
    if not losses:
        return allowed
    if len(losses) == 1:
        return allowed & columns[next(iter(losses))]
    return 0


def common_bans(required, passes):
    """Keep one route on the fourth pick wherever that pick can occur."""
    possible = 0
    for world, legal in required.items():
        possible |= legal
    for world, legal in required.items():
        possible &= passes[world] | ~legal
    return possible


class Reciprocal:
    def __init__(self, rule="both_top_starts"):
        if rule not in RULES:
            raise ValueError("Choose one of the two Twisted Fate timing rules.")
        audit = Audit(rule)
        self.rule = rule
        self.state = audit.state
        self.cut = audit.cut
        self.own = audit.base.own
        self.opponent = audit.base.opponent
        self.pool = audit.pool
        self.bans = audit.bans
        self.codes = audit.codes
        self.all_bans = sum(self.codes.values())

        self.evidence = {}
        self.groups = {
            "prior_player": set(),
            "earlier_league": set(),
            "catalog_seen": set(),
            "all_roles_seen": set(),
            "catalog_patch": set(),
        }
        for role in ROLES:
            for name in self.bans:
                grant = (role, name)
                if name in self.pool[role]:
                    continue
                evidence = audit.evidence(grant)
                seen = name in audit.league_drafts
                self.evidence[grant] = dict(evidence, seenInPriorDraft=seen)
                if grant == GRAGAS:
                    continue
                if evidence["starts"]:
                    self.groups["prior_player"].add(grant)
                if evidence["leagueStarts"]:
                    self.groups["earlier_league"].add(grant)
                if seen:
                    self.groups["all_roles_seen"].add(grant)
                if evidence["catalogRole"]:
                    self.groups["catalog_patch"].add(grant)
                    if seen:
                        self.groups["catalog_seen"].add(grant)
        self.candidates = tuple(sorted(set().union(*self.groups.values())))
        self.partners = {world: self.enemy_menu(world) for world in WORLDS}
        self.fourths = sorted(set().union(*self.partners.values()))
        self.required = {
            world: {
                fourth: legal_bans(
                    menu.get(fourth, ()),
                    self.codes,
                    self.all_bans & ~self.codes[fourth],
                )
                for fourth in self.fourths
            }
            for world, menu in self.partners.items()
        }
        self.required[HIDDEN] = {
            fourth: self.required[WORLDS[0]][fourth] | self.required[WORLDS[1]][fourth]
            for fourth in self.fourths
        }
        # Each fourth owns a separate block of ban bits. Fields stay independent
        # through subsequent unions of routes and intersections across fourths.
        self.offsets = {name: i * len(self.bans) for i, name in enumerate(self.fourths)}
        self.needs = {
            world: sum(mask << self.offsets[f] for f, mask in rows.items())
            for world, rows in self.required.items()
        }
        # Include the old grant only as a comparison. It never enters a search tier.
        self.gains = self.route_gains((*self.candidates, GRAGAS))

    def enemy_menu(self, world, ban=None):
        grants = (OPTIONS[world][0],)
        opposed = completions(
            self.opponent,
            expanded(self.state["pools"]["S"], grants),
            self.cut | ({ban} if ban else set()),
        )
        partners = defaultdict(dict)
        for pair, seats in sorted(opposed.items()):
            tools = {
                job: credit([*self.opponent, *pair], self.state["tags"], job)
                for job in ("start", "reset", "anchor", "side")
            }
            a, b = pair
            partners[a][b] = partners[b][a] = (tools, seats)
        return partners

    def own_routes(self, grants, ban=None):
        return plans(
            completions(
                self.own,
                expanded(self.pool, grants),
                self.cut | ({ban} if ban else set()),
            ),
            self.state,
            self.codes,
        )

    def route_gains(self, candidates):
        gains = {world: defaultdict(int) for world in self.required}
        for route in self.own_routes(candidates):
            grants = {
                tuple(
                    sorted(
                        (role, name)
                        for role, name in seat["mapping"].items()
                        if name not in self.pool[role]
                    )
                )
                for seat in route.seats
            }
            allowed = self.all_bans & ~route.denied
            coverage = dict.fromkeys(self.required, 0)
            for fourth in self.fourths:
                if fourth in route.pair:
                    continue
                passes = {}
                offset = self.offsets[fourth]
                for world, menu in self.partners.items():
                    partners = menu.get(fourth, {})
                    lasts = partners.keys() - set(route.pair)
                    losses = {
                        last
                        for last in lasts
                        if threats(route, partners[last][0], False)
                    }
                    passes[world] = passing_bans(
                        lasts,
                        losses,
                        self.codes,
                        allowed & self.required[world][fourth],
                    )
                    coverage[world] |= passes[world] << offset
                # For the same visible fourth, use this route in every world
                # where the fourth was legal. A world with no such branch
                # contributes no constraint for this fourth.
                common = common_bans(
                    {world: self.required[world][fourth] for world in WORLDS}, passes
                )
                coverage[HIDDEN] |= common << offset
            for world, mask in coverage.items():
                for required_grants in grants:
                    gains[world][required_grants] |= mask
        return gains

    def wins(self, world, grants=()):
        grants = tuple(sorted(grants))
        if set(grants) - (set(self.candidates) | {GRAGAS}):
            raise ValueError("Choose a new permission from the studied role tiers.")
        if len(set(grants)) != len(grants) or len(grants) > 2:
            raise ValueError("Use at most two distinct Cloud9 permissions.")
        return self.covering(world, grants)

    def covering(self, world, grants):
        gains = self.gains[world]
        coverage = gains.get((), 0) | gains.get(grants, 0)
        for grant in grants:
            coverage |= gains.get((grant,), 0)

        required = self.needs[world]
        missing = required & ~coverage
        failed = 0
        active = 0
        for offset in self.offsets.values():
            failed |= (missing >> offset) & self.all_bans
            active |= (required >> offset) & self.all_bans
        return active & ~failed

    def names(self, mask):
        return [name for name in self.bans if mask & self.codes[name]]

    def ban_summary(self, mask):
        row = {"count": mask.bit_count()}
        if row["count"] <= len(self.bans) // 2:
            row["bans"] = self.names(mask)
        else:
            row["except"] = self.names(self.all_bans ^ mask)
        return row

    def literal_branches(self, world, ban, grants):
        worlds = WORLDS if world == HIDDEN else (world,)
        partners = {w: self.enemy_menu(w, ban) for w in worlds}
        routes = self.own_routes(grants, ban)
        for fourth in sorted(set().union(*partners.values())):
            active = {w: menu[fourth] for w, menu in partners.items() if fourth in menu}
            trials = []
            for route in routes:
                if fourth in route.pair:
                    continue
                checks = {}
                for w, menu in active.items():
                    lasts = sorted(menu.keys() - set(route.pair))
                    failures = {}
                    for last in lasts:
                        suffix = [FIRST, ban, fourth, *route.pair, last]
                        validate(
                            self.state["games"][:-1]
                            + [self.state["games"][-1] + suffix]
                        )
                        reasons = threats(route, menu[last][0], False)
                        if reasons:
                            failures[last] = reasons
                    checks[w] = dict(lasts=lasts, failures=failures)
                trials.append((route, checks))
            yield fourth, active, trials

    def probe(self, world, ban, grants=()):
        """Replay one concrete plan per fourth, or return the first failing fourth."""
        if ban not in self.codes:
            raise ValueError("Choose a legal second ban after Annie.")
        expected = bool(self.wins(world, grants) & self.codes[ban])
        responses = {}
        for fourth, active, trials in self.literal_branches(world, ban, grants):
            for route, checks in trials:
                if passes_trials(checks):
                    responses[fourth] = dict(**card(route), worlds=checks)
                    break
            else:
                if expected:
                    raise AssertionError("Packed search and literal replay disagree.")
                return dict(
                    passes=False,
                    fourth=fourth,
                    legalLasts={w: sorted(menu) for w, menu in active.items()},
                    responsesBeforeFailure=len(responses),
                    testedPlans=[dict(**card(r), worlds=c) for r, c in trials],
                )
        if bool(responses) != expected:
            raise AssertionError("Packed search and literal replay disagree.")
        return dict(passes=expected, responses=responses)

    def menu(self, ban, grants=(QIYANA,)):
        """Return the shortest audited menu that never observes the Liquid grant."""
        if ban not in self.codes or not (self.wins(HIDDEN, grants) & self.codes[ban]):
            raise ValueError("Choose a ban that covers both hidden role permissions.")
        cards = {}
        indices = {}
        clauses = {}
        scout = self.state["scouts"]["F"]
        for fourth, _, trials in self.literal_branches(HIDDEN, ban, grants):
            clause = 0
            for route, worlds in trials:
                if not passes_trials(worlds):
                    continue
                for seat in route.seats:
                    key = signature(route.pair, seat)
                    if key not in indices:
                        i = indices[key] = len(indices)
                        cards[i] = dict(
                            pair=route.pair,
                            assignment=seat,
                            tools=route.tags,
                            starts={
                                r: scout["played"][r][seat["mapping"][r]] for r in ROLES
                            },
                            together=sum(
                                set(route.pair) <= set(g["picks"])
                                for g in scout["games"]
                            ),
                            answers={},
                        )
                    i = indices[key]
                    cards[i]["answers"][fourth] = {
                        w: checks["lasts"] for w, checks in worlds.items()
                    }
                    clause |= 1 << i
            clauses[fourth] = clause

        frontier = hitting_sets(clauses.values())
        if not frontier or not clauses:
            raise AssertionError("Packed search and literal menu disagree.")

        def rank(mask):
            chosen = [cards[i] for i in ids(mask)]
            return (
                len(chosen),
                len({row["pair"] for row in chosen}),
                sum(sum(n == 0 for n in row["starts"].values()) for row in chosen),
                -sum(row["together"] for row in chosen),
                -sum(sum(row["starts"].values()) for row in chosen),
                ids(mask),
            )

        best = min(frontier, key=rank)
        ordered = ids(best)
        use = {i: {} for i in ordered}
        for fourth, clause in clauses.items():
            i = next(i for i in ordered if clause & (1 << i))
            use[i][fourth] = cards[i]["answers"][fourth]

        def describe(i, chosen):
            return dict(
                **{k: v for k, v in cards[i].items() if k != "answers"},
                use=chosen,
                covers=sorted(cards[i]["answers"]),
            )

        return dict(
            ban=ban,
            minimum=len(ordered),
            alternatives=sum(mask.bit_count() == len(ordered) for mask in frontier),
            fourths=len(clauses),
            checked=sum(
                len(lasts)
                for rows in use.values()
                for worlds in rows.values()
                for lasts in worlds.values()
            ),
            cards=[describe(i, use[i]) for i in ordered],
            otherSingletons=[
                describe(i, cards[i]["answers"])
                for mask in frontier
                if mask != best and mask.bit_count() == 1
                for i in ids(mask)
            ],
        )

    def search(self, *, doubles=False):
        output = {}
        for world in self.required:
            singles = {p: self.covering(world, (p,)) for p in self.candidates}
            rows = {}
            for tier, group in self.groups.items():
                winners = sum(bool(singles[p]) for p in group)
                row = dict(testedSingles=len(group), winningSingles=winners)
                if doubles or not winners:
                    winning_pairs = widening_pairs = pair_bans = 0
                    example = None
                    for a, b in combinations(sorted(group), 2):
                        wins = self.covering(world, (a, b))
                        if not wins:
                            continue
                        winning_pairs += 1
                        gained = wins & ~(singles[a] | singles[b])
                        widening_pairs += bool(gained)
                        pair_bans |= wins
                        if gained and example is None:
                            example = dict(
                                permissions=[self.evidence[a], self.evidence[b]],
                                **self.ban_summary(gained),
                            )
                    row.update(
                        testedPairs=len(group) * (len(group) - 1) // 2,
                        winningPairs=winning_pairs,
                        pairsWithNewBan=widening_pairs,
                        bansWithTwo=self.ban_summary(pair_bans),
                    )
                    if example:
                        row["pairWithNewBan"] = example
                rows[tier] = row
            output[world] = dict(
                baseline=self.ban_summary(self.covering(world, ())),
                oldGragas=self.ban_summary(self.covering(world, (GRAGAS,))),
                tiers=rows,
                singles=[
                    dict(
                        permission=self.evidence[p],
                        tiers=[t for t, g in self.groups.items() if p in g],
                        **self.ban_summary(mask),
                    )
                    for p, mask in singles.items()
                    if mask
                ],
            )
        return output


def passes_trials(checks):
    return bool(checks) and all(
        r["lasts"] and not r["failures"] for r in checks.values()
    )


def shared_menus(rule, grant=QIYANA):
    """JSON-compatible, literal replay data for the featured permission."""
    audit = Reciprocal(rule)
    bans = audit.names(audit.wins(HIDDEN, (grant,)))
    return dict(
        rule=rule,
        patch=audit.state["patch"],
        firstBan=FIRST,
        permission=audit.evidence[grant],
        opposingPermissions={w: OPTIONS[w][0] for w in WORLDS},
        menus=[audit.menu(ban, (grant,)) for ban in bans],
    )


def compact_probe(report):
    if report["passes"]:
        return dict(
            passes=True,
            responses={
                fourth: dict(
                    pair=row["pair"],
                    assignment=row["assignment"],
                    checked={w: len(r["lasts"]) for w, r in row["worlds"].items()},
                )
                for fourth, row in report["responses"].items()
            },
        )
    if "fourth" not in report:
        return report

    def sample(route):
        examples = {}
        for world, row in route["worlds"].items():
            if row["failures"]:
                last, reasons = next(iter(row["failures"].items()))
                examples[world] = dict(last=last, reasons=reasons)
            elif not row["lasts"]:
                examples[world] = dict(noLegalLast=True)
        return dict(pair=route["pair"], mode=route["mode"], counterexamples=examples)

    trials = sorted(
        report["testedPlans"],
        key=lambda route: sum(
            len(r["failures"]) or not r["lasts"] for r in route["worlds"].values()
        ),
    )
    return dict(
        passes=False,
        fourth=report["fourth"],
        checkedPlans=len(trials),
        legalLasts=report["legalLasts"],
        examples=[sample(t) for t in trials[:3]],
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rule", choices=RULES, default=RULES[0])
    parser.add_argument(
        "--doubles",
        action="store_true",
        help="also test pairs in tiers with a winning single",
    )
    parser.add_argument("--world", choices=(*WORLDS, HIDDEN), default=HIDDEN)
    parser.add_argument(
        "--ban",
        metavar="CHAMPION",
        help="replay one concrete ban instead of the search",
    )
    parser.add_argument(
        "--allow", action="append", nargs=2, metavar=("ROLE", "CHAMPION")
    )
    parser.add_argument(
        "--detail", action="store_true", help="include every probe trial and last"
    )
    parser.add_argument(
        "--shared-menu",
        action="store_true",
        help="audit the shortest shared menus for one permission",
    )
    args = parser.parse_args()
    if args.shared_menu:
        if args.ban or len(args.allow or ()) > 1 or args.doubles:
            parser.error(
                "Use --shared-menu with one --allow and no --ban or --doubles."
            )
        try:
            report = shared_menus(
                args.rule, tuple(args.allow[0]) if args.allow else QIYANA
            )
        except ValueError as error:
            parser.error(str(error))
        if not args.detail:
            for menu in report["menus"]:
                for row in menu["cards"] + menu["otherSingletons"]:
                    use = row.pop("use")
                    row.pop("covers")
                    row["worldTrials"] = {
                        w: sum(len(worlds.get(w, ())) for worlds in use.values())
                        for w in WORLDS
                    }
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return
    if args.allow and not args.ban:
        parser.error("Use --ban to replay a specific Cloud9 permission.")
    audit = Reciprocal(args.rule)
    report = dict(
        rule=args.rule,
        cutoff=audit.state["before"],
        patch=audit.state["patch"],
        observedPrefix=audit.state["games"][-1],
        fixedBan=FIRST,
        testedBans=len(audit.bans),
    )
    if args.ban:
        try:
            probe = audit.probe(
                args.world, args.ban, tuple(map(tuple, args.allow or ()))
            )
            report["probe"] = probe if args.detail else compact_probe(probe)
        except ValueError as error:
            parser.error(str(error))
    else:
        report["results"] = audit.search(doubles=args.doubles)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
