"""Minimum shared practice menu before either second-phase ban in the June study."""

from dataclasses import dataclass
from functools import lru_cache, reduce
from operator import and_

from .hinge import bits, cached as hinge
from .lab import DEFAULT
from .partners import evidence
from .wave import VARIANTS


def antichain(values):
    """Keep the inclusion-minimal masks in deterministic order."""
    result = []
    for mask in sorted(set(values), key=lambda n: (n.bit_count(), n)):
        if not any(mask & smaller == smaller for smaller in result):
            result.append(mask)
    return tuple(result)


def hitting_sets(clauses):
    """Enumerate the minimal hitting sets of a conjunction of card masks."""
    result = (0,)
    for clause in antichain(clauses):
        result = antichain(
            m if m & clause else m | bit
            for m in result
            for bit in ((0,) if m & clause else bits(clause))
        )
    return result


def combine(frontiers):
    """Intersect upward-closed feasible sets by unions of their minimal masks."""
    result = (0,)
    for frontier in sorted(frontiers, key=len):
        if not frontier:
            return ()
        result = antichain(
            m | n
            for m in result
            for n in ((0,) if any(m & f == f for f in frontier) else frontier)
        )
    return result


def ids(mask):
    return [bit.bit_length() - 1 for bit in bits(mask)]


@dataclass(frozen=True)
class Second:
    name: str
    count: int
    example: str
    fourths: tuple

    def gaps(self, menu):
        return [fourth for fourth, choices in self.fourths if not choices & menu]

    def covers(self, menu):
        return self.fourths and all(choices & menu for _, choices in self.fourths)


@dataclass(frozen=True)
class First:
    name: str
    count: int
    example: str
    seconds: tuple

    def valid(self, menu):
        return [s for s in self.seconds if s.covers(menu)]


