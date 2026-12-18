"""Give Team Liquid one fixed role permission in the Annie–Jax draft.

The observed record ends at turn 14. Permissions and job credits describe
counterfactuals. Cloud9 chooses one pair after seeing the fourth pick and
before seeing the last pick. League and player evidence stop before the series.
"""

import argparse
import json
from collections import Counter, defaultdict
from dataclasses import dataclass

from .catalog import LANES, ROLES
from .draft import completions, history, picks, validate
from .lab import DEFAULT
from .patches import roster
from .players import PLAYERS
from .salvage import RULES
from .wave import credit, freeze, plans, threats

FIRST = "Annie"
SECOND = "Jax"
GRAGAS = ("Jungle", "Gragas")
RULE = "both_top_starts"
SIDE = ("Ambessa", "Gragas")
RIVER = ("Malphite", "Wukong")


@dataclass(frozen=True)
class Branch:
    """Indices of surviving Cloud9 routes and last picks defeating its card."""

    answers: tuple
    card_lasts: tuple | None
    lasts: tuple


class Audit:
    def __init__(self, variant=RULE, *, second=SECOND, enemy_withdraw=()):
        if variant not in RULES:
            raise ValueError("Choose a supported Jax and mid-wave assumption.")
        self.variant = variant
        self.state = state = freeze(DEFAULT, variant)
        self.scout = state["scouts"]["S"]
        self.prefix = state["games"][-1]
        unavailable = set(state["locked"]) | set(self.prefix) | {FIRST}
        self.bans = roster(state["patch"]) - unavailable
        if second not in self.bans:
            raise ValueError("Choose a legal Cloud9 ban after Annie.")
        self.second = second
        self.cut = unavailable | {second}
        self.free = self.bans - {second}
        self.tl = picks(self.prefix, "S")
        self.c9 = picks(self.prefix, "F")
        self.pools = state["pools"]["S"]
        self.c9_pools = {
            role: list(names) for role, names in state["pools"]["F"].items()
        }
        role, name = GRAGAS
        if name not in self.c9_pools[role]:
            self.c9_pools[role].append(name)
        withdraw = frozenset(enemy_withdraw)
        if any(job not in state["tags"].get(name, ()) for name, job in withdraw):
            raise ValueError("Withdraw only existing Liquid job credits.")
        self.enemy_tags = {
            name: [job for job in jobs if (name, job) not in withdraw]
            for name, jobs in state["tags"].items()
        }
        self.own_ends = completions(self.c9, self.c9_pools, self.cut)
        codes = {name: 1 << i for i, name in enumerate(sorted(self.free))}
        self.routes = plans(self.own_ends, state, codes)
        holder = "Yunara" if variant.startswith("yunara_") else "Twisted Fate"
        self.card_indices = {
            fourth: tuple(
                i
                for i, route in enumerate(self.routes)
                if (route.pair, route.mode) == card
                and any(
                    s["mapping"]["Mid"] == "Twisted Fate"
                    and (
                        route.mode == "river"
                        or (s["holder"] == holder and s["mover"] == "Twisted Fate")
                    )
                    for s in route.seats
                )
            )
            for fourth, card in ((True, (SIDE, "side")), (False, (RIVER, "river")))
        }
        self.grantable = tuple(
            (role, name)
            for role in ROLES
            for name in sorted(self.bans)
            if name not in self.pools[role]
        )
        self.eligible = tuple(p for p in self.grantable if p[1] != second)
        self.enemy_cache = {}
        self.league_starts = Counter()
        self.seen = set()
        for game in history(state["before"]):
            self.seen.update(game["actions"])
            row = PLAYERS.get(f"{game['series']}/{game['game']}", {})
            for team in (game["first"], game["second"]):
                self.league_starts.update(
                    (role, data[1]) for role, data in row.get(team, {}).items()
                )
        self.baseline = self.evaluate()

    def evidence(self, permission):
        role, name = permission
        return dict(
            role=role,
            champion=name,
            player=self.scout["lineup"][role],
            playerStarts=self.scout["played"][role][name],
            leagueStarts=self.league_starts[permission],
            listedRole=role in LANES[name],
            seenInPriorDraft=name in self.seen,
            newChampion=not any(name in names for names in self.pools.values()),
        )

    def ends(self, permission=None):
        pools = self.pools
        if permission is not None:
            if permission not in self.grantable:
                raise ValueError(
                    "Choose one champion available after Annie and a role missing "
                    "from its Liquid pool."
                )
            role, name = permission
            pools = {**pools, role: sorted([*pools[role], name])}
        return completions(self.tl, pools, self.cut)

    def enemy(self, pair):
        if pair not in self.enemy_cache:
            self.enemy_cache[pair] = {
                job: credit([*self.tl, *pair], self.enemy_tags, job)
                for job in ("start", "reset", "anchor", "side")
            }
        return self.enemy_cache[pair]

    def evaluate(self, permission=None):
        partners = defaultdict(set)
        for a, b in self.ends(permission):
            partners[a].add(b)
            partners[b].add(a)
        rows = {}
        for fourth, lasts in sorted(partners.items()):
            checks = {
                last: self.enemy(tuple(sorted((fourth, last))))
                for last in sorted(lasts)
            }
            answers = []
            card_lasts = None
            card_indices = self.card_indices[fourth == "Wukong"]
            for i, route in enumerate(self.routes):
                if fourth in route.pair:
                    continue
                available = tuple(last for last in checks if last not in route.pair)
                failed = tuple(
                    last for last in available if threats(route, checks[last], False)
                )
                if i in card_indices:
                    if available and (
                        card_lasts is None or len(failed) < len(card_lasts)
                    ):
                        card_lasts = failed
                if available and not failed:
                    answers.append(i)
            rows[fourth] = Branch(tuple(answers), card_lasts, tuple(checks))
        return rows

    def change(self, permission):
        rows = self.evaluate(permission)
        lost_card = []
        lost_all = []
        for fourth, branch in rows.items():
            if branch.card_lasts != ():
                lost_card.append(fourth)
            if not branch.answers:
                lost_all.append(fourth)
        return {
            "newFourths": sorted(rows.keys() - self.baseline.keys()),
            "cardFailsOld": [fourth for fourth in lost_card if fourth in self.baseline],
            "cardFailsNew": [
                fourth for fourth in lost_card if fourth not in self.baseline
            ],
            "allFailOld": [fourth for fourth in lost_all if fourth in self.baseline],
            "allFailNew": [
                fourth for fourth in lost_all if fourth not in self.baseline
            ],
        }

    def search(self):
        groups = {
            "priorStarts": [],
            "leagueRoles": [],
            "listedRoles": [],
            "listedRolesFullPatch": [],
        }
        for permission in self.eligible:
            ev = self.evidence(permission)
            tiers = []
            if ev["playerStarts"]:
                tiers.append("priorStarts")
            if ev["leagueStarts"]:
                tiers.append("leagueRoles")
            if ev["listedRole"]:
                tiers.append("listedRolesFullPatch")
                if ev["seenInPriorDraft"]:
                    tiers.append("listedRoles")
            if tiers:
                row = dict(permission=ev, **self.change(permission))
                for tier in tiers:
                    groups[tier].append(row)
        return groups

    def witness(self, permission, fourth):
        """Replay every role-complete pair and collect legal tagged replies."""
        enemy_ends = self.ends(permission)
        row = self.evaluate(permission).get(fourth)
        if row is None:
            raise ValueError("Choose a role-complete Liquid fourth pick.")
        checks = {last: self.enemy(tuple(sorted((fourth, last)))) for last in row.lasts}
        candidate_pairs = {pair for pair in self.own_ends if fourth not in pair}
        tactical = {
            i: route
            for i, route in enumerate(self.routes)
            if route.pair in candidate_pairs
        }
        fixed = set(row.lasts)
        for pair in candidate_pairs:
            fixed.difference_update(pair)
        for route in tactical.values():
            fixed.intersection_update(
                last for last in checks if threats(route, checks[last], False)
            )
        fixed_lasts = sorted(fixed) if candidate_pairs else []
        for last in fixed_lasts:
            for pair in sorted(candidate_pairs):
                self.replay(fourth, pair, last)
        replies = []
        route_failures = defaultdict(set)
        for i, route in tactical.items():
            for last in row.lasts:
                if last in route.pair:
                    continue
                reasons = threats(route, checks[last], False)
                if not reasons:
                    continue
                suffix = self.replay(fourth, route.pair, last)
                replies.append(
                    dict(
                        route=i,
                        suffix=suffix,
                        mode=route.mode,
                        reasons=reasons,
                        cloud9Assignment=route.seats[0],
                        cloud9Tools=route.tags,
                        liquidAssignments=enemy_ends[tuple(sorted((fourth, last)))],
                        liquidTools=checks[last],
                    )
                )
                route_failures[i].add(last)
        return dict(
            permission=self.evidence(permission) if permission else None,
            fourth=fourth,
            oldFourth=fourth in self.baseline,
            cardFailed=row.card_lasts != (),
            cardLasts=row.card_lasts,
            allPoliciesFail=not row.answers,
            survivingCards=sorted(
                {(self.routes[i].pair, self.routes[i].mode) for i in row.answers}
            ),
            roleCompletePairs=len(candidate_pairs),
            tacticalPairs=len({r.pair for r in tactical.values()}),
            tacticalRoutes=len(tactical),
            routesWithCounterLast=len(route_failures),
            fixedLasts=fixed_lasts,
            replies=replies,
        )

    def replay(self, fourth, pair, last):
        suffix = [FIRST, self.second, fourth, *pair, last]
        game = [*self.prefix, *suffix]
        validate([*self.state["games"][:-1], game])
        if not set(game).issubset(roster(self.state["patch"])):
            raise AssertionError("Witness includes an unreleased champion.")
        return suffix


