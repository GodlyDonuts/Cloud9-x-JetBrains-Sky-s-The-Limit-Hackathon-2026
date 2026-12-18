"""Audit Cloud9's smallest role-pool changes after the fixed Annie ban.

The enemy pool is the June wave study's pool. Earlier appearances describe
evidence for a permission, and do not count as preparation or execution.
Every available champion seen in an earlier LCS draft can receive a role
permission. Report observed starter roles, observed league roles and catalog
roles separately. Literal second bans include every free patch champion.
"""

import argparse
import json
from collections import Counter, defaultdict
from itertools import chain, combinations
from functools import lru_cache
from time import perf_counter

from .catalog import LANES, ROLES
from .draft import completions, history, validate
from .patches import roster
from .players import PLAYERS
from .rescue_menu import attach_menus
from .wave import Study, plans, threats

FIRST = "Annie"
RULES = ("yunara_jax_start", "yunara_both_top_starts", "jax_start", "both_top_starts")
GRAGAS = ("Jungle", "Gragas")


class Audit:
    """Pack uncovered (ban, fourth pick) clauses into independent bit fields."""

    def __init__(self, key="both_top_starts", *, withdraw=(), enemy_withdraw=()):
        if key not in RULES:
            raise ValueError("Credit Jax’s engage and choose who holds mid.")
        self.base = base = Study(key=key)
        withdraw = set(withdraw)
        enemy_withdraw = set(enemy_withdraw)
        if any(
            tag not in base.s["tags"].get(name, ())
            for name, tag in withdraw | enemy_withdraw
        ):
            raise ValueError("Withdraw only credited champion jobs.")
        self.state = {**base.s}
        self.state["tags"] = {
            name: [tag for tag in tags if (name, tag) not in withdraw]
            for name, tags in base.s["tags"].items()
        }
        self.enemy = {
            pair: {
                job: tuple(name for name in names if (name, job) not in enemy_withdraw)
                for job, names in tools.items()
            }
            for pair, tools in base.enemy.items()
        }
        self.pool = {role: set(names) for role, names in base.s["pools"]["F"].items()}
        self.bans = sorted(roster(base.s["patch"]) - base.locked - {FIRST})
        self.league_drafts = Counter()
        self.league_starts = Counter()
        for game in history(base.s["before"]):
            self.league_drafts.update(game["actions"])
            row = PLAYERS.get(f"{game['series']}/{game['game']}", {})
            for team in (game["first"], game["second"]):
                self.league_starts.update(
                    (role, values[1]) for role, values in row.get(team, {}).items()
                )
        self.names = sorted(set(self.bans) & self.league_drafts.keys())
        self.candidates = tuple(
            (role, name)
            for role in ROLES
            for name in self.names
            if name not in self.pool[role]
        )
        self.candidate_set = frozenset(self.candidates)
        self.codes = {name: 1 << i for i, name in enumerate(self.bans)}
        self.cut = base.locked | {FIRST}
        self.partners = {
            fourth: sorted(set(base.decode(base.partners[fourth])) - {FIRST})
            for fourth in base.fourths
            if fourth != FIRST
        }
        width = len(self.partners) + 1
        self.columns = {name: 1 << (i * width) for i, name in enumerate(self.bans)}
        self.last_bits = {name: 1 << i for i, name in enumerate(self.partners)}
        self.limit = {name: bit << (width - 1) for name, bit in self.columns.items()}
        self.high = sum(self.limit.values())
        self.all_columns = sum(self.columns.values())
        self.needed = 0
        for fourth, lasts in self.partners.items():
            if not lasts:
                continue
            columns = self.all_columns ^ self.columns[fourth]
            if len(lasts) == 1:
                columns ^= self.columns[lasts[0]]
            self.needed |= columns * self.last_bits[fourth]
        self.active = sum(
            self.limit[ban]
            for ban, column in self.columns.items()
            if self.needed & (column * ((1 << len(self.partners)) - 1))
        )
        self.baseline = self.direct()
        self.gaps = self.needed & ~self.baseline

    def evidence(self, permission):
        role, name = permission
        team = self.base.s["scouts"]["F"]
        return dict(
            role=role,
            player=team["lineup"][role],
            champion=name,
            starts=team["played"][role][name],
            teamStarts=team["counts"][name],
            leagueStarts=self.league_starts[permission],
            catalogRole=role in LANES[name],
        )

    def expanded(self, extra):
        if set(extra) - self.candidate_set:
            raise ValueError("Use available new champion-role permissions.")
        own = {role: set(names) for role, names in self.pool.items()}
        for role, name in extra:
            own[role].add(name)
        return completions(
            self.base.own,
            {role: sorted(names) for role, names in own.items()},
            self.cut,
        )

    def route_coverage(self, route, relevant):
        columns = self.all_columns
        for name in route.pair:
            columns ^= self.columns[name]
        cover = 0
        for fourth, lasts in self.partners.items():
            position = self.last_bits[fourth]
            if fourth in route.pair or not (self.all_columns * position & relevant):
                continue
            available = [last for last in lasts if last not in route.pair]
            if not available:
                continue
            bad = [
                last
                for last in available
                if threats(route, self.enemy[fourth, last], False)
            ]
            if not bad:
                valid = columns ^ self.columns[fourth]
                if len(available) == 1:
                    valid ^= self.columns[available[0]]
            elif len(bad) == 1 and len(available) > 1:
                valid = self.columns[bad[0]]
            else:
                continue
            cover |= position * valid
        return cover & relevant

    def direct(self, extra=()):
        coverage = 0
        for route in plans(self.expanded(extra), self.state, self.codes):
            coverage |= self.route_coverage(route, self.needed & ~coverage)
        return coverage

    def gains(self):
        """Each assignment needs at most the two new slots in its closing pair."""
        masks = defaultdict(int)
        for route in plans(self.expanded(self.candidates), self.state, self.codes):
            gain = self.route_coverage(route, self.gaps)
            if not gain:
                continue
            for seat in route.seats:
                required = tuple(
                    (role, seat["mapping"][role])
                    for role in ROLES
                    if seat["mapping"][role] not in self.pool[role]
                )
                masks[required] |= gain
        return masks

    def winning_bits(self, cover):
        # A field's high bit survives subtraction iff its lower bits were zero.
        return (self.high - (self.needed & ~cover)) & self.active

    def wins(self, cover):
        bits = self.winning_bits(cover)
        return [name for name, bit in self.limit.items() if bit & bits]

    def tally(self, cover):
        covering = self.wins(cover)
        row = dict(covering=len(covering), total=len(self.bans))
        if len(covering) <= len(self.bans) // 2:
            row["bans"] = covering
        else:
            row["exceptions"] = sorted(set(self.bans) - set(covering))
        return row

    def branches(self, ban, extra=()):
        if ban not in self.columns:
            raise ValueError("Choose a legal second ban.")
        menu = plans(self.expanded(extra), self.state, self.codes)
        branches = {}
        for fourth in self.partners:
            if not self.needed & (self.columns[ban] * self.last_bits[fourth]):
                continue
            branches[fourth] = choices = []
            for route in menu:
                if fourth in route.pair or ban in route.pair:
                    continue
                lasts = [
                    last
                    for last in self.partners[fourth]
                    if last != ban and last not in route.pair
                ]
                if not lasts:
                    continue
                choices.append(
                    (
                        route,
                        {
                            last: threats(route, self.enemy[fourth, last], False)
                            for last in lasts
                        },
                    )
                )
        return branches

    def responses(self, ban, extra=()):
        rows = {}
        for fourth, choices in self.branches(ban, extra).items():
            distinct = {
                (route.pair, route.mode)
                for route, trials in choices
                if not any(trials.values())
            }
            rows[fourth] = {
                "answers": len(distinct),
                "side": sum(mode == "side" for _, mode in distinct),
                "river": sum(mode == "river" for _, mode in distinct),
            }
        return rows

    def line(self, ban, fourth, extra=()):
        choices = self.branches(ban, extra).get(fourth)
        if choices is None:
            raise ValueError("Choose a supported fourth pick.")
        return [
            dict(
                pair=route.pair,
                mode=route.mode,
                tools=route.tags,
                assignments=route.seats,
                works=not any(trials.values()),
                trials=[
                    dict(last=last, reasons=reasons, tools=self.enemy[fourth, last])
                    for last, reasons in trials.items()
                ],
            )
            for route, trials in choices
        ]

    def witness(self, ban, extra=()):
        branches = self.branches(ban, extra)
        if not branches:
            raise ValueError("Choose a covering second ban.")
        answers = {}
        for fourth, branches_for_fourth in branches.items():
            choices = []
            for route, trials in branches_for_fourth:
                if any(trials.values()):
                    continue
                for assignment in route.seats:
                    mapping = assignment["mapping"]
                    team = self.base.s["scouts"]["F"]
                    starts = {
                        role: team["played"][role][name]
                        for role, name in mapping.items()
                    }
                    novel = sum(
                        name not in self.pool[role] for role, name in mapping.items()
                    )
                    choices.append(
                        (
                            novel,
                            -min(starts.values()),
                            -sum(starts.values()),
                            dict(
                                assignment=assignment,
                                pair=route.pair,
                                starts=starts,
                                tools=route.tags,
                                lasts=list(trials),
                            ),
                        )
                    )
            if not choices:
                raise ValueError("Choose a covering second ban.")
            answer = min(choices, key=lambda row: row[:3])[-1]
            for last in answer["lasts"]:
                witness = self.base.prefix + [FIRST, ban, fourth, *answer["pair"], last]
                validate(self.state["games"][:-1] + [witness])
            answer["opposingTools"] = {
                last: self.enemy[fourth, last] for last in answer["lasts"]
            }
            answers[fourth] = answer
        return answers

    def search(self, limit=10):
        masks = self.gains()
        evidence = {p: self.evidence(p) for p in self.candidates}
        groups = {
            "prior_starts": {p for p, row in evidence.items() if row["starts"]},
            "league_roles": {p for p, row in evidence.items() if row["leagueStarts"]},
            "catalog_roles": {p for p, row in evidence.items() if row["catalogRole"]},
            "all_roles": set(evidence),
        }
        result = {
            label: {
                "permissions": len(group),
                "singles": 0,
                "pairs": 0,
                "irreduciblePairs": 0,
                "testedPairs": len(group) * (len(group) - 1) // 2,
                "wideningPairs": 0,
                "best": [],
            }
            for label, group in groups.items()
        }
        singles = {p: self.baseline | masks.get((p,), 0) for p in evidence}
        singleton_wins = {p: self.winning_bits(cover) for p, cover in singles.items()}
        entries = chain(
            ((p,) for p in self.candidates), combinations(self.candidates, 2)
        )
        for extra in entries:
            is_pair = len(extra) == 2
            end = "pairs" if is_pair else "singles"
            cover = singles[extra[0]]
            solo_wins = singleton_wins[extra[0]]
            if is_pair:
                cover |= singles[extra[1]] | masks.get(extra, 0)
                solo_wins |= singleton_wins[extra[1]]
            wins = self.winning_bits(cover)
            count = wins.bit_count()
            if not count:
                continue
            starts = [evidence[p]["starts"] for p in extra]
            rank = (len(extra), starts.count(0), -count, -sum(starts), extra)
            for name, group in groups.items():
                if not group.issuperset(extra):
                    continue
                result[name][end] += 1
                result[name]["irreduciblePairs"] += is_pair and not solo_wins
                result[name]["wideningPairs"] += is_pair and bool(wins & ~solo_wins)
                ranked = result[name]["best"]
                if limit and (len(ranked) < limit or rank < ranked[-1][0]):
                    ranked.append(
                        (
                            rank,
                            dict(
                                permissions=[evidence[p] for p in extra],
                                **self.tally(cover),
                            ),
                        )
                    )
                    ranked.sort(key=lambda item: item[0])
                    del ranked[limit:]
        for name, row in result.items():
            row["best"] = [item[1] for item in row["best"]]
            row["allGranted"] = self.tally(self.direct(sorted(groups[name])))
        for floor in (1, 2):
            allowed = [
                p for p in groups["catalog_roles"] if evidence[p]["teamStarts"] >= floor
            ]
            result[f"catalog_team_{floor}"] = dict(
                permissions=len(allowed), allGranted=self.tally(self.direct(allowed))
            )
        return result


