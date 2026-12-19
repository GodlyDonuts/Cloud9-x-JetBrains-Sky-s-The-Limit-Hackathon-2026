"""Certify the minimum rehearsal count for the fixed Annie river call.

Use the published roster filter and labels. Rebuild the literal 2- and
3-seat products. Check necessary attacks with sets, independent of the JS
masks, menu optimizer, precomputed study and main Relay engine.
"""

import argparse
from collections import defaultdict
from dataclasses import replace
from itertools import combinations, permutations, product
import json
from math import comb
from pathlib import Path
import subprocess

from metis.clubs import pools
from metis.draft import picks, snapshot, validate
from metis.fifth import archive, check_roles, one_game
from metis.lab import DEFAULT
from metis.patches import roster
from metis.relay import exercise, fifth_rules, traits

K, M, X = "K'Sante", "Maokai", "Xin Zhao"
FOUR = {
    (*zip(("Gnar", "Jax", "Kennen"), order), (K, "Nidalee"))
    for order in permutations(("Ambessa", "Malphite", "Skarner"))
}
FIVE = (
    ("Jax", "Malphite"),
    ("Gnar", "Skarner"),
    ("Ambessa", "Naafiri"),
    ("Jayce", "Sejuani"),
    (K, "Vi"),
)


PATCH = (
    ("Ambessa", "Wukong"),
    ("Gnar", "Skarner"),
    ("Jax", "Vi"),
    ("Jayce", X),
    (K, "Naafiri"),
)
BAN = (X, "Pantheon")
REBUILD = ("Pantheon", None)
LILLIA = {
    tuple((t, "Lillia" if j == "Skarner" else j) for t, j in rows) for rows in FOUR
}
FOURS = {0: 6, 16: 282, 17: 6, 18: 216, 20: 6, 24: 240, 26: 216}


def cut_with_two(rows):
    """The first ban must hit some member of the first pair."""
    if not rows:
        return True
    for n in rows[0]:
        remaining = [set(r) for r in rows if n not in r]
        if not remaining or set.intersection(*remaining):
            return True
    return False


