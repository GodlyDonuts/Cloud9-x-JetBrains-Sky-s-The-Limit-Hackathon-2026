"""Minimize added opponent role approvals that break a frozen turn-12 book."""

import argparse
import json
from collections import defaultdict
from functools import lru_cache
from itertools import combinations
from pathlib import Path

from .book_audit import CONTRACT, DESTINATION as BOOK_AUDIT, TARGET
from .catalog import ROLES
from .patches import roster
from .draft import completions, picks, snapshot, validate
from .lab import context
from .playbook import meets, subbits
from .search import _plans, evaluate, features

DESTINATION = Path(__file__).parent / "public" / "faults.json"
GOALS = ("fixedFree", "fixedTargeted", "reoptimized")


def opening(code):
    games = snapshot(code)
    games[-1] = games[-1][:12]
    config = dict(id=code, games=games)
    return context(config), context(dict(config, opponentMinimum=1))


def requirements(base, wide):
    """Map each opponent pair to its least approval masks, allowing role flex."""
    prefix = base["games"][-1]
    taken = set(base["locked"]).union(prefix)
    approvals = tuple(
        (role, name)
        for role in ROLES
        for name in sorted(set(wide["pools"]["S"][role]) - set(base["pools"]["S"][role]) - taken)
    )
    codes = {a: 1 << i for i, a in enumerate(approvals)}
    pairs = completions(picks(prefix, "S"), wide["pools"]["S"], taken)
    required = {}
    for pair, mappings in sorted(pairs.items()):
        masks = {sum(codes.get(edge, 0) for edge in mapping.items()) for mapping in mappings}
        required[pair] = tuple(m for m in sorted(masks) if not any(m != n and m & n == n for n in masks))
    return approvals, required


