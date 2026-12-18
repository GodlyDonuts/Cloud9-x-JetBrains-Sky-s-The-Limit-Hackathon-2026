"""Exact practice books in the turn-14 Match Study information set."""

from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache

from .catalog import ROLES
from .patches import roster
from .lab import DEFAULT
from .partners import evidence, mapped_pair, records
from .wave import OTHER, VARIANTS, load, threats


def bits(mask):
    while mask:
        bit = mask & -mask
        yield bit
        mask ^= bit


@dataclass(frozen=True)
class Card:
    ident: int
    route: int
    assignment: dict
    roles: tuple
    prior: tuple
    novelty: int


def exact_books(options, target):
    """Find both lexicographic optima over (card id, fourth mask, new-pair bit)."""
    by_pick = {
        bit: tuple(row for row in options if row[1] & bit) for bit in bits(target)
    }

    @lru_cache(maxsize=None)
    def solve(left, used):
        if not left:
            return (0, 0, ()), (0, 0, ())
        pick = min(bits(left), key=lambda bit: len(by_pick[bit]))
        fewest_plans = fewest_new = None
        for ident, covers, new in by_pick[pick]:
            first, second = solve(left & ~covers, used | new)
            extra = bool(new & ~used)
            plans, novel, ids = first
            candidate = plans + 1, novel + extra, tuple(sorted((*ids, ident)))
            if fewest_plans is None or candidate < fewest_plans:
                fewest_plans = candidate
            novel, plans, ids = second
            candidate = novel + extra, plans + 1, tuple(sorted((*ids, ident)))
            if fewest_new is None or candidate < fewest_new:
                fewest_new = candidate
        return fewest_plans, fewest_new

    if not target or any(not rows for rows in by_pick.values()):
        return None, None
    try:
        minimum, book = solve(target, 0)
        return minimum[2], book[2]
    finally:
        solve.cache_clear()