class Audit:
    def __init__(self, bits=0, *, edited=None):
        self.bits = bits
        rules = edited or fifth_rules(bits)
        self.tags = traits(rules)
        previous = snapshot(DEFAULT)
        ten = previous[-1][:10]
        assert picks(ten, "F") == ["Lulu", "Yunara"]
        assert picks(ten, "S") == ["Neeko", "Viktor"]
        self.free = (
            roster("26.11") - validate(previous[:-1] + [ten]) - set(ten) - {"Annie"}
        )
        allowed = pools(rules.minimum, rules.senior)
        for seat, role, name, include in rules.edits:
            assert include
            allowed[seat][role] = sorted(set(allowed[seat][role]) | {name})
        self.top, self.jungle = [
            set(allowed["F"][r]) & self.free for r in ("Top", "Jungle")
        ]
        self.opposing, self.jg, self.bot = [
            set(allowed["S"][r]) & self.free for r in ("Top", "Jungle", "Bot")
        ]
        own = product(sorted(self.top), sorted(self.jungle))
        self.cards = [r for r in own if r[0] != r[1] and self.starts(r) >= 2]
        assert "zone" in self.tags["Annie"]
        assert not self.bot & (self.top | self.jungle)
        self.ends = defaultdict(set)
        for t, j, b in product(self.opposing, self.jg, self.bot):
            if len({t, j, b}) == 3:
                for a, f, n in permutations((t, j, b)):
                    self.ends[a, f].add(n)
        self.thirds = {a for a, _ in self.ends}
        if edited is None:
            assert (
                len(self.bot) == 3 and len(self.thirds) == 25 + (bits & 3).bit_count()
            )
        self.names = self.opposing | self.jg | self.bot
        self.neutral = sorted(self.free - self.names - self.top - self.jungle)
        assert len(self.neutral) >= 4
        self.profile = {
            r: (self.starts(r), self.credits(r, "reach")) for r in self.cards
        }
        self.foes = {
            (a, f, n): (
                self.denials((a, f, n), "reset"),
                self.denials((a, f, n), "anchor"),
            )
            for (a, f), lasts in self.ends.items()
            for n in lasts
        }

    def credits(self, r, job):
        return sum(job in self.tags[n] for n in (*r, "Annie", "Lulu", "Yunara"))

    def starts(self, r):
        return self.credits(r, "start")

    def denials(self, r, job):
        return sum(job in self.tags[n] for n in (*r, "Neeko", "Viktor"))

    def win(self, pair, a, f, n):
        if a in pair or f in pair or n in pair:
            return False
        start, reach = self.profile[pair]
        reset, anchor = self.foes[a, f, n]
        return start > reset or reach > anchor

    def check_forks(self):
        """Any four need two different lines with a Liquid-playable top.

        With only one such top row, fix its name and kill it. A triple of
        fourths with three bot lasts forces one threat through any two bans.
        """
        assert len(self.opposing) > 4 and len(self.jg) > 4
        for t in (self.top & self.opposing) | {None}:
            if t == K:
                a, bans, forks = K, {"Kennen", "Pantheon"}, {M, "Poppy", X}
            else:
                a, bans, forks = (
                    M,
                    {"Kennen", t or self.neutral[0]},
                    {K, "Poppy", "Gragas"},
                )
            assert bans <= self.free and not bans & (self.bot | forks | {a})
            for f in forks:
                assert self.ends[a, f] == self.bot
                for r in self.cards:
                    if r[0] in self.opposing and r[0] != t or not bans.isdisjoint(r):
                        continue
                    assert not any(self.win(r, a, f, n) for n in self.bot)
        # Take a shared jungle and a top in another row. The other
        # two bans never need to target a bot. If Cloud9 bans the
        # intended fourth itself, some other jungler is still available.
        assert not (self.top & self.opposing) & (self.jungle & self.jg)

    def candidates(self):
        self.check_forks()
        unshared = [r for r in self.cards if r[1] not in self.jg]
        assert len(unshared) >= 4
        # K'Sante 12 denies Cloud9 that champion. Only disjoint replies
        # that beat some double-reset ending could help. The other side
        # is given the benefit of the most favorable last in all cases.
        fork = {M, X, "Poppy"}
        assert not (self.top | {r[1] for r in unshared}) & fork
        relevant = {
            r
            for r in unshared
            if any(self.win(r, K, f, n) for f in fork for n in self.ends[K, f])
        }
        survivors = []
        through = 0
        for rows in combinations(unshared, 4):
            hard = [r for r in rows if r in relevant]
            if cut_with_two(hard):
                continue
            through += 1
            # Taking one shared top immediately denies all rows containing
            # it. Two bans can never exhaust the alternative jungles.
            steals = self.opposing & set().union(*rows)
            if any(cut_with_two([r for r in rows if n not in r]) for n in steals):
                continue
            survivors.append(rows)
        return dict(
            total=comb(len(self.cards), 4),
            remaining=comb(len(unshared), 4),
            live=through,
            valid=survivors,
        )

    def protected(self, rows, targets=BAN):
        """Stronger test than one successful ban pair for the upper bound."""
        assert len(set().union(*rows)) == len(rows) * 2
        fixed = set(targets)
        assert fixed.isdisjoint(set().union(*rows))
        minimum = len(rows)
        for (a, f), lasts in self.ends.items():
            available = 0
            for r in rows:
                if r not in self.cards or a in r or f in r:
                    continue
                rest = lasts - set(r)
                if len(rest - fixed) >= 3 and all(self.win(r, a, f, n) for n in rest):
                    available += 1
            minimum = min(minimum, available)
        return minimum

    def responses(self, rows, third, fourth):
        """The pair is locked before the last pick, not chosen separately for each last.

        A ban can erase a counterexample, but cannot improve a matchup. Cache
        the remaining legal last picks and the subset that beat each pair.
        """
        pool = self.ends[third, fourth]
        answers = []
        for pair in rows:
            if third in pair or fourth in pair:
                continue
            lasts = pool.difference(pair)
            losing = {n for n in lasts if not self.win(pair, third, fourth, n)}
            answers.append((pair, lasts, losing))
        return answers

    def literal(self, rows, targets=BAN):
        """Walk the actual ban order. Decode only distinct (12, banned) sets."""
        assert all(r in self.cards for r in rows)
        attack = set().union(*rows)
        assert attack.isdisjoint(targets)
        count = groups = 0
        for a in sorted(self.thirds):
            free = self.free - {a}
            fourths = {
                f: (pool, self.responses(rows, a, f))
                for (third, f), pool in self.ends.items()
                if third == a
            }
            relevant = attack.union(fourths, *(pool for pool, _ in fourths.values()))
            trials = {}
            for b in free:
                c = next(
                    n for n in [targets[0], *self.neutral[:4]] if n in free and n != b
                )
                # Only the next Liquid ban can change which target is available.
                choices = dict.fromkeys([targets[1], *self.neutral[:4]])
                first, backup, *_ = (
                    n for n in choices if n in free and n not in (b, c)
                )
                for d in free - {b, c}:
                    e = first if d != first else backup
                    bans = frozenset((b, c, d, e))
                    assert len(bans) == 4
                    trials.setdefault(bans & relevant, bans)
                    count += 1
            for bans in trials.values():
                has_fourth = False
                for f, (pool, answers) in fourths.items():
                    if f in bans or pool <= bans:
                        continue
                    has_fourth = True
                    for pair, lasts, losing in answers:
                        if (
                            bans.isdisjoint(pair)
                            and not lasts <= bans
                            and losing <= bans
                        ):
                            break
                    else:
                        raise AssertionError((a, bans, f, rows))
                assert has_fourth
                groups += 1
        assert count == len(self.thirds) * 140 * 138
        return count, groups


