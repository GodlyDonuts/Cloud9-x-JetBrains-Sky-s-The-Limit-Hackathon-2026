"""Reopen the June Annie position with eligible 2026 non-LCS starts."""

import argparse
import json
from collections import defaultdict
from datetime import datetime, timedelta
from functools import lru_cache

from .catalog import CHAMPIONS, ROLES
from .clubs import window
from .draft import completions, picks, validate
from .lab import DEFAULT
from .maokai import minimum_counters
from .opposing_grant import FIRST, RULE
from .patches import roster
from .players import played_pool
from .reciprocal import QIYANA, expanded, legal_bans, passing_bans
from .wave import credit, freeze, plans, threats

NOTABLE = ("Maokai", "Gragas", "Jax", "K'Sante", "Poppy", "Qiyana", "Wukong")
SCENARIOS = {
    "lcs": (False, False, False, None),
    "lcs-qiyana": (False, False, True, None),
    "cloud9": (True, False, False, None),
    "cloud9-qiyana": (True, False, True, None),
    "liquid": (False, True, False, None),
    "liquid-qiyana": (False, True, True, None),
    "both": (True, True, False, None),
    "both-qiyana": (True, True, True, None),
    "gragas": (True, True, False, "Gragas"),
    "gragas-qiyana": (True, True, True, "Gragas"),
    "poppy": (True, True, False, "Poppy"),
    "poppy-qiyana": (True, True, True, "Poppy"),
}


def earlier_games(state, games):
    """Read complete role rows under the original cutoff, with the frozen five."""
    bound = datetime.fromisoformat(state["before"]) - timedelta(hours=6)
    by_team = {s["team"]: k for k, s in state["scouts"].items()}
    included = {seat: {} for seat in "FS"}
    for game in games:
        at = datetime.fromisoformat(game["at"])
        if game["league"] == "LCS" or at.year != 2026 or at > bound:
            continue
        for side in game["sides"]:
            if side["team"] not in by_team:
                continue
            seat = by_team[side["team"]]
            records = side["roles"]
            if (
                len(records) != len(ROLES)
                or len({c for _, c in records}) != len(ROLES)
                or any(c not in CHAMPIONS for _, c in records)
            ):
                raise ValueError("Expected five distinct public champion-role records.")
            lineup = state["scouts"][seat]["lineup"]
            if [p for p, _ in records] != [lineup[r] for r in ROLES]:
                continue
            ref = game["ref"]
            if ref in included[seat]:
                raise ValueError("Duplicate team observation.")
            opponent = next(
                other["team"] for other in game["sides"] if other is not side
            )
            included[seat][ref] = dict(
                ref=ref,
                at=game["at"],
                league=game["league"],
                game=game["game"],
                opponent=opponent,
                roles=dict(zip(ROLES, records)),
            )
    return included


def extend_pool(state, seat, observations):
    """Apply played_pool to the LCS counters plus one count per observed start."""
    scout = state["scouts"][seat]
    counts = scout["counts"].copy()
    played = {role: row.copy() for role, row in scout["played"].items()}
    for row in observations:
        for role, (_, champion) in row["roles"].items():
            counts[champion] += 1
            played[role][champion] += 1
    depth = state["minimum" if seat == "F" else "opponentMinimum"]
    return played_pool(
        dict(counts=counts, played=played),
        picks(state["games"][-1], seat),
        depth,
        state["playerMinimum"],
        None,
    )


