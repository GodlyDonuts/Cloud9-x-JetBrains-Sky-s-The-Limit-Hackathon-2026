"""Reconstruct the Sejuani–Gragas result without importing either relay solver.

We use complete role vectors, literal sets of champion names and the
independent rule implementations in verify_relay. All pair and job
alternatives are fixed before the last. Only the *choice of call* may wait.
"""

from collections import Counter, defaultdict
from functools import lru_cache
from itertools import combinations
import json

from metis.draft import validate
from tools.verify_relay import Experiment, covers, routes, tag_counts

OPENING = ("Sejuani", "Gragas")
BANS = ("Annie", "Maokai", "Kennen", "Xin Zhao")


class Ending:
    def __init__(self, *, pin=False, sequential=True, shove=True, senior=False):
        self.study = s = Experiment(
            xin=True,
            additions=[("S", "Jungle", "Poppy")],
            sequential=sequential,
            shove=shove,
            senior=senior,
        )
        if pin:
            s.tags["Poppy"].add("start")
        opener, third = OPENING
        self.free = frozenset(s.free - set(OPENING))
        self.enemies = defaultdict(dict)
        for lineup in s.them[third]:
            if opener in lineup:
                continue
            a, b = sorted(set(lineup) - s.theirs - {third})
            tools = tag_counts(lineup, s.tags, "start", "reset", "anchor")
            self.enemies[a][b] = self.enemies[b][a] = tools
        self.solutions = defaultdict(dict)
        relevant = set(self.enemies)
        for lineup in s.us[opener]:
            if third in lineup:
                continue
            pair = frozenset(lineup) - s.ours - {opener}
            plans = set(routes(lineup, s.tags, s.sequential))
            if not plans:
                continue
            relevant.update(pair)
            for fourth, choices in self.enemies.items():
                if fourth in pair:
                    continue
                lasts = frozenset(choices) - pair
                if not lasts:
                    continue
                # The only assignment-dependent side quantity here is
                # exits. A better exit count weakly dominates a worse one.
                failures = {}
                for plan in sorted(plans):
                    failures[plan[0]] = frozenset(
                        n for n in lasts if not covers(plan, choices[n])
                    )
                self.solutions[fourth][lineup] = (pair, lasts, failures)
        self.relevant = frozenset(relevant)
        self.outcome = lru_cache(None)(self._solve)

    def _solve(self, removed, late):
        one = False
        for fourth, choices in self.enemies.items():
            if fourth in removed or not choices.keys() - removed:
                continue
            one = True
            for pair, lasts, failures in self.solutions[fourth].values():
                if not pair.isdisjoint(removed) or not lasts - removed:
                    continue
                if late:
                    holds = frozenset.intersection(*failures.values()) <= removed
                else:
                    holds = any(failed <= removed for failed in failures.values())
                if holds:
                    break
            else:
                return False
        return one

    def solves(self, bans, late):
        used = frozenset(bans)
        if len(used) != 4 or not used <= self.free:
            raise ValueError("Expected a legal set of four literal bans")
        # Memoize only terminal boards. Every literal name above still
        # consumes a turn, including those that no complete lineup uses.
        return self.outcome(used & self.relevant, late)

    def prevention(self, late=False):
        """Liquid can force a hole if the call is locked, or with a wall pin."""
        seen = 0
        for first in self.free - {"Annie"}:
            attack = "Kennen" if first != "Kennen" else "Sylas"
            for second in self.free - {"Annie", first, attack}:
                path = ("Annie", first, attack, second)
                if self.solves(path, late):
                    raise AssertionError(("Liquid counterexample failed", path))
                seen += 1
        return seen

    def response(self):
        """A single causal Cloud9 policy. Verify all legal Liquid ban histories."""
        totals = Counter()
        for first in self.free:
            answer = "Maokai" if first != "Maokai" else "Xin Zhao"
            for second in self.free - {first, answer}:
                seen = {first, answer, second}
                if "Xin Zhao" not in seen and seen != {"Annie", "Maokai", "Taliyah"}:
                    last = "Xin Zhao"
                elif "Poppy" not in seen:
                    last = "Poppy"
                else:
                    last = "Vi"
                path = (first, answer, second, last)
                if not self.solves(path, True):
                    raise AssertionError(("Cloud9 response failed", path))
                totals[last] += 1
        return dict(sorted(totals.items()))

    def turn_fourteen(self):
        """Witness a failing ban 15 for each alternative to Maokai after Annie."""
        # Cover the full set of 137 possible fourth bans. A specific
        # counter at 15 needs to work for every one of those replies.
        killed = Counter()
        for first in sorted(self.free - {"Annie", "Maokai"}):
            for attack in ("Kennen", "Sylas", "Taliyah"):
                if attack == first:
                    continue
                start = ("Annie", first, attack)
                if all(
                    not self.solves((*start, last), True)
                    for last in self.free - set(start)
                ):
                    killed[attack] += 1
                    break
            else:
                raise AssertionError(("Missing Liquid ban", first))
        return dict(killed)

    def final_menu(self, attack):
        first = ("Annie", "Maokai", attack)
        return sorted(
            n for n in self.free - set(first) if self.solves((*first, n), True)
        )

    def table(self, bans=BANS, fourth="Ezreal"):
        """Reconstruct every task and validate its exact draft, including locks."""
        previous = self.study.games
        blocked = set(bans)
        table = {}
        for lineup, (pair, lasts, failures) in self.solutions[fourth].items():
            if blocked & pair or not lasts - blocked:
                continue
            for last in lasts - blocked:
                line = [*previous[-1], *OPENING, *bans, fourth, *sorted(pair), last]
                validate([*previous[:-1], line])
            table[lineup] = (
                lasts - blocked,
                {m: lost - blocked for m, lost in failures.items()},
            )
        return table

    def describe(self):
        table = self.table()
        menus = {lasts for lasts, _ in table.values()}
        if len(menus) != 1:
            raise AssertionError(
                "Expected identical final picks for all viable lineups"
            )
        menu = sorted(menus.pop())
        rows = [lost for _, calls in table.values() for lost in calls.values()]
        return {
            "finals": menu,
            "role_lineups": len(table),
            "fixed_calls": len(rows),
            "fixed_covered": sum(not lost for lost in rows),
            "all_lasts": [
                list(lineup)
                for lineup, (_, calls) in sorted(table.items())
                if not frozenset.intersection(*calls.values())
            ],
            "minimal_attacks": [
                [a, b]
                for a, b in combinations(menu, 2)
                if all(a in lost or b in lost for lost in rows)
                and not any(all(x in lost for lost in rows) for x in [a, b])
            ],
        }


def main():
    ordinary = Ending()
    pin = Ending(pin=True)
    result = {
        "before_last_counter_histories": ordinary.prevention(),
        "after_last_policy": ordinary.response(),
        "other_turn_14_bans_refuted": ordinary.turn_fourteen(),
        "required_last_ban": {
            t: ordinary.final_menu(t) for t in ("Kennen", "Sylas", "Taliyah")
        },
        "ezreal": ordinary.describe(),
        "with_pin": pin.describe(),
        "with_pin_counter_histories": pin.prevention(late=True),
    }
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