class Hinge:
    def __init__(self, study):
        self.x = study
        self.legal = [
            c for c in sorted(roster(study.s["patch"])) if c not in study.locked
        ]
        self.neutrals = [c for c in self.legal if c not in study.codes]
        self.examples = list(dict.fromkeys(study.neutral + self.neutrals))
        self.history = records(study.s["scouts"]["F"])
        self.cards = []
        self.by_route = defaultdict(list)
        new_pairs = {}
        for route, plan in enumerate(study.menu):
            for assignment in plan.seats:
                roles = mapped_pair(assignment["mapping"], plan.pair)
                prior = tuple(self.history.get(roles, ()))
                novelty = 0
                if not prior:
                    novelty = new_pairs.setdefault(roles, 1 << len(new_pairs))
                card = Card(len(self.cards), route, assignment, roles, prior, novelty)
                self.cards.append(card)
                self.by_route[route].append(card)
        self.played = {
            route
            for route, cards in self.by_route.items()
            if any(c.prior for c in cards)
        }
        self.targets = {}
        self.books = {}

    def effect(self, name):
        return name if name in self.x.codes else OTHER

    def concrete(self, first, second=None):
        if first == second and first != OTHER:
            raise ValueError("Choose two distinct bans.")
        explicit = {first, second} - {None, OTHER}
        if explicit - set(self.legal):
            raise ValueError("Choose an available ban.")
        unused = iter(c for c in self.examples if c not in explicit)
        names = tuple(
            next(unused) if c == OTHER else c for c in (first, second) if c is not None
        )
        return names

    def groups(self, exclude=None):
        for c in self.x.names:
            if c != exclude:
                yield c, 1, c
        other_count = len(self.neutrals) - (exclude in self.neutrals)
        if other_count:
            exemplar = next(c for c in self.examples if c != exclude)
            yield OTHER, other_count, exemplar

    def blocked(self, first, second):
        return self.x.codes[self.effect(first)] | self.x.codes[self.effect(second)]

    def gaps(self, blocked):
        if blocked not in self.targets:
            outcome = self.x.outcomes.get(blocked, {})
            gaps = [c for c, routes in outcome.items() if not routes]
            played_gaps = [
                c for c, routes in outcome.items() if self.played.isdisjoint(routes)
            ]
            self.targets[blocked] = outcome, gaps, played_gaps
        return self.targets[blocked]

    def incoming(self):
        rows = []
        for name, count, example in self.groups():
            covered = played = 0
            for _, n, second in self.groups(example):
                outcome, gaps, played_gaps = self.gaps(self.blocked(example, second))
                if outcome and not gaps:
                    covered += n
                if outcome and not played_gaps:
                    played += n
            rows.append(
                dict(
                    name=name,
                    count=count,
                    example=example,
                    covered=covered,
                    playedCovered=played,
                )
            )
        return rows

    def minima(self, blocked):
        if blocked not in self.books:
            outcome, gaps, played_gaps = self.gaps(blocked)
            if gaps or not outcome:
                self.books[blocked] = (None, None, None)
                return self.books[blocked]
            route_masks = defaultdict(int)
            for fourth, routes in outcome.items():
                for route in routes:
                    route_masks[route] |= self.x.codes[fourth]
            options = []
            seen = set()
            for card in self.cards:
                mask = route_masks[card.route]
                # Identical coverage with the same cost and joint-pair identity
                # needs only one deterministic witness in a minimum book.
                signature = mask, card.novelty
                if mask and signature not in seen:
                    seen.add(signature)
                    options.append((card.ident, mask, card.novelty))
            target = sum(self.x.codes[c] for c in outcome)
            minimum, book = exact_books(options, target)
            familiar = None
            if not played_gaps:
                familiar, _ = exact_books([o for o in options if not o[2]], target)
            self.books[blocked] = minimum, book, familiar
        return self.books[blocked]

    def count_new(self, ids):
        return len({self.cards[i].novelty for i in ids} - {0})

    def summary(self, blocked):
        outcome, gaps, played_gaps = self.gaps(blocked)
        minimum, book, familiar = self.minima(blocked)
        return dict(
            fourths=len(outcome),
            gaps=gaps,
            playedGaps=played_gaps,
            minPlans=None if minimum is None else len(minimum),
            minNew=None if book is None else self.count_new(book),
            newPlanCount=None if book is None else len(book),
            playedPlanCount=None if familiar is None else len(familiar),
        )

    def final(self, first):
        return [
            dict(
                name=name,
                count=count,
                example=example,
                **self.summary(self.blocked(first, example)),
            )
            for name, count, example in self.groups(first)
        ]

    def describe(self, card, blocked):
        plan = self.x.menu[card.route]
        return dict(
            id=card.ident,
            route=card.route,
            pair=plan.pair,
            **card.assignment,
            tools=plan.tags,
            roles=dict(card.roles),
            earlier=[evidence(g, plan.pair) for g in card.prior],
            covers=[
                dict(fourth=fourth, lasts=list(self.x.decode(lasts & ~blocked)))
                for fourth, entries in self.x.routes.items()
                if card.route in self.x.outcomes.get(blocked, {}).get(fourth, ())
                for route, _, lasts, _ in entries
                if route == card.route
            ],
        )

    def describe_book(self, ids, blocked):
        if ids is None:
            return None
        return dict(
            plans=len(ids),
            newPairs=self.count_new(ids),
            cards=[self.describe(self.cards[i], blocked) for i in ids],
        )

    def played_obstructions(self, first, second, fourth, blocked):
        """Return compact examples. The fourth's full line retains every trial."""
        routes = {entry[0]: entry for entry in self.x.routes[fourth]}
        found = {}
        for route in sorted(self.played):
            plan = self.x.menu[route]
            card = next(c for c in self.by_route[route] if c.prior)
            removed = next((c for c in (first, second, fourth) if c in plan.pair), None)
            if removed:
                kind = "taken_fourth" if removed == fourth else "banned"
                detail = dict(champion=removed)
            elif route not in routes or not (routes[route][2] & ~blocked):
                kind, detail = "no_legal_last", {}
            else:
                bad = routes[route][3] & ~blocked
                if not bad:
                    continue
                last = next(self.x.decode(bad))
                enemy = self.x.enemy[fourth, last]
                kind = "countered"
                detail = dict(
                    last=last,
                    reasons=threats(plan, enemy, self.x.key == "duelist_veto"),
                )
            found.setdefault(
                kind,
                dict(
                    reason=kind,
                    id=card.ident,
                    pair=plan.pair,
                    roles=dict(card.roles),
                    **detail,
                ),
            )
        return [
            found[k]
            for k in ("countered", "taken_fourth", "banned", "no_legal_last")
            if k in found
        ]

    def row(self, first, second):
        blocked = self.blocked(first, second)
        outcome, gaps, played_gaps = self.gaps(blocked)
        minimum, book, familiar = self.minima(blocked)
        replies = []
        for fourth, routes in outcome.items():
            passing = [card for route in routes for card in self.by_route[route]]
            played_count = sum(bool(c.prior) for c in passing)
            reason = (
                "no_passing_plan"
                if not passing
                else "needs_new_pair"
                if not played_count
                else None
            )
            replies.append(
                dict(
                    fourth=fourth,
                    passing=len(passing),
                    played=played_count,
                    reason=reason,
                    playedObstructions=[]
                    if played_count
                    else self.played_obstructions(first, second, fourth, blocked),
                )
            )
        witness = next(iter(gaps or played_gaps or outcome), None)
        return dict(
            first=first,
            second=second,
            **self.summary(blocked),
            book=self.describe_book(book, blocked),
            minimumBook=self.describe_book(minimum, blocked),
            playedBook=self.describe_book(familiar, blocked),
            replies=replies,
            witnessFourth=witness,
        )

    def line(self, first, second, fourth):
        a, b = map(self.effect, (first, second))
        detail = self.x.explain(a, b, fourth)
        detail["concrete"] = [first, second]
        for route in detail["answers"]:
            pair = route["pair"]
            route["assignments"] = [
                dict(
                    **c.assignment,
                    id=c.ident,
                    roles=dict(c.roles),
                    earlier=[evidence(g, pair) for g in c.prior],
                )
                for c in self.by_route[route["id"]]
            ]
        return detail

    def visible_roles(self, seat, champions):
        scout = self.x.s["scouts"][seat]
        pools = self.x.s["pools"][seat]
        return {
            c: [
                dict(
                    role=r,
                    player=scout["lineup"][r],
                    starts=scout["played"][r][c],
                    eligible=c in pools[r],
                )
                for r in ROLES
                if scout["played"][r][c] or c in pools[r]
            ]
            for c in champions
        }