def canonical(books):
    return {frozenset(map(tuple, b)) for b in books}


def swaps(a, opening):
    """Independently list the published family's continuity alternatives."""
    if not all(pair in a.cards for pair in opening):
        return set()
    taken = set(BAN).union(*opening)
    result = set()
    for pair in a.cards:
        if not taken.isdisjoint(pair):
            continue
        rows = (*opening, pair)
        strong = sum(
            a.starts(row) == 3 and all("reset" not in a.tags[n] for n in row)
            for row in rows
        )
        if strong >= 3 and a.protected(rows) >= 3:
            result.add(pair)
    return result


def reuse(a, opening):
    """A fifth may overlap the four if every pick order has a disjoint triple.

    Only orders with exactly two safe original replies need the fifth.
    It must avoid BOTH replies in those orders. The unbanned last-pick
    pool must contain at least three names before Liquid's two bans.
    """
    if not all(pair in a.cards for pair in opening):
        return set()
    used = set().union(*opening)
    if len(used) != 8 or not used.isdisjoint(BAN):
        return set()
    candidates = {
        pair
        for pair in a.cards
        if not used.isdisjoint(pair)
        and pair not in opening
        and set(BAN).isdisjoint(pair)
    }
    needed = False
    for (third, fourth), lasts in a.ends.items():

        def safe(pair):
            rest = lasts.difference(pair)
            return len(rest.difference(BAN)) >= 3 and all(
                a.win(pair, third, fourth, last) for last in rest
            )

        live = [pair for pair in opening if safe(pair)]
        if len(live) >= 3:
            continue
        if len(live) < 2:
            return set()
        needed = True
        essential = set().union(*live)
        candidates = {p for p in candidates if essential.isdisjoint(p) and safe(p)}
        if not candidates:
            break
    # If the four already pass, a repeated champion adds no coverage.
    return candidates if needed else set()


def count_five(a):
    """Enumerate only the stated sufficient family, without client DP."""
    grouped = defaultdict(list)
    for t, j in a.cards:
        if {X, "Pantheon"} & {t, j}:
            continue
        hard = a.starts((t, j)) == 3 and all("reset" not in a.tags[n] for n in [t, j])
        grouped[t].append((j, hard))
    teams = list(grouped)

    def count(i, taken, remaining, must):
        if not remaining:
            return 1
        options = 0
        for h in range(i, len(teams) - remaining + 1):
            top = teams[h]
            if top in taken:
                continue
            for jungle, strong in grouped[top]:
                if jungle in taken or remaining == must and not strong:
                    continue
                options += count(
                    h + 1, taken | {top, jungle}, remaining - 1, must - strong
                )
        return options

    return count(0, set(), 5, 3)


