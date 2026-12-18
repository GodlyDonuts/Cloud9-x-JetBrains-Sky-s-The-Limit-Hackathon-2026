"""Independent checker for the Sejuani and Ezreal commitment experiment.

Use the public roles, draft prefix and stated spell labels. Enumerate
literal player assignments without Branch, Policy, job grouping, the
browser engine, or the precomputed comparison index.
"""

from collections import Counter, defaultdict
from itertools import product
from functools import lru_cache
from dataclasses import replace

from metis.catalog import ROLES
from metis.clubs import pools
from metis.draft import picks, snapshot, validate
from metis.lab import DEFAULT
from metis.patches import roster
from metis.relay import VARIANTS, traits

OPENERS = ("Sejuani", "Ezreal")
BANS = ("Annie", "Gragas", "Kennen")
KS = "K'Sante"
JAX = ("Jax", "Taliyah")
AMB = ("Ambessa", "Taliyah")
R, S, RS = 1, 2, 3


class Audit:
    def __init__(self, rules=VARIANTS["pin"]):
        if not rules.prior or rules.early or rules.archive:
            raise ValueError("Use the fixed June prefix and role sample.")
        self.tags = traits(rules)
        self.rules = rules
        previous = snapshot(DEFAULT)
        self.previous = previous[:-1]
        self.ten = previous[-1][:10]
        self.ten[8] = rules.mid
        self.free = (
            roster("26.11")
            - validate(self.previous + [self.ten])
            - set(self.ten)
            - set(OPENERS)
        )
        allowed = pools(rules.minimum, rules.senior)
        for seat, role, name, include in rules.edits:
            names = set(allowed[seat][role])
            (names.add if include else names.discard)(name)
            allowed[seat][role] = names
        self.own, self.enemy = (
            self.lineups(set(picks(self.ten, side)) | {opener}, allowed[side])
            for side, opener in zip("FS", OPENERS)
        )

    def lineups(self, locked, allowed):
        result = defaultdict(list)
        for roles in product(
            *(set(allowed[role]) & (self.free | locked) for role in ROLES)
        ):
            names = set(roles)
            if len(names) == len(ROLES) and locked <= names:
                result[tuple(sorted(names - locked))].append(roles)
        return dict(result)

    def count(self, names, job):
        return sum(job in self.tags[name] for name in names)

    def strengths(self, roles):
        starts, zone, reach = (
            self.count(roles, job) for job in ["start", "zone", "reach"]
        )
        resets = []
        for solo in [roles[0], roles[2]]:
            remaining = set(roles) - {solo}
            if "side" in self.tags[solo] and any(
                "clear" in self.tags[a]
                and "move" in self.tags[b]
                and (self.rules.sequential or a != b)
                for a, b in product(remaining, repeat=2)
            ):
                resets.append(self.count(remaining, "reset"))
        # A stronger exit count dominates a weaker one for every last.
        # This chooses one assignment of tasks before Liquid picks.
        return (
            (starts, reach) if starts >= 2 and zone else None,
            max(resets, default=-1),
        )

    @lru_cache(None)
    def calls(self, roles, opponents):
        river, exits = self.strengths(roles)
        starts, resets, anchors = (
            self.count(opponents, job) for job in ["start", "reset", "anchor"]
        )
        return (R if river and (river[0] > resets or river[1] > anchors) else 0) | (
            S if exits >= starts else 0
        )

    @lru_cache(maxsize=12)
    def table(self, banned):
        table = {}
        for fourth in sorted({name for pair in self.enemy for name in pair} - banned):
            enemy = {
                next(n for n in pair if n != fourth): lineups[0]
                for pair, lineups in self.enemy.items()
                if fourth in pair and not banned.intersection(pair)
            }
            if not enemy:
                continue
            rows = {}
            for pair, assignments in self.own.items():
                if fourth in pair or banned.intersection(pair):
                    continue
                options = {
                    last: roles for last, roles in enemy.items() if last not in pair
                }
                if options:
                    for roles in assignments:
                        rows[roles] = {
                            last: self.calls(roles, opposing)
                            for last, opposing in options.items()
                        }
            table[fourth] = rows
        return table

    def works(self, banned, early=False, fixed_call=None):
        table = self.table(frozenset(banned))

        def row_ok(score):
            if fixed_call:
                return all(flags & fixed_call for flags in score.values())
            if early:
                return all(flags & R for flags in score.values()) or all(
                    flags & S for flags in score.values()
                )
            return all(score.values())

        return bool(table) and all(
            any(row_ok(row) for row in rows.values()) for rows in table.values()
        )

    def proof(self, last_ban, earlier=BANS):
        table = self.table(frozenset((*earlier, last_ban)))
        winners = {
            fourth: {
                assignment: row for assignment, row in rows.items() if all(row.values())
            }
            for fourth, rows in table.items()
        }
        return table, winners

    def validate_policy(self, last_ban, policy, read, earlier=BANS):
        _, winners = self.proof(last_ban, earlier)
        observations = {}
        for fourth, rows in winners.items():
            assignment = policy(fourth)
            if assignment not in rows:
                raise ValueError(("invalid assignment", fourth, assignment))
            for last, covered in rows[assignment].items():
                choice = read(fourth, last)
                if not covered & choice:
                    raise ValueError(("uncovered order", fourth, last, covered, choice))
                pair = sorted(
                    set(assignment) - set(picks(self.ten, "F")) - {OPENERS[0]}
                )
                validate(
                    self.previous
                    + [
                        self.ten
                        + list(OPENERS)
                        + [*earlier, last_ban, fourth, *pair, last]
                    ]
                )
                observations[fourth, last] = covered
        return observations