class FaultWindow:
    """Use one indexed universe for every added approval set at this opening."""

    def __init__(self, base, wide, frozen):
        self.base = base
        self.approvals, self.required = requirements(base, wide)
        prefix = base["games"][-1]
        self.taken = set(base["locked"]).union(prefix)
        self.opponent_picks = picks(prefix, "S")
        ours = picks(prefix, "F")
        mine = completions(ours, base["pools"]["F"], self.taken)
        self.cards = tuple(
            p
            for p in _plans(
                ours,
                mine,
                base["scouts"]["F"]["counts"],
                base["tags"],
                base["rejoin"],
                base["sequential"],
            )
            if meets(p, CONTRACT)
        )
        fixed = {(tuple(card["pair"]), card["mode"]) for card in frozen}
        self.fixed = tuple(i for i, p in enumerate(self.cards) if (p["pair"], p["mode"]) in fixed)
        if len(self.fixed) != len(frozen):
            raise ValueError("The archived cards must match the frozen opening.")
        self.names = sorted(set().union(*self.required, *(p["pair"] for p in self.cards)))
        self.codes = {c: 1 << i for i, c in enumerate(self.names)}
        self.neutral = sorted(roster(base["patch"]) - set(self.names) - self.taken)
        if len(self.neutral) < 4:
            raise ValueError("Need four distinct neutral representatives.")
        self.bans = [sum(bits) for k in range(5) for bits in combinations(self.codes.values(), k)]
        self.index = {ban: i for i, ban in enumerate(self.bans)}
        self.width = (len(self.bans) + 7) // 8
        self.all = (1 << len(self.bans)) - 1
        blocked = [bytearray(self.width) for _ in self.names]
        for i, ban in enumerate(self.bans):
            for bit in subbits(ban):
                blocked[bit.bit_length() - 1][i >> 3] |= 1 << (i & 7)
        self.free = {
            name: self.all ^ int.from_bytes(b, "little") for name, b in zip(self.names, blocked)
        }
        self.pair_free = {p: self.free[p[0]] & self.free[p[1]] for p in self.required}
        self.available = [self.free[p["pair"][0]] & self.free[p["pair"][1]] for p in self.cards]
        self.base_pairs = tuple(p for p, masks in self.required.items() if masks == (0,))
        self.optional = tuple(p for p, masks in self.required.items() if masks != (0,))
        self.pair_effect = [defaultdict(int) for _ in self.approvals]
        self.clauses = defaultdict(int)
        for i, pair in enumerate(self.optional):
            for m in self.required[pair]:
                self.clauses[m] |= 1 << i
        for m, bits in self.clauses.items():
            i = m.bit_length() - 1
            self.pair_effect[i][m ^ (1 << i)] |= bits
        self.by_fourth = defaultdict(list)
        for pair in self.required:
            for fourth in pair:
                self.by_fourth[fourth].append(pair)
        tags = base["tags"]
        self.good = {}
        for pair in self.required:
            f = features(self.opponent_picks + list(pair), tags)
            self.good[pair] = sum(
                1 << i
                for i, card in enumerate(self.cards)
                if set(pair).isdisjoint(card["pair"])
                and sum(evaluate(card["mode"], card["features"], f, clear=card["clear"])) >= TARGET
            )
        self.allowed = {
            fourth: sum(1 << i for i, card in enumerate(self.cards) if fourth not in card["pair"])
            for fourth in self.by_fourth
        }
        self.selected = sum(1 << i for i in self.fixed)
        menu = {c for i in self.fixed for c in self.cards[i]["pair"]}
        self.passive = self.all
        for names in combinations(menu, 3):
            self.passive &= self.free[names[0]] | self.free[names[1]] | self.free[names[2]]
        self.base_masks = {}
        for fourth, pairs in self.by_fourth.items():
            self.base_masks[fourth] = self.components(fourth, [p for p in pairs if p in self.base_pairs])
        self.base_alive = 0
        self.base_leaves = {}
        for fourth, components in self.base_masks.items():
            self.base_alive |= components[0]
            self.base_leaves[fourth] = self.fourth_outcome(fourth, components, components, ())
        self.base_terminal = tuple(
            self.intersect(outcome[i] for outcome in self.base_leaves.values()) for i in range(2)
        )
        self.moves = (0, *self.codes.values())
        self.children = lru_cache(maxsize=None)(self.children)

    def intersect(self, masks):
        result = self.all
        for mask in masks:
            result &= mask
        return result

    def pair_mask(self, approvals):
        """A subset activates each pair once, even when several mappings qualify."""
        flags = 0
        for bit in subbits(approvals):
            for previous, pairs in self.pair_effect[bit.bit_length() - 1].items():
                if approvals & previous == previous:
                    flags |= pairs
        return flags

    def components(self, fourth, pairs, initial=None):
        need, g, b = initial or (0, [0] * len(self.cards), [0] * len(self.cards))
        good, bad = g.copy(), b.copy()
        for pair in pairs:
            free = self.pair_free[pair]
            need |= free
            for bit in subbits(self.good[pair]):
                idx = bit.bit_length() - 1
                good[idx] |= free
            last = pair[0] if pair[1] == fourth else pair[1]
            harms = self.allowed[fourth] & ~self.good[pair]
            for bit in subbits(harms):
                idx = bit.bit_length() - 1
                if last not in self.cards[idx]["pair"]:
                    bad[idx] |= free
        return need, good, bad

    def fourth_outcome(self, fourth, must, possible, optional):
        """Lower bound on safe terminal sets over an interval of pair families.

        A possibly reachable S4 needs a robust card for each possible last.
        The card may rely on that particular pair existing or on a known pair.
        """
        _, good, _ = must
        need, _, bad = possible
        answers = 0
        fixed_answers = 0
        safe_card = [0] * len(self.cards)
        for bit in subbits(self.allowed[fourth]):
            i = bit.bit_length() - 1
            safe_card[i] = self.available[i] & ~bad[i]
            new = safe_card[i] & good[i]
            answers |= new
            if bit & self.selected:
                fixed_answers |= new
        possible_fixed = possible_all = self.all
        for pair in optional:
            recover_fixed = fixed_answers
            recover_all = answers
            free = self.pair_free[pair]
            if not free & ~(recover_all & recover_fixed):
                continue
            for bit in subbits(self.good[pair]):
                recover_all |= safe_card[bit.bit_length() - 1]
                if bit & self.selected:
                    recover_fixed |= safe_card[bit.bit_length() - 1]
            possible_all &= ~free | recover_all
            possible_fixed &= ~free | recover_fixed
        trivial = self.all ^ need
        must_need = must[0]
        return (
            (fixed_answers | trivial | (possible_fixed & ~must_need)),
            (answers | trivial | (possible_all & ~must_need)),
        )

    def children(self, blocked):
        return tuple((blocked | m, self.index[blocked | m]) for m in self.moves if not blocked & m)

    @staticmethod
    def present(bits, i):
        return bits[i >> 3] >> (i & 7) & 1

    def winning(self, safe, must_alive, possible_alive):
        """Minimax. For intervals accept only Cloud9 actions known to be legal."""
        good = safe.to_bytes(self.width, "little")
        live = possible_alive.to_bytes(self.width, "little")
        required = live if must_alive == possible_alive else must_alive.to_bytes(self.width, "little")

        def certifies_action(previous, i):
            # Neutral bans preserve the currently active pairs. A material
            # Cloud9 ban needs at least one known surviving pair.
            return previous == self.bans[i] or self.present(required, i)

        @lru_cache(maxsize=None)
        def last(blocked):
            return any(
                self.present(good, i) and certifies_action(blocked, i) for _, i in self.children(blocked)
            )

        @lru_cache(maxsize=None)
        def enemy(blocked):
            return all(not self.present(live, i) or last(after) for after, i in self.children(blocked))

        for first, i in self.children(0):
            if self.present(live, i) and not any(
                certifies_action(first, j) and enemy(after) for after, j in self.children(first)
            ):
                return False
        return True

    def terminal(self, must_mask, possible_mask):
        must_added = {self.optional[bit.bit_length() - 1] for bit in subbits(must_mask)}
        by_fourth = defaultdict(list)
        for bit in subbits(possible_mask):
            pair = self.optional[bit.bit_length() - 1]
            for c in pair:
                by_fourth[c].append(pair)
        must_alive = possible_alive = self.base_alive
        if not by_fourth:
            return (*self.base_terminal, must_alive, possible_alive)
        fixed = self.intersect((v[0] for c, v in self.base_leaves.items() if c not in by_fourth))
        all_cards = self.intersect((v[1] for c, v in self.base_leaves.items() if c not in by_fourth))
        for fourth, pairs in by_fourth.items():
            base = self.base_masks[fourth]
            definite = [p for p in pairs if p in must_added]
            possible = self.components(fourth, pairs, base)
            must = possible if must_mask == possible_mask else self.components(fourth, definite, base)
            new_fixed, new_all = self.fourth_outcome(
                fourth, must, possible, [p for p in pairs if p not in must_added]
            )
            fixed &= new_fixed
            all_cards &= new_all
            must_alive |= must[0]
            possible_alive |= possible[0]
        return fixed, all_cards, must_alive, possible_alive

    def verdicts(self, must_mask, possible_mask, goals=GOALS):
        fixed, all_cards, must_alive, possible_alive = self.terminal(must_mask, possible_mask)
        return {
            key: (
                not possible_alive & self.passive & ~fixed
                if key == "fixedFree"
                else self.winning(
                    fixed if key == "fixedTargeted" else all_cards,
                    must_alive,
                    possible_alive,
                )
            )
            for key in goals
        }

    def approval_rows(self, approvals):
        return [
            dict(
                role=self.approvals[b.bit_length() - 1][0],
                champion=self.approvals[b.bit_length() - 1][1],
            )
            for b in subbits(approvals)
        ]

    def decoded(self, blocked):
        return [self.names[b.bit_length() - 1] for b in subbits(blocked)]

    def free_line(self, blocked):
        """Put every rehearsed champion on an opponent turn."""
        held = {c for i in self.fixed for c in self.cards[i]["pair"]}
        denials = self.decoded(blocked)
        theirs = [c for c in denials if c in held]
        available = iter([c for c in denials if c not in held] + self.neutral[:4])
        theirs.extend(next(available) for _ in range(2 - len(theirs)))
        ours = [next(available), next(available)]
        return [theirs[0], ours[0], theirs[1], ours[1]]

    def targeted_line(self, safe, alive):
        """A forcing S13 and one illustrative continuation of its strategy."""
        good = safe.to_bytes(self.width, "little")
        live = alive.to_bytes(self.width, "little")

        def enemy(after_c14):
            for after, i in self.children(after_c14):
                if self.present(live, i) and not any(
                    self.present(good, j) and self.present(live, j) for _, j in self.children(after)
                ):
                    return after
            return None

        for s13, i in self.children(0):
            if not self.present(live, i):
                continue
            branch = []
            for c14, j in self.children(s13):
                if not self.present(live, j):
                    continue
                s15 = enemy(c14)
                if s15 is None:
                    break
                branch.append((c14, s15))
            else:
                c14, s15 = branch[0]
                neutral = iter(self.neutral)
                bans = [
                    next(neutral) if step == 0 else self.decoded(step)[0]
                    for step in (s13, c14 ^ s13, s15 ^ c14, 0)
                ]
                return s15, bans, len(branch)
        raise RuntimeError("A failing targeted result must have a forcing opening ban.")

    def uncovered_fourth(self, pairs, blocked, menu):
        live = defaultdict(list)
        for pair in pairs:
            if not (self.codes[pair[0]] | self.codes[pair[1]]) & blocked:
                for c in pair:
                    live[c].append(pair)
        available = [i for i in menu if self.available[i] & (1 << self.index[blocked])]
        for fourth, candidates in sorted(live.items()):
            for i in available:
                remaining = [p for p in candidates if set(p).isdisjoint(self.cards[i]["pair"])]
                if remaining and all(self.good[p] & (1 << i) for p in remaining):
                    break
            else:
                return fourth, candidates
        raise RuntimeError("A losing terminal set must have an uncovered fourth pick.")

    def forcing_bans(self, safe, alive):
        """If all prefixes are active, test forcing zero, one or two targets."""
        first_dead = ((self.all ^ alive) & -(self.all ^ alive)).bit_length() - 1
        if first_dead >= 0 and self.bans[first_dead].bit_count() < 4:
            return None
        order = sorted(self.names, key=lambda c: (-self.base["scouts"]["F"]["counts"][c], c))
        for n in range(3):
            for names in combinations(order, n):
                states = safe & alive
                for c in names:
                    states &= self.all ^ self.free[c]
                if not states:
                    return names
        return None

    def branch(self, approvals, scope, first, third):
        """Winning C14 choices and legal C16 choices after the named S15."""
        pm = self.pair_mask(approvals)
        fixed, all_cards, alive, _ = self.terminal(pm, pm)
        cards = self.fixed if scope == "fixedTargeted" else range(len(self.cards))
        material = {c for i in cards for c in self.cards[i]["pair"]}
        for pair in self.base_pairs:
            material.update(pair)
        for bit in subbits(pm):
            material.update(self.optional[bit.bit_length() - 1])
        safe = fixed if scope == "fixedTargeted" else all_cards
        occupied = self.codes[first]
        third_code = self.codes[third]
        material_codes = {self.codes[c] for c in material}

        def name(bit):
            return self.names[bit.bit_length() - 1] if bit else "Other"

        good = safe.to_bytes(self.width, "little")
        live = alive.to_bytes(self.width, "little")

        def endings(blocked):
            choices = []
            for end, i in self.children(blocked):
                c16 = blocked ^ end
                if (
                    (not c16 or c16 in material_codes)
                    and self.present(good, i)
                    and self.present(live, i)
                ):
                    choices.append(name(c16))
            return choices

        moves = []
        for after_c14, i in self.children(occupied):
            c14 = occupied ^ after_c14
            if (c14 and c14 not in material_codes) or not self.present(live, i):
                continue
            if not all(
                not self.present(live, j) or endings(after_s15)
                for after_s15, j in self.children(after_c14)
            ):
                continue
            after_s15 = after_c14 | third_code
            moves.append(
                dict(
                    ban=name(c14),
                    answersSecondBan=None if after_s15 == after_c14 else endings(after_s15),
                )
            )
        return dict(
            scope=scope,
            opponentFirstBan=first,
            opponentSecondBan=third,
            cloud9FirstBans=moves,
        )

    def replay(self, approvals, goal):
        pair_mask = self.pair_mask(approvals)
        fixed, all_cards, alive, _ = self.terminal(pair_mask, pair_mask)
        options = self.fixed if goal != "reoptimized" else tuple(range(len(self.cards)))
        if goal == "fixedFree":
            failures = self.passive & alive & ~fixed
            blocked = self.bans[(failures & -failures).bit_length() - 1]
            bans = self.free_line(blocked)
            count = None
        else:
            blocked, bans, count = self.targeted_line(
                fixed if goal == "fixedTargeted" else all_cards, alive
            )
        pairs = [
            *self.base_pairs,
            *(self.optional[b.bit_length() - 1] for b in subbits(pair_mask)),
        ]
        fourth, replies = self.uncovered_fourth(pairs, blocked, options)
        assert set(bans).isdisjoint(self.taken) and len(set(bans)) == 4
        validate([*self.base["games"][:-1], [*self.base["games"][-1], *bans, fourth]])
        forced = (
            self.forcing_bans(fixed if goal == "fixedTargeted" else all_cards, alive) if count else None
        )
        return dict(
            bans=bans,
            fourth=fourth,
            possibleEnemyPairs=sorted(replies),
            cloud9FirstBanClasses=count,
            forcingBans=forced,
        )

    def single_repairs(self, approvals):
        p = self.pair_mask(approvals)
        fixed, _, alive, _ = self.terminal(p, p)
        lost = self.passive & alive & ~fixed
        if not lost:
            return []
        held = {c for i in self.fixed for c in self.cards[i]["pair"]}
        return [
            c
            for c, bit in self.codes.items()
            if c not in held
            and not lost & self.free[c]
            and all(
                not alive & (1 << j) or first == bit or alive & (1 << self.index[first | bit])
                for first, j in self.children(0)
            )
        ]


