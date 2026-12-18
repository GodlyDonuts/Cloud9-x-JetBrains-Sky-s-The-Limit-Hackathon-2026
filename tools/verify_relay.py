"""Independent finite-game oracle for the imagined June game-three draft.

Run from the repository root with python3 -m tools.verify_relay.
The public starts constrain assignment, but they do not predict draft intent.
"""

import argparse
from collections import defaultdict
from functools import lru_cache
from itertools import product
import json

from metis.catalog import ROLES, TAGS
from metis.clubs import pools
from metis.draft import picks, snapshot, validate
from metis.lab import DEFAULT
from metis.patches import roster


def lineups(opened, role_pools, free):
    """Enumerate full lineups before deriving any future picks."""
    owned = set(opened)
    choices = [sorted(set(role_pools[role]) & (free | owned)) for role in ROLES]
    # Every fixed champion occupies exactly one role, even when it is a flex.
    for lineup in product(*choices):
        names = set(lineup)
        if len(names) == len(ROLES) and owned <= names:
            yield lineup


def tag_counts(names, tags, *jobs):
    return tuple(sum(job in tags[name] for name in names) for job in jobs)


def routes(lineup, tags, sequential):
    starts, zones, reaches = tag_counts(lineup, tags, "start", "zone", "reach")
    if starts >= 2 and zones:
        yield "river", starts, reaches
    for solo in (lineup[0], lineup[2]):
        if "side" not in tags[solo]:
            continue
        four = set(lineup) - {solo}
        if any(
            ("clear" in tags[holder] and "move" in tags[mover])
            and (sequential or holder != mover)
            for holder, mover in product(four, repeat=2)
        ):
            (resets,) = tag_counts(four, tags, "reset")
            yield "side", resets, 0


def covers(route, enemy):
    mode, first, second = route
    starts, resets, anchors = enemy
    return first >= starts if mode == "side" else first > resets or second > anchors


class Branch:
    """A fixed pair of third picks, with the remaining bans still unplayed.

    A fourth is an obligation if it and at least one of its possible lasts
    are unbanned. A Cloud9 pair is an answer if it avoids the bans, leaves
    Liquid a last, and every otherwise available losing last was banned.
    """

    def __init__(
        self,
        our_lineups,
        their_lineups,
        ours,
        theirs,
        free,
        tags,
        *,
        sequential=True,
        separate_pairs=False,
    ):
        self.separate_pairs = separate_pairs
        their_pairs = {
            tuple(sorted(set(lineup) - theirs)): tag_counts(
                lineup, tags, "start", "reset", "anchor"
            )
            for lineup in their_lineups
        }
        own_routes = defaultdict(set)
        for lineup in our_lineups:
            pair = tuple(sorted(set(lineup) - ours))
            supported = set(routes(lineup, tags, sequential))
            if supported:
                own_routes[pair].update(supported)
        # Champions appearing in no plan or Liquid finish are ban-equivalent.
        relevant = {name for pair in own_routes for name in pair}
        relevant.update(name for pair in their_pairs for name in pair)
        self.relevant = tuple(sorted(relevant))
        self.neutrals = tuple(sorted(free - relevant))
        self.codes = {
            name: 1 << i for i, name in enumerate(self.relevant + self.neutrals[:4])
        }
        self.relevant_codes = tuple(self.codes[name] for name in self.relevant)
        self.neutral_codes = tuple(self.codes[name] for name in self.neutrals[:4])
        self.neutral_mask = sum(self.neutral_codes)
        partners = defaultdict(dict)
        for (first, last), traits in their_pairs.items():
            partners[first][last] = partners[last][first] = traits
        self.fourths = {}
        for fourth, lasts in sorted(partners.items()):
            options = (set(), set())
            for pair, menu in own_routes.items():
                if fourth in pair:
                    continue
                allowed = {
                    last: traits for last, traits in lasts.items() if last not in pair
                }
                if not allowed:
                    continue
                denied = sum(self.codes[name] for name in pair)
                available = sum(self.codes[name] for name in allowed)
                for route in menu:
                    bad = sum(
                        self.codes[name]
                        for name, traits in allowed.items()
                        if not covers(route, traits)
                    )
                    if bad.bit_count() <= 4:
                        options[route[0] == "side"].add((denied, available, bad))
            modes = tuple(
                tuple(sorted(group, key=lambda x: x[2].bit_count()))
                for group in options
            )
            self.fourths[self.codes[fourth]] = (
                sum(self.codes[name] for name in lasts),
                *modes,
            )
        # First test the fourth picks with the fewest potential responses.
        self.obligations = sorted(
            self.fourths.items(), key=lambda x: min(len(x[1][1]), len(x[1][2]))
        )

    @staticmethod
    def surviving_pairs(menu, blocked):
        for pair, available, bad in menu:
            if not pair & blocked and available & ~blocked and not bad & ~blocked:
                yield pair

    def has_both(self, river, side, blocked):
        river_pairs = self.surviving_pairs(river, blocked)
        first = next(river_pairs, None)
        if first is None:
            return False
        side_pairs = self.surviving_pairs(side, blocked)
        if not self.separate_pairs:
            return next(side_pairs, None) is not None
        for second in side_pairs:
            if first != second:
                return True
            return any(pair != first for pair in river_pairs) or any(
                pair != first for pair in side_pairs
            )
        return False

    def terminal(self, blocked):
        any_fourth = False
        for fourth, (lasts, river, side) in self.obligations:
            if blocked & fourth or not lasts & ~blocked:
                continue
            any_fourth = True
            if not self.has_both(river, side, blocked):
                return False
        return any_fourth

    def counter_fourth(self, banned):
        blocked = sum(self.codes.get(name, 0) for name in banned)
        for fourth, (lasts, river, side) in self.obligations:
            if blocked & fourth or not lasts & ~blocked:
                continue
            if not self.has_both(river, side, blocked):
                return next(name for name, code in self.codes.items() if code == fourth)
        return None

    def choices(self, blocked):
        # The outcome sees how many neutral bans are used, not their names.
        # Use the next distinct representative to preserve legal action order.
        neutral_count = (blocked & self.neutral_mask).bit_count()
        if neutral_count < len(self.neutral_codes):
            yield self.neutral_codes[neutral_count]
        yield from (code for code in self.relevant_codes if not code & blocked)

    def solve(self, want_trace=False):
        """Return the minimax result and optionally one play under optimal choices."""

        @lru_cache(maxsize=None)
        def play(blocked, left):
            if left == 0:
                return self.terminal(blocked)
            # F acts with 3 or 1 remaining bans and needs one good response.
            # S acts with 4 or 2 remaining and may choose any legal ban.
            if left % 2:
                return any(
                    play(blocked | code, left - 1) for code in self.choices(blocked)
                )
            return all(play(blocked | code, left - 1) for code in self.choices(blocked))

        result = play(0, 4)
        trace = []
        if want_trace:
            state = 0
            for left in (4, 3, 2, 1):
                code = next(
                    code
                    for code in self.choices(state)
                    if play(state | code, left - 1) == result
                )
                state |= code
                trace.append(
                    next(name for name, bit in self.codes.items() if bit == code)
                )
        return result, trace, play.cache_info().currsize


