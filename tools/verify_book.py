"""Verify a turn-12 preparation book independently of the live book solver.

Run python3 -m tools.verify_book from the repository root.
"""

import argparse
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import combinations
import json
from time import perf_counter

from metis.catalog import CHAMPIONS
from metis.draft import completions, picks, snapshot
from metis.lab import DEFAULT, context
from metis.search import _plans, evaluate, features


def bit_indices(mask):
    while mask:
        low = mask & -mask
        yield low.bit_length() - 1
        mask ^= low


class Verification:
    def __init__(self, opponent_minimum, veto):
        games = snapshot(DEFAULT)
        games[-1] = games[-1][:12]
        edits = {"F": {"Top": {"Twisted Fate": False}}} if veto else {}
        state = context(dict(games=games, opponentMinimum=opponent_minimum, edits=edits))
        if state["first"] != "Cloud9":
            raise ValueError("This verifier requires the Cloud9 first-pick opening.")
        self.state = state
        self.veto = veto
        denied = set(state["locked"]).union(games[-1])
        opened = {seat: picks(games[-1], seat) for seat in "FS"}
        ends = {
            seat: completions(opened[seat], state["pools"][seat], denied)
            for seat in "FS"
        }
        self.plans = [
            plan
            for plan in _plans(opened["F"], ends["F"], state["scouts"]["F"]["counts"], state["tags"])
            if (
                plan["features"]["start"] >= 2 and plan["features"]["zone"]
                if plan["mode"] == "river"
                else plan["solo"] and plan["mover"] and plan["holder"]
            )
        ]
        relevant = set.union(
            {c for plan in self.plans for c in plan["pair"]},
            {c for pair in ends["S"] for c in pair},
        )
        self.names = sorted(relevant)
        self.filler = sorted(set(CHAMPIONS) - set(state["unreleased"]) - denied - relevant)
        # Bans outside the modeled plan and reply pools are interchangeable.
        # At most four distinct such bans fit into the four remaining turns.
        self.bans = [1 << i for i in range(len(self.names) + min(4, len(self.filler)))]
        flags = {c: 1 << i for i, c in enumerate(self.names)}
        self.plan_masks = [flags[x] | flags[y] for x, y in (p["pair"] for p in self.plans)]
        finals = defaultdict(dict)
        for x, y in ends["S"]:
            profile = features([*opened["S"], x, y], state["tags"])
            finals[flags[x]][flags[y]] = profile
            finals[flags[y]][flags[x]] = profile
        self.enemy_pairs = tuple(flags[x] | flags[y] for x, y in ends["S"])
        self.fourths = []
        for fourth, options in sorted(finals.items()):
            available = sum(options)
            matrix = []
            for index, (plan, blocked) in enumerate(zip(self.plans, self.plan_masks)):
                if fourth & blocked:
                    continue
                good, bad = 0, 0
                for final, profile in options.items():
                    if final & blocked:
                        continue
                    if sum(evaluate(plan["mode"], plan["features"], profile,
                                    solo=bool(plan["solo"]), clear=plan["clear"])) >= 3:
                        good |= final
                    else:
                        bad |= final
                if good:
                    matrix.append((blocked, good, bad, 1 << index))
            self.fourths.append((fourth, available, matrix))
        groups = defaultdict(int)
        modes = defaultdict(int)
        for i, p in enumerate(self.plans):
            groups[p["pair"]] |= 1 << i
            modes[p["mode"]] |= 1 << i
        self.groups = tuple(groups.values())
        self.legal = lru_cache(None)(self.legal)
        self.leaf = lru_cache(None)(self.leaf)
        self.modes = dict(modes)
        self.counts = dict(
            allyPairs=len(ends["F"]), opponentPairs=len(ends["S"]),
            opponentFourthPicks=len(finals), eligiblePlans=len(self.plans),
            eligiblePlansByMode={mode: mask.bit_count() for mode, mask in sorted(modes.items())},
            relevantBans=len(self.names), interchangeableBans=len(self.filler),
        )

    def moves(self, removed, depth):
        # At each depth admit one canonical filler, if any remain.
        relevant = len(self.names)
        fillers_used = depth - (removed & ((1 << relevant) - 1)).bit_count()
        return (
            removed | ban
            for ban in self.bans[:relevant + fillers_used + 1]
            if not removed & ban
            and self.legal(removed | ban)
        )

    def legal(self, removed):
        return any(not removed & pair for pair in self.enemy_pairs)

    def leaf(self, removed):
        rows = []
        for fourth, available, matrix in self.fourths:
            if fourth & removed or not available & ~removed:
                continue
            row = 0
            for pair, good, bad, plan in matrix:
                if not pair & removed and good & ~removed and not bad & ~removed:
                    row |= plan
            rows.append((fourth, row))
        return tuple(rows)

    def check(self, book, before_fourth=False):
        """Return whether the book wins and the first losing opening ban."""
        @lru_cache(None)
        def wins(removed, depth):
            if depth == 4:
                rows = self.leaf(removed)
                if before_fourth:
                    # Pick one champion pair now. The mode can still react to S4.
                    return any(all(group & book & row for _, row in rows) for group in self.groups)
                return all(row & book for _, row in rows)
            children = (wins(child, depth + 1) for child in self.moves(removed, depth))
            return all(children) if depth % 2 == 0 else any(children)

        for child in self.moves(0, 0):
            if not wins(child, 1):
                i = child.bit_length() - 1
                name = self.names[i] if i < len(self.names) else self.filler[0]
                return False, name
        return True, None

    def minimum(self):
        """Test every smaller book and count every minimum-size witness."""
        all_plans = sum(self.modes.values())
        passes, first_attack = self.check(all_plans)
        if not passes:
            return [], [], first_attack
        sizes = []
        for size in range(1, len(self.plans) + 1):
            books = []
            tested = 0
            for members in combinations(range(len(self.plans)), size):
                book = sum(1 << i for i in members)
                tested += 1
                if self.check(book)[0]:
                    books.append(book)
            sizes.append(dict(size=size, tested=tested, winning=len(books)))
            if books:
                return books, sizes, None
        raise RuntimeError("Unlimited plans passed but no finite book was found.")

    def result(self):
        start = perf_counter()
        books, sizes, first_attack = self.minimum()
        book = books[0] if books else 0
        necessary = book
        side_counts = Counter()
        for winner in books:
            necessary &= winner
            side_counts[(winner & self.modes.get("side", 0)).bit_count()] += 1
        all_plans = sum(self.modes.values())
        mode_checks = {
            mode: self.check(self.modes.get(mode, 0))
            for mode in ("river", "side")
        }
        fixed, fixed_attack = self.check(all_plans, before_fourth=True)
        return dict(
            **self.counts,
            replay=self.state["id"],
            cutoff=self.state["before"],
            opponent=self.state["scouts"]["S"]["team"],
            opponentMinimum=self.state["opponentMinimum"],
            vetoTwistedFateTop=self.veto,
            publicOpening=self.state["games"][-1],
            priorSeriesLocks=self.state["locked"],
            minimum=book.bit_count() if books else None,
            book=[
                dict(pair=self.plans[i]["pair"], mode=self.plans[i]["mode"],
                     solo=self.plans[i]["solo"], mover=self.plans[i]["mover"],
                     holder=self.plans[i]["holder"], mapping=self.plans[i]["mapping"])
                for i in bit_indices(book)
            ],
            sidePlanCountsInMinimumBooks=dict(sorted(side_counts.items())),
            sharedByAllMinimumBooks=[
                dict(pair=self.plans[i]["pair"], mode=self.plans[i]["mode"])
                for i in bit_indices(necessary)
            ],
            singleMode={mode: passes for mode, (passes, _) in mode_checks.items()},
            fixedPairBeforeFourth=fixed,
            losingFirstBans=dict(
                unlimited=first_attack,
                fixedPairBeforeFourth=fixed_attack,
                **{mode: attack for mode, (_, attack) in mode_checks.items()},
            ),
            exhaustivelyTested=sizes,
            scoredCompressedBanSets=self.leaf.cache_info().currsize,
            seconds=round(perf_counter() - start, 3),
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--opponent-minimum", type=int, choices=(1, 2), default=2)
    parser.add_argument("--veto-twisted-fate-top", action="store_true")
    args = parser.parse_args()
    print(json.dumps(Verification(args.opponent_minimum, args.veto_twisted_fate_top).result(),
                     indent=2))


if __name__ == "__main__":
    main()