class WholeBook:
    def __init__(self, variant, *, source=None):
        self.h = h = source if source is not None else hinge(DEFAULT, variant)
        self.all = (1 << len(h.cards)) - 1
        self.played = sum(1 << c.ident for c in h.cards if c.prior)
        self.by_pair = {}
        for card in h.cards:
            self.by_pair[card.roles] = self.by_pair.get(card.roles, 0) | 1 << card.ident
        self.pair_names = {c.novelty: c.roles for c in h.cards if c.novelty}
        route_cards = {
            route: sum(1 << c.ident for c in cards)
            for route, cards in h.by_route.items()
        }

        @lru_cache(maxsize=None)
        def fourths(blocked):
            return tuple(
                (fourth, sum(route_cards[route] for route in routes))
                for fourth, routes in h.x.outcomes.get(blocked, {}).items()
            )

        self.incoming = tuple(
            First(
                name,
                count,
                example,
                tuple(
                    Second(b, n, second, fourths(h.blocked(example, second)))
                    for b, n, second in h.groups(example)
                ),
            )
            for name, count, example in h.groups()
        )
        self.local_minima = {}
        self.frontier = ()
        if not self.defeats(self.all):

            @lru_cache(maxsize=None)
            def local(clauses):
                return hitting_sets(clauses)

            for first in self.incoming:
                self.local_minima[first.name] = antichain(
                    m
                    for second in first.valid(self.all)
                    for m in local(antichain(mask for _, mask in second.fourths))
                )
            self.frontier = combine(self.local_minima.values())
            local.cache_clear()
        fourths.cache_clear()

    def novelty(self, menu):
        key = 0
        for ident in ids(menu):
            key |= self.h.cards[ident].novelty
        return key

    def defeats(self, menu):
        return [
            f.name for f in self.incoming if not any(s.covers(menu) for s in f.seconds)
        ]

    def obstructions(self, menu):
        result = []
        for first in self.incoming:
            if any(s.covers(menu) for s in first.seconds):
                continue
            live = [s for s in first.seconds if s.fourths]
            witness = None
            if live:
                best = min(live, key=lambda s: (len(s.gaps(menu)), s.name))
                witness = dict(
                    second=best.name,
                    example=best.example,
                    gaps=best.gaps(menu),
                    fourths=len(best.fourths),
                )
            result.append(dict(name=first.name, count=first.count, witness=witness))
        return result

    def describe(self, card):
        route = self.h.x.menu[card.route]
        return dict(
            id=card.ident,
            route=card.route,
            pair=route.pair,
            roles=dict(card.roles),
            tools=route.tags,
            earlier=[evidence(game, route.pair) for game in card.prior],
            **card.assignment,
        )

    def policy(self, menu):
        result = []
        for first in self.incoming:
            valid = first.valid(menu)
            played = [s for s in valid if s.covers(menu & self.played)]
            choices = played or valid
            assignments = []
            selected = None
            if choices:
                selected = min(
                    choices, key=lambda s: (len(s.gaps(menu & self.played)), s.name)
                )
                hits = hitting_sets(mask & menu for _, mask in selected.fourths)
                used = min(hits, key=self.novel_first)
                by_card = {}
                for fourth, mask in selected.fourths:
                    familiar = mask & used & self.played
                    ident = ids(familiar or mask & used)[0]
                    by_card.setdefault(ident, []).append(fourth)
                assignments = [
                    dict(id=i, fourths=fourths)
                    for i, fourths in sorted(by_card.items())
                ]
            result.append(
                dict(
                    first=first.name,
                    count=first.count,
                    firstExample=first.example,
                    second=selected.name if selected else None,
                    secondExample=selected.example if selected else None,
                    secondChoices=[s.name for s in valid],
                    secondCount=sum(s.count for s in valid),
                    playedSecondChoices=[s.name for s in played],
                    fourths=len(selected.fourths) if selected else 0,
                    assignments=assignments,
                )
            )
        return result

    def novel_first(self, menu):
        return (self.novelty(menu).bit_count(), menu.bit_count(), ids(menu))

    def size_first(self, menu):
        return (menu.bit_count(), self.novelty(menu).bit_count(), ids(menu))

    def deletion(self, menu, frontier, pinned):
        result = []
        for ident in ids(menu):
            bit = 1 << ident
            reduced = menu ^ bit
            defeats = self.defeats(reduced)
            alternatives = [m & ~reduced for m in frontier if not m & bit]
            replacement = (
                min(
                    alternatives,
                    key=lambda m: (
                        m.bit_count(),
                        self.novelty(reduced | m).bit_count(),
                        ids(m),
                    ),
                )
                if alternatives
                else None
            )
            result.append(
                dict(
                    id=ident,
                    pinned=bool(bit & pinned),
                    defeats=defeats,
                    defeatCount=sum(
                        f.count for f in self.incoming if f.name in defeats
                    ),
                    repairs=sorted(
                        {ids(m)[0] for m in alternatives if m.bit_count() == 1}
                    ),
                    replacement=None if replacement is None else ids(replacement),
                    replacementNewPairs=None
                    if replacement is None
                    else self.novelty(reduced | replacement).bit_count(),
                )
            )
        return result

    def describe_book(self, menu, frontier, pinned, objective):
        return dict(
            ids=ids(menu),
            plans=menu.bit_count(),
            newPairs=self.novelty(menu).bit_count(),
            policy=self.policy(menu),
            deletion=self.deletion(menu, frontier, pinned),
            ties=sorted(
                ids(m) for m in frontier if objective(m)[:2] == objective(menu)[:2]
            ),
        )

    def forced(self, frontier):
        if not frontier:
            return dict(cards=[], pairs=[])
        return dict(
            cards=ids(reduce(and_, frontier)),
            pairs=[
                dict(roles=dict(signature), novel=not bool(cards & self.played))
                for signature, cards in self.by_pair.items()
                if all(cards & m for m in frontier)
            ],
        )

    def one_new(self, frontier, available):
        menus = {}
        for menu in frontier:
            novelty = self.novelty(menu)
            if novelty.bit_count() != 1:
                continue
            if novelty not in menus or self.size_first(menu) < self.size_first(
                menus[novelty]
            ):
                menus[novelty] = menu
        result = []
        for novelty, menu in sorted(
            menus.items(), key=lambda item: self.size_first(item[1])
        ):
            roles = self.pair_names[novelty]
            pair = set(dict(roles).values())
            new_mask = self.by_pair[roles]
            # Use every available card with the signature when assessing bans.
            signature_menu = available & (self.played | new_mask)
            took = []
            can_ban = []
            must_ban = []
            must_leave = []
            needs = []
            for f in self.incoming:
                valid = f.valid(signature_menu)
                if f.name in pair:
                    took.append(f.name)
                    continue
                banning = [s.name for s in valid if s.name in pair]
                if banning:
                    can_ban.append(dict(first=f.name, choices=banning))
                    if len(banning) == len(valid):
                        must_ban.append(f.name)
                else:
                    must_leave.append(f.name)
                if not any(s.covers(signature_menu & self.played) for s in valid):
                    needs.append(f.name)
            result.append(
                dict(
                    roles=dict(roles),
                    cards=ids(menu),
                    plans=menu.bit_count(),
                    pairCards=ids(menu & new_mask),
                    incomingTakes=took,
                    canBan=can_ban,
                    mustBan=must_ban,
                    mustLeave=must_leave,
                    newRequired=needs,
                )
            )
        return result

    def report(self, pins, excludes, tested):
        available = self.all & ~excludes
        compatible = tuple(m for m in self.frontier if not m & excludes)
        frontier = antichain(m | pins for m in compatible)
        minimum = min(frontier, key=self.size_first) if frontier else None
        book = min(frontier, key=self.novel_first) if frontier else None
        impossible = self.obstructions(available) if not frontier else []
        tested_report = None
        if tested is not None:
            defeats = self.defeats(tested)
            tested_report = dict(
                ids=ids(tested),
                plans=tested.bit_count(),
                newPairs=self.novelty(tested).bit_count(),
                defeats=defeats,
                obstructions=self.obstructions(tested),
                policy=self.policy(tested),
                deletion=[] if defeats else self.deletion(tested, compatible, 0),
            )
        return dict(
            id=DEFAULT,
            variant=self.h.x.key,
            variants=VARIANTS,
            incomingCount=len(self.h.legal),
            effectCount=len(self.incoming),
            prefix=self.h.x.prefix,
            cutoff=self.h.x.s["before"],
            locked=self.h.x.s["locked"],
            players={k: s["lineup"] for k, s in self.h.x.s["scouts"].items()},
            viable=book is not None,
            impossible=impossible,
            minimumBook=None
            if minimum is None
            else self.describe_book(minimum, frontier, pins, self.size_first),
            book=None
            if book is None
            else self.describe_book(book, frontier, pins, self.novel_first),
            forced=self.forced(frontier),
            oneNew=self.one_new(frontier, available),
            cards=[self.describe(card) for card in self.h.cards],
            proof=dict(
                baseFrontier=len(self.frontier),
                frontier=len(frontier),
                localMinima={a: len(m) for a, m in self.local_minima.items()},
            ),
            pinned=ids(pins),
            excluded=ids(excludes),
            tested=tested_report,
        )


@lru_cache(maxsize=len(VARIANTS))
def cached(variant):
    return WholeBook(variant)


def mask_of(value, count):
    if type(value) is int:
        value = [value]
    if not isinstance(value, list) or any(
        type(i) is not int or not 0 <= i < count for i in value
    ):
        raise ValueError("Choose card IDs from this study.")
    return sum(1 << i for i in set(value))


def api(body, *, source=None):
    variant = body.get("variant", "sequential")
    index = body.get("id", DEFAULT)
    if variant not in VARIANTS or type(index) is not int or index != DEFAULT:
        raise ValueError("Choose a timing assumption in the June match study.")
    model = cached(variant) if source is None else source
    if model.h.x.key != variant:
        raise ValueError("Book assumptions disagree.")
    count = len(model.h.cards)
    pins = mask_of(body.get("pin", []), count)
    excludes = mask_of(body.get("exclude", []), count)
    tested = None if "menu" not in body else mask_of(body["menu"], count)
    if pins & excludes or tested is not None and tested & excludes:
        raise ValueError("A selected card is excluded from the available menu.")
    return model.report(pins, excludes, tested)