@lru_cache(maxsize=12)
def cached(index, variant):
    return Hinge(load(index, variant))


def api(body, *, source=None):
    index = body.get("id", DEFAULT)
    variant = body.get("variant", "sequential")
    first, second, fourth = (body.get(k) for k in ("first", "second", "fourth"))
    if type(index) is not int or variant not in VARIANTS:
        raise ValueError("Choose a replay and a timing assumption.")
    if any(v is not None and not isinstance(v, str) for v in (first, second, fourth)):
        raise ValueError("Choose ban and pick names from this study.")
    if (fourth is not None and second is None) or (
        second is not None and first is None
    ):
        raise ValueError("Set the earlier turns before choosing the next one.")
    h = cached(index, variant) if source is None else source
    if h.x.key != variant:
        raise ValueError("Closing assumptions disagree.")
    x = h.x
    result = dict(
        id=index,
        variant=variant,
        variants=VARIANTS,
        prefix=x.prefix,
        locked=x.s["locked"],
        cutoff=x.s["before"],
        patch=x.s["patch"],
        opponent=x.s["scouts"]["S"]["team"],
        players={k: s["lineup"] for k, s in x.s["scouts"].items()},
        visibleRoles=dict(
            F=h.visible_roles("F", x.own), S=h.visible_roles("S", x.opponent)
        ),
        legal=dict(first=h.legal),
        incoming=h.incoming(),
    )
    if first is not None:
        concrete = h.concrete(first, second)
        resolved = concrete[0]
        result["legal"]["second"] = [c for c in h.legal if c != resolved]
        result["final"] = h.final(resolved)
    if second is not None:
        result["row"] = h.row(*concrete)
    if fourth is not None:
        result["line"] = h.line(*concrete, fourth)
    return result