def ban_coverage(permission=None, *, variant=RULE, enemy_withdraw=()):
    """Keep the one Liquid permission fixed across all Cloud9 ban choices."""
    all_bans = sorted(Audit(variant, enemy_withdraw=enemy_withdraw).bans)
    failures = {}
    for ban in all_bans:
        rows = Audit(variant, second=ban, enemy_withdraw=enemy_withdraw).evaluate(
            permission
        )
        failures[ban] = [name for name, branch in rows.items() if not branch.answers]
    return dict(
        testedBans=len(all_bans),
        coveringBans=[ban for ban in all_bans if not failures[ban]],
        failures=failures,
    )


def summarize(rows):
    summary = {"permissions": len(rows)}
    for kind, old, new in (
        ("card", "cardFailsOld", "cardFailsNew"),
        ("all", "allFailOld", "allFailNew"),
    ):
        summary[kind] = dict(
            any=sum(bool(row[old] or row[new]) for row in rows),
            old=sum(bool(row[old]) for row in rows),
            onlyNew=sum(bool(row[new] and not row[old]) for row in rows),
        )
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rule", choices=RULES, default=RULE)
    parser.add_argument("--allow", nargs=2, metavar=("ROLE", "CHAMPION"))
    parser.add_argument("--fourth")
    parser.add_argument("--sweep-bans", action="store_true")
    parser.add_argument(
        "--enemy-withdraw", nargs=2, action="append", metavar=("CHAMPION", "JOB")
    )
    parser.add_argument("--detail", action="store_true")
    args = parser.parse_args()
    try:
        permission = tuple(args.allow) if args.allow else None
        withdraw = tuple(map(tuple, args.enemy_withdraw or ()))
        audit = Audit(args.rule, enemy_withdraw=withdraw)
        result = dict(
            rule=args.rule,
            cutoff=audit.state["before"],
            patch=audit.state["patch"],
            prefix=audit.prefix,
            bans=[FIRST, SECOND],
            baselineFourthCount=len(audit.baseline),
            baselineFailingCards=[
                f for f, b in audit.baseline.items() if b.card_lasts != ()
            ],
            baselineWithoutAnswers=[
                f for f, b in audit.baseline.items() if not b.answers
            ],
            enemyTagsWithdrawn=args.enemy_withdraw or [],
        )
        if args.sweep_bans:
            if args.fourth:
                parser.error("Use either a specific fourth pick or a ban sweep.")
            result["banCoverage"] = ban_coverage(
                permission,
                variant=args.rule,
                enemy_withdraw=withdraw,
            )
            if not args.detail:
                del result["banCoverage"]["failures"]
        elif args.fourth:
            result["witness"] = audit.witness(permission, args.fourth)
            if not args.detail:
                del result["witness"]["replies"]
        elif args.allow:
            result["result"] = audit.change(permission)
        else:
            groups = audit.search()
            result["summary"] = {tier: summarize(rows) for tier, rows in groups.items()}
            result["newChampionOnlySummary"] = {
                tier: summarize(
                    [row for row in rows if row["permission"]["newChampion"]]
                )
                for tier, rows in groups.items()
            }
            if args.detail:
                result["permissions"] = groups
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