def check_floor(a, info, floor, pairs=PATCH):
    """At K'Sante, ban Ambessa and Gnar. If C9 denies Xin themselves,
    two possible fourths remain. Either way no pair except Jax/Vi can
    save an unlimited list at this floor. Even allow the best bot last.
    """
    assert {"Ambessa", "Gnar"}.issubset(a.free)
    counts = info["pairs"]

    def appearances(pair, key):
        return counts.get("|".join(pair), {}).get(key, 0)

    assert a.protected(pairs, REBUILD) >= 3
    assert min(appearances(r, "prior") for r in pairs) == floor
    assert min(appearances(r, "priorBoard") for r in pairs) == 1
    for banned in (set(), {X}, {X, M}, {X, "Poppy"}):
        fourth = next(n for n in [X, M, "Poppy"] if n not in banned)
        assert a.ends[K, fourth] == a.bot
        # Other C9 bans can only remove rows and bot alternatives.
        possible = [
            r
            for r in a.cards
            if set(r).isdisjoint(banned | {"Gnar", "Ambessa"})
            and any(a.win(r, K, fourth, n) for n in a.bot)
        ]
        assert [r for r in possible if appearances(r, "prior") >= floor] == [
            ("Jax", "Vi")
        ]
        assert not any(appearances(r, "withCore") for r in possible)
        assert appearances(("Jax", "Vi"), "prior") == floor
        assert appearances(("Jax", "Vi"), "priorBoard") == 1


def wide(bits, exceptions, strip=()):
    rules = fifth_rules(bits)
    edits = tuple((r["seat"], r["role"], r["name"], True) for r in exceptions)
    changed = replace(rules, edits=rules.edits + edits, strip=strip)
    _, orders = check_roles(exercise(changed))
    a = Audit(bits, edited=changed)
    assert len(a.ends) == orders
    return a


def deny_other_exceptions(a):
    """A take in one row and a compatible take in a second lose at once.
    Divide the rows that beat some Maokai fork by those two ways to steal.
    """
    assert a.bot == {"Corki", "Ezreal", "Senna"}
    shared = a.opposing | a.jg
    for t, j in product(a.opposing, a.jg):
        if t != j:
            assert a.ends[t, j] == a.ends[j, t] == a.bot
    for name in shared:
        assert (
            sum(k == name and lasts == a.bot for (k, _), lasts in a.ends.items()) >= 5
        )

    def viable(first, fourths):
        for f in fourths:
            assert a.ends[first, f] == a.bot
        return {
            r
            for r in a.cards
            if any(a.win(r, first, f, n) for f in fourths for n in a.bot)
        }

    forks = {"Gragas", K, "Poppy"}
    useful = viable(M, forks)
    assert all(a.starts(r) == 3 for r in useful)
    # No shared jungle, or no shared top. In either case two bans suffice.
    assert {j for _, j in useful if j not in a.jg} == {"Ambessa", "Malphite"}
    assert {t for t, _ in useful if t not in a.opposing} == {"Kennen", "Galio"}
    assert not {"Ambessa", "Malphite", "Kennen", "Galio"} & (forks | a.bot | {M})
    # Otherwise both can be stolen in the SAME row only. All other
    # rows avoid both Liquid roles because Poppy is also a top.
    unshared = {r for r in useful if shared.isdisjoint(r)}
    assert {j for _, j in unshared} == {"Malphite"}
    # If the shared row cannot be hit without spending one of the
    # three threats, both members must be protected by the fork.
    assert {r for r in useful if set(r) <= forks} == {(K, "Poppy")}
    # Take K'Sante instead, denying that last exception. Keep three
    # fourths open. A second reach against Xin Zhao matters here.
    other = {M, "Poppy", X}
    rest = {r for r in viable(K, other) if shared.isdisjoint(r)}
    cover = {"Malphite", "Kha'Zix"}
    assert {j for _, j in rest} == cover
    assert not cover & (other | a.bot | {K})