def chosen(fourth):
    return (
        "Ambessa" if fourth == "Jax" else "Jax",
        "Sejuani",
        "Taliyah",
        "Yunara",
        "Lulu",
    )


def lineup(top):
    return top, "Sejuani", "Taliyah", "Yunara", "Lulu"


def read(fourth, last):
    return S if KS in (fourth, last) else R


def menus(audit):
    choices = sorted(audit.free - set(BANS))
    return tuple(
        [name for name in choices if audit.works((*BANS, name), early)]
        for early in [True, False]
    )


def universal_predicates(winners):
    # Test each named yes/no observable at turn 17, turn 20, or either.
    # Lineup choice may adapt independently in each fourth-pick branch.
    labels = set(winners)
    labels.update(
        last for rows in winners.values() for row in rows.values() for last in row
    )
    accepted = []
    for name, where, yes in product(
        sorted(labels), ("fourth", "last", "either"), (R, S)
    ):

        def on(fourth, last):
            tested = (
                (fourth,)
                if where == "fourth"
                else (last,)
                if where == "last"
                else (fourth, last)
            )
            return yes if name in tested else RS ^ yes

        if all(
            any(
                all(covered & on(fourth, last) for last, covered in row.items())
                for row in rows.values()
            )
            for fourth, rows in winners.items()
        ):
            accepted.append((name, where, yes))
    return accepted


def permanent_kill(audit, banned, fourth, last):
    # Every legal Cloud9 lineup leaves the named TL last available,
    # and the named TL order defeats both calls on each lineup.
    rows = audit.table(frozenset(banned))[fourth]
    return bool(rows) and all(last in row and row[last] == 0 for row in rows.values())