class Minimums:
    """Search in increasing fault size. Prune only universally safe intervals."""

    def __init__(self, window):
        self.window = window
        self.universe = (1 << len(window.approvals)) - 1
        self.exacts = {}
        self.bounds = {}
        self.work = {goal: dict(exactPairFamilies=0, intervalCertificates=0) for goal in GOALS}

    def exact(self, approvals):
        p = self.window.pair_mask(approvals)
        if p not in self.exacts:
            self.exacts[p] = self.window.verdicts(p, p)
        return self.exacts[p]

    def certified(self, goal, known, possible):
        must = self.window.pair_mask(known)
        may = self.window.pair_mask(possible)
        if must == may:
            return self.exact(known)[goal]
        key = must, may
        if key not in self.bounds:
            self.bounds[key] = self.window.verdicts(must, may)
        return self.bounds[key][goal]

    def search(self, goal):
        tested = set()
        certificates = 0

        def visit(known, possible, size):
            nonlocal certificates
            if not size:
                tested.add(self.window.pair_mask(known))
                if not self.exact(known)[goal]:
                    yield known
                return
            if possible.bit_count() == size:
                yield from visit(known | possible, 0, 0)
                return
            if possible.bit_count() - size >= 2 and self.certified(goal, known, known | possible):
                certificates += 1
                return
            bit = possible & -possible
            remaining = possible ^ bit
            yield from visit(known | bit, remaining, size - 1)
            yield from visit(known, remaining, size)

        result = "no-fault"
        witnesses = []
        floor = None
        if not self.exact(0)[goal]:
            result, floor, witnesses = "already-fails", 0, [0]
        elif self.certified(goal, 0, self.universe):
            certificates += 1
        else:
            for size in range(1, self.universe.bit_count() + 1):
                witnesses = list(visit(0, self.universe, size))
                if witnesses:
                    result, floor = "found", size
                    break
        self.work[goal] = dict(exactPairFamilies=len(tested), intervalCertificates=certificates)
        return result, floor, witnesses