def verify_exceptions():
    rows = one_game(exercise(fifth_rules(0)))
    own = [r for r in rows if r["seat"] == "F" and r["name"] != "Lillia"]
    away = [r for r in rows if r["seat"] == "S" and r["name"] != "Skarner"]
    assert (len(own), len(away)) == (15, 20)
    # Include ALL other additions together. Check their exact union and
    # each single addition. Smaller role pools could also remove a last.
    # In the intervening cases the same three bots remain and every newly
    # available role has at least five partners before bans.
    for bits, sets in ((0, FOUR), (17, LILLIA)):
        for batch in [away, *[[r] for r in away]]:
            a = wide(bits, batch)
            assert all(a.protected(b) >= 3 for b in sets)
    a = wide(1, own)
    assert len(a.cards) == 205
    deny_other_exceptions(a)
    deny_other_exceptions(wide(17, own, (("Lillia", "start"),)))


def client_results():
    from metis.relay_view import desk

    response = subprocess.run(
        ["node", str(Path(__file__).with_suffix(".mjs"))],
        check=True,
        capture_output=True,
        text=True,
        input=json.dumps(desk()),
    )
    return json.loads(response.stdout)


def verify(all_bans=False, client=False):
    answers = client_results() if client else None
    families = {}
    literal = 0
    verify_exceptions()
    sample = archive()
    for bits in range(32):
        a = Audit(bits)
        situation = bits & 28
        if situation not in families:
            families[situation] = count_five(a)
        report = a.candidates()
        valid = report["valid"]
        assert len(valid) == FOURS.get(bits, 0)
        expected = canonical(valid)
        if bits in (0, 17):
            assert expected == canonical(LILLIA if bits else FOUR)
        check_floor(a, sample, 26)
        check_floor(a, sample["inclusive"], 27)
        books = {*valid, FIVE}
        if answers:
            row = answers[bits]
            assert all(row[i] == report[i] for i in ("total", "remaining", "live"))
            assert row["cards"] == len(a.cards) and row["orders"] == len(a.ends)
            assert canonical(row["valid"]) == expected
            assert row["count"] == families[situation]
            assert canonical(x[0] for x in row["swaps"]) == canonical(FOUR)
            for original, replacements in row["swaps"]:
                first = tuple(map(tuple, original))
                base = swaps(a, first)
                extra = reuse(a, first) if base else set()
                assert set(map(tuple, replacements)) == base | extra
            books.add(tuple(map(tuple, row["added"])))
            for patch, info, floor in zip(
                row["patch"], (sample, sample["inclusive"]), (26, 27)
            ):
                assert (patch["limit"], patch["patch"], patch["exact"]) == (floor, 1, 0)
                check_floor(a, info, floor, tuple(map(tuple, patch["book"])))
        for rows in books:
            assert a.protected(rows) >= 3
        history = ""
        if all_bans:
            # Independently walk each public third and both literal Liquid bans.
            target = tuple(map(tuple, answers[bits]["added"])) if answers else FIVE
            n, groups = a.literal(target)
            literal += n
            history = f" · {n:,} histories / {groups:,} groups"
            if bits in (0, 1, 15, 17, 31):
                literal += a.literal(PATCH, REBUILD)[0]
                if valid:
                    for rows in valid:
                        literal += a.literal(rows)[0]
        print(
            f"{bits:02} · {len(a.thirds)} TL thirds · {len(a.ends)} orders · "
            f"{report['total']:,} → {report['remaining']:,} → {report['live']} → {len(valid)}"
            f" · {families[situation]:,} sufficient fives"
            + history
            + (f" · client {answers[bits]['ms']:.1f} ms" if answers else ""),
            flush=True,
        )
    print(
        f"All 32 models checked. Both archive bounds pass. {literal:,} literal histories."
    )
    return literal


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--all",
        action="store_true",
        help="Walk the actual ban sequence for every setting.",
    )
    p.add_argument(
        "--client", action="store_true", help="Compare live browser search (Node 22+)."
    )
    args = p.parse_args()
    verify(args.all, args.client)