class Position:
    """One fixed pool on each side. Pack the 137 separate ban tests into masks."""

    def __init__(self, state, own_pool, enemy_pool):
        self.state = state
        prefix = state["games"][-1]
        unavailable = (
            set(state["locked"]) | set(prefix) | set(state["unreleased"]) | {FIRST}
        )
        self.bans = sorted(roster(state["patch"]) - unavailable)
        self.codes = {name: 1 << i for i, name in enumerate(self.bans)}
        all_bans = sum(self.codes.values())
        self.own = completions(picks(prefix, "F"), own_pool, unavailable)
        opponent = picks(prefix, "S")
        self.enemy = completions(opponent, enemy_pool, unavailable)
        self.routes = plans(self.own, state, self.codes)

        self.menu = defaultdict(dict)
        for (a, b), seats in sorted(self.enemy.items()):
            jobs = {
                job: credit([*opponent, a, b], state["tags"], job)
                for job in ("start", "reset", "anchor", "side")
            }
            self.menu[a][b] = self.menu[b][a] = (jobs, seats)

        self.active = {}
        self.holding = {}
        supported = failed = 0
        for fourth, menu in self.menu.items():
            active = legal_bans(menu, self.codes, all_bans & ~self.codes[fourth])
            self.active[fourth] = active
            supported |= active
            answers = 0
            for i, route in enumerate(self.routes):
                if fourth in route.pair:
                    continue
                lasts = menu.keys() - set(route.pair)
                losses = {
                    last for last in lasts if threats(route, menu[last][0], False)
                }
                allowed = passing_bans(
                    lasts, losses, self.codes, active & ~route.denied
                )
                if allowed:
                    self.holding[fourth, i] = allowed
                    answers |= allowed
            failed |= active & ~answers
        self.wins = [ban for ban in self.bans if self.codes[ban] & supported & ~failed]

    def counts(self, ban):
        bit = self.codes[ban]
        return {
            fourth: sum(
                bool(self.holding.get((fourth, i), 0) & bit)
                for i in range(len(self.routes))
            )
            for fourth, active in sorted(self.active.items())
            if active & bit
        }

    def summary(self, all_bans=False):
        failures = {
            ban: [fourth for fourth, count in self.counts(ban).items() if not count]
            for ban in (self.bans if all_bans else NOTABLE)
        }
        return dict(
            winningBans=self.wins,
            winningCount=len(self.wins),
            fourths=len(self.menu),
            roleAssignments=sum(map(len, self.enemy.values())),
            orderedFinishes=2 * len(self.enemy),
            testedPlans=len(self.routes),
            **{"failures" if all_bans else "notableBans": failures},
        )

    def single_plan_answers(self, ban):
        bit = self.codes[ban]
        fourths = self.counts(ban)
        return [
            dict(
                pair=r.pair,
                mode=r.mode,
                assignment=r.seats[0],
                tools=r.tags,
                answers=list(fourths),
            )
            for i, r in enumerate(self.routes)
            if fourths
            and all(self.holding.get((fourth, i), 0) & bit for fourth in fourths)
        ]

    def detail(self, ban, fourth):
        if ban not in self.codes or fourth not in self.counts(ban):
            raise ValueError("Choose a legal ban and a visible fourth from this pool.")
        menu = self.menu[fourth]
        enemy = {
            last: seats for last, (_, seats) in sorted(menu.items()) if last != ban
        }
        routes = []
        complete_pairs = [p for p in self.own if not {ban, fourth}.intersection(p)]
        losses = {pair: [] for pair in complete_pairs}
        prefix = self.state["games"][-1]
        for i, route in enumerate(self.routes):
            if {ban, fourth}.intersection(route.pair):
                continue
            lasts = sorted(enemy.keys() - set(route.pair))
            for last in lasts:
                validate(
                    self.state["games"][:-1]
                    + [prefix + [FIRST, ban, fourth, *route.pair, last]]
                )
            lost = {
                last: why
                for last in lasts
                if (why := threats(route, menu[last][0], False))
            }
            losses[route.pair].append(lost)
            routes.append(
                dict(
                    pair=route.pair,
                    mode=route.mode,
                    assignment=route.seats[0],
                    tools=route.tags,
                    lasts=lasts,
                    lost=lost,
                    holds=bool(self.holding.get((fourth, i), 0) & self.codes[ban]),
                )
            )
        counters = minimum_counters(
            enemy,
            [(enemy.keys() - set(pair), losses[pair]) for pair in complete_pairs],
        )
        return dict(
            ban=ban,
            fourth=fourth,
            enemy=enemy,
            routes=routes,
            counterMenus=counters,
            completePairs=len(complete_pairs),
            unplayablePairs=sum(not x for x in losses.values()),
        )