def submasks(bits):
    subset = bits
    while True:
        yield subset
        if not subset:
            break
        subset = (subset - 1) & bits


def audit_case(row):
    base, wide = opening(row["id"])
    x = FaultWindow(base, wide, row["book"])
    search = Minimums(x)
    selected = {0, *subbits(search.universe)}
    replay_by_mask = defaultdict(set)
    checks = {}
    for goal in GOALS:
        status, size, failures = search.search(goal)
        for mask in failures:
            replay_by_mask[mask].add(goal)
            selected.update(submasks(mask))
        checks[goal] = dict(
            status=status,
            minimum=size,
            witnessCount=len(failures),
            witnesses=[x.approval_rows(m) for m in failures],
            **search.work[goal],
        )
    # Check single-approval extensions of every minimum failure for recoveries.
    # This diagnostic does not change the cardinality proof or claim exhaustiveness
    # over larger sets.
    recoveries = []
    for known, goals in sorted(replay_by_mask.items()):
        extensions = {
            goal: [known | b for b in subbits(search.universe ^ known) if search.exact(known | b)[goal]]
            for goal in GOALS
            if goal in goals
        }
        for goal, masks in extensions.items():
            for mask in masks:
                recoveries.append(
                    dict(
                        goal=goal,
                        fromApprovals=x.approval_rows(known),
                        toApprovals=x.approval_rows(mask),
                    )
                )
                selected.add(mask)

    def scenario(mask):
        verdict = search.exact(mask)
        replay = {
            goal: x.replay(mask, goal)
            for goal in GOALS
            if not verdict[goal]
            and (goal in replay_by_mask.get(mask, ()) or mask.bit_count() <= 3 and row["id"] == 77)
        }
        approvals = x.approval_rows(mask)
        branch = None
        if row["id"] == 77 and all(a["champion"] in {"K'Sante", "Anivia", "Veigar"} for a in approvals):
            branch = x.branch(mask, "reoptimized", "Ambessa", "Renekton")
        elif row["id"] == 153 and all(a["champion"] == "K'Sante" for a in approvals):
            branch = x.branch(mask, "fixedTargeted", "Galio", "Gnar")
        return dict(
            approvals=approvals,
            **verdict,
            replays=replay,
            branch=branch,
            newOpponentPairs=x.pair_mask(mask).bit_count(),
            singleBanRepairs=x.single_repairs(mask)
            if not verdict["fixedFree"] and verdict["fixedTargeted"]
            else [],
        )

    return dict(
        id=row["id"],
        opponent=row["opponent"],
        cohort=row["cohort"],
        cutoff=row["cutoff"],
        eligibleApprovals=x.approval_rows(search.universe),
        baseOpponentPairs=len(x.base_pairs),
        book=row["book"],
        checks=checks,
        scenarios=[scenario(m) for m in sorted(selected, key=lambda m: (m.bit_count(), m))],
        fullWidening=scenario(search.universe),
        recoveries=recoveries,
    )


def audit():
    reference = json.loads(BOOK_AUDIT.read_text(encoding="utf-8"))
    if reference["contract"] != CONTRACT or reference["target"] != TARGET:
        raise ValueError("Reproduce the frozen turn-12 book audit before testing its books.")
    return dict(
        schemaVersion=1,
        evidence="post-hoc-model-sensitivity",
        contract=CONTRACT,
        target=TARGET,
        baselineOpponentMinimum=2,
        widenedOpponentMinimum=1,
        playerMinimum=1,
        sources=reference["sources"],
        cases=[audit_case(row) for row in reference["cases"] if row["status"] == "book"],
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DESTINATION)
    args = parser.parse_args()
    args.output.write_text(
        json.dumps(audit(), ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