def _pair(audit, answer):
    scout = audit.base.s["scouts"]["F"]
    mapping = answer["assignments"][0]["mapping"]
    games = [g for g in scout["games"] if set(answer["pair"]).issubset(g["picks"])]
    return dict(
        answer,
        starts={role: scout["played"][role][name] for role, name in mapping.items()},
        past=[dict(at=g["at"], vs=g["vs"], game=g["game"]) for g in games],
        trials=[
            dict(t, enemy=audit.base.them[tuple(sorted(("Wukong", t["last"])))][0])
            for t in answer["trials"]
        ],
    )


def _line(audit, extra):
    return [
        _pair(audit, a)
        for a in audit.line("Jax", "Wukong", extra)
        if a["works"]
        and a["mode"] == "side"
        and a["assignments"][0]["mover"] == "Twisted Fate"
    ]


def _audit(variant, reset, start):
    # A reset veto changes the proposed C9 job. A separate challenge to
    # Gragas's ability to start a fight applies symmetrically.
    veto = () if start else (("Gragas", "start"),)
    withdraw = veto if reset else (*veto, ("Gragas", "reset"))
    return Audit(variant, withdraw=withdraw, enemy_withdraw=veto)


@lru_cache(maxsize=32)
def report(variant, permit, reset, start):
    audit = _audit(variant, reset, start)
    extra = (GRAGAS,) if permit else ()
    alternate = (
        variant.removeprefix("yunara_")
        if variant.startswith("yunara_")
        else "yunara_" + variant
    )
    table = audit.responses("Jax", extra)
    covering = audit.tally(audit.direct(extra))
    covered = all(row["answers"] for row in table.values())
    if covered != ("Jax" in audit.wins(audit.direct(extra))):
        raise AssertionError("The packed result and the fourth-pick table disagree.")
    current = _line(audit, extra)
    comparison = {a["pair"]: a for a in _line(_audit(alternate, reset, start), extra)}
    sessions = []
    for play in current:
        match = comparison.get(play["pair"])
        job = play["assignments"][0]
        if not match or not any(
            other["solo"] == job["solo"]
            and other["mapping"] == job["mapping"]
            and other["holder"] != job["holder"]
            for other in match["assignments"]
        ):
            continue
        if play["trials"] != match["trials"] or play["tools"] != match["tools"]:
            continue
        sessions.append(dict(play=play, alternative=match))
    # Prefer a witnessed player assignment when a staff change isn't required.
    sessions.sort(
        key=lambda r: (
            sum(value == 0 for value in r["play"]["starts"].values()),
            -sum(r["play"]["starts"].values()),
            r["play"]["pair"],
        )
    )
    policy = attach_menus(
        audit, extra, sessions, first=FIRST, second="Jax", fourth="Wukong"
    )
    if covered != (policy["minimum"] is not None):
        raise AssertionError(
            "Fixed assignment menus disagree with fourth-pick coverage."
        )
    evidence = [p for p in audit.candidates if audit.evidence(p)["starts"]]
    return dict(
        variant=variant,
        first=FIRST,
        second="Jax",
        fourth="Wukong",
        permit=permit,
        reset=reset,
        start=start,
        opportunity=audit.evidence(GRAGAS),
        games=len(audit.base.s["scouts"]["F"]["games"]),
        allowed=covering,
        priorGrants=len(evidence),
        priorGranted=audit.tally(audit.direct(evidence)),
        covered=covered,
        responses=table,
        drills=sessions,
        policy=policy,
        lastTools={
            pick: {
                last: audit.enemy[pick, last]
                for last in audit.partners[pick]
                if last != "Jax"
            }
            for pick in table
        }
        if covered
        else {},
        witnesses=audit.witness("Jax", extra) if covered else {},
        # Preserve the failed pair when the coach withdraws reset credit.
        probe=[
            dict(
                pair=a["pair"],
                works=a["works"],
                mode=a["mode"],
                reset=a["tools"]["reset"],
                trials=[
                    dict(last=t["last"], fail=t["reasons"], start=t["tools"]["start"])
                    for t in a["trials"]
                ],
            )
            for a in audit.line("Jax", "Wukong", extra)
            if a["mode"] == "side"
            and ("Xin Zhao" in a["pair"] or "Gragas" in a["pair"])
        ],
    )