class Study:
    def __init__(self):
        self.state = freeze(DEFAULT, RULE)
        self.rows = earlier_games(self.state, window()["games"])
        self.scenario_bans = roster(self.state["patch"]) - (
            set(self.state["locked"]) | set(self.state["games"][-1]) | {FIRST}
        )

    def position(self, own, enemy, qiyana, extra=None):
        own_pool = extend_pool(self.state, "F", own)
        enemy_pool = extend_pool(self.state, "S", enemy)
        return Position(
            self.state,
            expanded(own_pool, (QIYANA,) if qiyana else ()),
            expanded(enemy_pool, (("Jungle", extra),) if extra else ()),
        )

    def scenario(self, name):
        cloud9, liquid, qiyana, extra = SCENARIOS[name]
        return self.position(
            self.rows["F"].values() if cloud9 else (),
            self.rows["S"].values() if liquid else (),
            qiyana,
            extra,
        )

    def added_roles(self):
        output = {}
        for seat, rows in self.rows.items():
            pool = extend_pool(self.state, seat, rows.values())
            output[seat] = [
                dict(
                    role=role,
                    champion=champion,
                    refs=[
                        k
                        for k, row in rows.items()
                        if row["roles"][role][1] == champion
                    ],
                    teamRefs=[
                        k
                        for k, row in rows.items()
                        if any(c == champion for _, c in row["roles"].values())
                    ],
                    lcsTeamStarts=self.state["scouts"][seat]["counts"][champion],
                    lcsRoleStarts=self.state["scouts"][seat]["played"][role][champion],
                    available=champion in self.scenario_bans,
                )
                for role in ROLES
                for champion in pool[role]
                if champion not in self.state["pools"][seat][role]
            ]
        return output

    def sensitivity(self, full):
        """Delete each of the 30 distinct maps, including both sides of shared maps."""
        refs = sorted(self.rows["F"].keys() | self.rows["S"].keys())
        omissions = []
        for ref in refs:
            pools = [
                [row for key, row in self.rows[seat].items() if key != ref]
                for seat in "FS"
            ]
            changes = {}
            for qiyana, name in ((False, "both"), (True, "both-qiyana")):
                previous = full[name]
                result = self.position(*pools, qiyana)
                if (result.active, result.holding) != (
                    previous.active,
                    previous.holding,
                ):
                    changes[name] = dict(
                        winningCount=len(result.wins),
                        addedWinningCount=len(set(result.wins) - set(previous.wins)),
                        lostWinningCount=len(set(previous.wins) - set(result.wins)),
                    )
            omissions.append(
                dict(
                    ref=ref,
                    removed=[k for k in "FS" if ref in self.rows[k]],
                    changes=changes,
                )
            )
        return omissions

    def minimum_enemy(self, baseline):
        """Test every singleton and bound all subsets of the remaining maps."""
        singular = []
        for ref, row in self.rows["S"].items():
            solo = self.position(self.rows["F"].values(), (row,), True)
            if (solo.active, solo.holding) != (baseline.active, baseline.holding):
                singular.append(ref)
        remaining = [row for ref, row in self.rows["S"].items() if ref not in singular]
        return (
            singular,
            self.position(self.rows["F"].values(), remaining, True).enemy
            == baseline.enemy,
        )


@lru_cache(maxsize=1)
def study():
    return Study()


@lru_cache(maxsize=1)
def overview():
    analysis = study()
    state = analysis.state
    all_positions = {name: analysis.scenario(name) for name in SCENARIOS}
    featured = all_positions["both-qiyana"]
    singular, same_menu = analysis.minimum_enemy(all_positions["cloud9-qiyana"])
    return dict(
        cutoff=state["before"],
        evidenceThrough=(
            datetime.fromisoformat(state["before"]) - timedelta(hours=6)
        ).isoformat(),
        testedBans=len(featured.bans),
        observedPrefix=state["games"][-1],
        locked=sorted(state["locked"]),
        firstBan=FIRST,
        rule=RULE,
        lcsGames={k: len(s["games"]) for k, s in state["scouts"].items()},
        lineup={k: s["lineup"] for k, s in state["scouts"].items()},
        history={k: list(rows.values()) for k, rows in analysis.rows.items()},
        addedRoles=analysis.added_roles(),
        scenarios={name: p.summary() for name, p in all_positions.items()},
        omissions=analysis.sensitivity(all_positions),
        minimalEnemy=singular,
        remainingSameMenus=same_menu,
        survivingPlans=featured.single_plan_answers("Maokai"),
        source="https://gol.gg/game/stats/78545/page-fullstats/",
    )


def api(query=None):
    if query is None or query == {}:
        return overview()
    if (
        not isinstance(query, dict)
        or set(query) != {"scenario", "ban", "fourth"}
        or not all(type(value) is str for value in query.values())
        or query["scenario"] not in SCENARIOS
    ):
        raise ValueError(
            "Choose a qualifier scenario, a last ban and a visible fourth."
        )
    return study().scenario(query["scenario"]).detail(query["ban"], query["fourth"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", choices=SCENARIOS, nargs="?")
    parser.add_argument("--ban")
    parser.add_argument("--fourth")
    args = parser.parse_args()
    try:
        if args.ban and args.fourth:
            report = api(
                dict(
                    scenario=args.scenario or "both-qiyana",
                    ban=args.ban,
                    fourth=args.fourth,
                )
            )
        elif args.ban or args.fourth:
            parser.error("Use a ban and a fourth together.")
        elif args.scenario:
            report = study().scenario(args.scenario).summary(all_bans=True)
        else:
            report = api()
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