class Experiment:
    def __init__(
        self,
        *,
        minimum=2,
        senior=False,
        sequential=True,
        ambessa=True,
        jax=True,
        separate_pairs=False,
        additions=(),
        xin=False,
        shove=True,
        prefix=None,
    ):
        games = snapshot(DEFAULT)
        games[-1] = games[-1][:10] if prefix is None else list(prefix)
        self.games = games
        self.free = roster("26.11") - validate(games) - set(games[-1])
        self.ours = frozenset(picks(games[-1], "F"))
        self.theirs = frozenset(picks(games[-1], "S"))
        self.tags = {name: set(traits) for name, traits in TAGS.items()}
        for name, included in (("Ambessa", ambessa), ("Jax", jax), ("Xin Zhao", xin)):
            if included:
                self.tags[name].add("start")
        if not shove:
            self.tags["Taliyah"].discard("reset")
        self.sequential = sequential
        self.separate_pairs = separate_pairs
        observed = pools(minimum=minimum, senior=senior)
        for seat, role, champion in additions:
            if champion not in self.free:
                raise ValueError("Only add an available champion")
            observed[seat][role].append(champion)
        self.us = self.by_third(self.ours, observed["F"])
        self.them = self.by_third(self.theirs, observed["S"])

    def by_third(self, locked, role_pools):
        options = defaultdict(list)
        for lineup in lineups(locked, role_pools, self.free):
            for name in set(lineup) - locked:
                options[name].append(lineup)
        return dict(sorted(options.items()))

    def branch(self, opener, third):
        return Branch(
            (lineup for lineup in self.us[opener] if third not in lineup),
            (lineup for lineup in self.them[third] if opener not in lineup),
            self.ours | {opener},
            self.theirs | {third},
            self.free - {opener, third},
            self.tags,
            sequential=self.sequential,
            separate_pairs=self.separate_pairs,
        )

    def replies(self, opener):
        return tuple(
            third
            for third, lineups in self.them.items()
            if third != opener and any(opener not in lineup for lineup in lineups)
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--opener")
    parser.add_argument("--third")
    parser.add_argument("--stop-on-failure", action="store_true")
    parser.add_argument("--senior", action="store_true")
    parser.add_argument("--simultaneous", action="store_true")
    parser.add_argument("--no-ambessa", action="store_true")
    parser.add_argument("--no-jax", action="store_true")
    parser.add_argument("--xin-start", action="store_true")
    parser.add_argument("--no-shove", action="store_true")
    parser.add_argument("--zyra", action="store_true")
    parser.add_argument("--poppy", choices=("top", "jungle", "both"))
    parser.add_argument(
        "--separate-pairs",
        action="store_true",
        help="Require the river and side plans to use different final champion pairs.",
    )
    args = parser.parse_args()
    added = []
    if args.zyra:
        added.append(("F", "Jungle", "Zyra"))
    for role in ("Top", "Jungle"):
        if args.poppy in ("both", role.lower()):
            added.append(("S", role, "Poppy"))
    study = Experiment(
        additions=added,
        xin=args.xin_start,
        shove=not args.no_shove,
        senior=args.senior,
        sequential=not args.simultaneous,
        ambessa=not args.no_ambessa,
        jax=not args.no_jax,
        separate_pairs=args.separate_pairs,
    )
    if args.opener is not None and args.opener not in study.us:
        parser.error("Choose a supported Cloud9 third pick.")
    if args.third is not None and args.opener is None:
        parser.error("--third requires --opener.")
    print(json.dumps({"openers": list(study.us), "free": len(study.free)}), flush=True)
    for opener in [args.opener] if args.opener else study.us:
        replies = study.replies(opener)
        if args.third and args.third not in replies:
            parser.error("Choose a supported Team Liquid third pick.")
        cases = {}
        for third in [args.third] if args.third else replies:
            branch = study.branch(opener, third)
            wins, trace, states = branch.solve(want_trace=True)
            cases[third] = dict(
                holds=wins,
                bans=trace,
                fourth=branch.counter_fourth(trace),
                states=states,
            )
            if not wins and args.stop_on_failure:
                break
        print(
            json.dumps({"opener": opener, "replies": len(replies), "checked": cases}),
            flush=True,
        )


if __name__ == "__main__":
    main()