def main():
    pin = VARIANTS["pin"]
    base = Audit()
    legal = base.free - set(BANS)
    early, late = menus(base)
    assert len(legal) == 137
    assert early == [KS]
    assert len(late) == 136 and legal - set(late) == {"Taliyah"}
    print("Turn 16  · ", len(early), "before and", len(late), "after last")

    for ban, count, flags, chokepoints in [
        ("Maokai", 168, {R: 42, S: 4, RS: 122}, {"Poppy", "Xin Zhao"}),
        ("Pantheon", 168, {R: 49, S: 6, RS: 113}, {"Maokai", "Poppy", "Xin Zhao"}),
        ("Aatrox", 189, {R: 49, S: 6, RS: 134}, {"Maokai", "Poppy", "Xin Zhao"}),
        (KS, 171, {R: 49, RS: 122}, set()),
    ]:
        board, winners = base.proof(ban)
        observed = base.validate_policy(ban, chosen, read)
        assert len(observed) == count and Counter(observed.values()) == flags
        assert not set.intersection(*(set(rows) for rows in winners.values()))
        forced_late = {
            fourth
            for fourth, rows in board.items()
            if not any(
                all(covered & mode for covered in row.values())
                for row in rows.values()
                for mode in (R, S)
            )
        }
        assert forced_late == chokepoints
        if ban != KS:
            assert universal_predicates(winners) == [(KS, "either", S)]
            for fourth in chokepoints:
                assert set(winners[fourth]) == {lineup("Jax"), lineup("Ambessa")}
                for row in winners[fourth].values():
                    assert (row[KS], row["Gnar"], row["Kled"]) == (S, R, R)
            assert all(row["Poppy"] == S for row in winners[KS].values())
        print(
            ban,
            len(board),
            "fourths,",
            count,
            "played orders,",
            flags,
            "wait after",
            sorted(chokepoints),
        )

    assert permanent_kill(base, (*BANS, "Taliyah"), KS, "Poppy")
    orders = 0
    for ban in late:

        def universal_book(fourth):
            return lineup(
                next(
                    top
                    for top in ("Jax", "Ambessa", "Gnar")
                    if top not in (ban, fourth)
                )
            )

        orders += len(base.validate_policy(ban, universal_book, read))
    assert set(base.proof("Ambessa")[1]["Poppy"]) == {lineup("Jax")}
    assert set(base.proof("Jax")[1]["Poppy"]) == {lineup("Ambessa")}
    assert {lineup("Jax"), lineup("Ambessa")} & set(
        base.proof("Jax")[1]["Ambessa"]
    ) == set()
    assert orders == 25317
    print("Minimal joint Jax/Ambessa/Gnar book validates", orders, "ban/pick orders")

    cases = [
        ("pin-ksante", Audit(VARIANTS["pin-ksante"]), [KS], 1, [KS]),
        ("pin-init", Audit(VARIANTS["pin-init"]), None, 137, None),
        ("pin-top", Audit(VARIANTS["pin-top"]), [], 1, ["Poppy"]),
        ("pin-both", Audit(VARIANTS["pin-both"]), [], 0, []),
        ("pin-shove", Audit(VARIANTS["pin-shove"]), [KS], 1, [KS]),
        ("pin-zone", Audit(VARIANTS["pin-zone"]), [KS], 1, [KS]),
        ("pin-split", Audit(VARIANTS["pin-split"]), [KS], 1, [KS]),
        (
            "No Jax or Ambessa starts",
            Audit(replace(pin, jax=False, ambessa=False)),
            [],
            0,
            [],
        ),
    ]
    for label, audit, early_names, late_count, late_names in cases:
        early, late = menus(audit)
        assert early == (sorted(legal) if early_names is None else early_names), label
        assert len(late) == late_count and (late_names is None or late == late_names), (
            label
        )
        print(label, len(early), len(late))

    plus, instead, top, both = [case[1] for case in cases[:4]]
    for counter in ("Maokai", "Poppy", "Xin Zhao"):
        assert permanent_kill(plus, (*BANS, "Pantheon"), KS, counter)
    assert instead.proof("Pantheon")[0][KS][chosen(KS)]["Qiyana"] == R
    assert permanent_kill(top, (*BANS, "Pantheon"), "Maokai", "Poppy")
    # A triangle and one disjoint edge require three bans.
    for first, last in [
        (KS, "Maokai"),
        ("Maokai", "Poppy"),
        (KS, "Poppy"),
        ("Gragas", "Xin Zhao"),
    ]:
        assert permanent_kill(both, ("Annie", "Kennen"), first, last)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to check the assertions.")
    main()