def api(body):
    variant = body.get("variant")
    if variant not in RULES:
        raise ValueError("Choose the Jax counterexample and wave assignment.")
    values = [
        body.get(key, default)
        for key, default in (("permit", False), ("reset", True), ("start", True))
    ]
    if any(type(v) is not bool for v in values):
        raise ValueError("Use an explicit yes or no for each coaching assumption.")
    return report(variant, *values)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rule", choices=RULES, default=RULES[-1])
    parser.add_argument("--limit", type=int, default=6)
    parser.add_argument(
        "--allow", nargs=2, metavar=("ROLE", "CHAMPION"), action="append"
    )
    parser.add_argument(
        "--withdraw", nargs=2, metavar=("CHAMPION", "JOB"), action="append"
    )
    parser.add_argument(
        "--enemy-withdraw", nargs=2, metavar=("CHAMPION", "JOB"), action="append"
    )
    parser.add_argument(
        "--ban", help="Show counts and witnesses under this second ban."
    )
    parser.add_argument(
        "--probe", metavar="FOURTH", help="Show every finish in this branch."
    )
    parser.add_argument("--timing", action="store_true")
    args = parser.parse_args()
    if args.limit < 0:
        parser.error("--limit must be nonnegative.")
    if args.probe and not args.ban:
        parser.error("--probe requires --ban.")
    start = perf_counter()
    try:
        audit = Audit(
            args.rule,
            withdraw=tuple(map(tuple, args.withdraw or [])),
            enemy_withdraw=tuple(map(tuple, args.enemy_withdraw or [])),
        )
    except ValueError as error:
        parser.error(str(error))
    result = dict(
        rule=args.rule,
        cutoff=audit.state["before"],
        patch=audit.state["patch"],
        firstBan=FIRST,
        legalCloud9Bans=len(audit.bans),
        originalEffects=len(audit.base.matrix[FIRST]),
        preCutoffAvailable=len(audit.names),
        baseline=audit.wins(audit.baseline),
        ownTagsWithdrawn=args.withdraw or [],
        opponentTagsWithdrawn=args.enemy_withdraw or [],
        playerEvidence="Cloud9's local pre-series LCS scouting window",
    )
    if args.allow is not None or args.ban:
        extra = tuple(map(tuple, args.allow or []))
        if (
            len(extra) > 2
            or len(set(extra)) != len(extra)
            or set(extra) - audit.candidate_set
        ):
            parser.error(
                "Choose at most two distinct new permissions from prior evidence."
            )
        result.update(
            permissions=[audit.evidence(p) for p in extra],
            coveringBans=audit.wins(audit.direct(extra)),
        )
        if args.ban:
            try:
                result.update(
                    secondBan=args.ban,
                    prefix=audit.base.prefix,
                    seriesLocks=sorted(audit.state["locked"]),
                    responses=audit.responses(args.ban, extra),
                )
                if args.probe:
                    result["probe"] = audit.line(args.ban, args.probe, extra)
                if args.ban in result["coveringBans"]:
                    result["witness"] = audit.witness(args.ban, extra)
            except ValueError as error:
                parser.error(str(error))
    else:
        result["search"] = audit.search(args.limit)
    if args.timing:
        result["elapsedSeconds"] = round(perf_counter() - start, 3)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
