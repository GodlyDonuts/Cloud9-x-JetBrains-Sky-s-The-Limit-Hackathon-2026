"""A pre-fixture ranking of two familiar champions never yet fielded together.

The query contains club identities, competition and a UTC cutoff. Neither
the visible picks of a draft nor a future roster belong to this problem.
"""

from __future__ import annotations

from collections import Counter, defaultdict, deque
from dataclasses import dataclass
from datetime import datetime, timedelta
from itertools import combinations
from math import fsum, log, log1p

from .role_transfer import ROLES

METHODS = ("model", "club", "local", "foreign", "combined")
FEATURES = (
    "team weight",
    "team share",
    "weaker count",
    "season picks",
    "recent team",
    "fortnight team",
    "last five",
    "latest start",
    "oldest start",
    "self bans",
    "bans against",
    "recent bans against",
    "opponent picks",
    "opponent bans",
    "common role",
    "both have roles",
    "role separation",
    "field separation",
    "recent role separation",
    "open together",
    "never open together",
    "both passed",
    "team prior rivals",
    "prior series",
    "role player overlap",
    "paired player",
    "field frequency",
    "recent field",
    "very recent field",
    "league frequency",
    "recent bans",
    "recent pick or ban",
    "both picked",
    "combined preference",
    "recent pair",
    "local pair",
    "other-league pair",
    "short pair",
    "older pair",
    "local pair share",
    "other pair share",
    "ally excess",
    "local excess",
    "recent rivals",
    "pair or rival",
    "rival balance",
    "foreign teams",
    "local teams",
    "shown abroad only",
    "current field trend",
    "pairs per game",
    "last paired",
    "played on both sides",
    "allied history",
)


@dataclass(frozen=True)
class FixtureQuery:
    at: datetime
    league: str
    club: str
    opponent: str


def pair(a, b):
    return (a, b) if a < b else (b, a)


class Field:
    """Accumulate starts, contests, roles and combinations in a fixed window."""

    def __init__(self):
        self.games = 0
        self.count = Counter()
        self.bans = Counter()
        self.roles = Counter()
        self.league = Counter()
        self.league_n = Counter()
        self.allies = Counter()
        self.local = Counter()
        self.rivals = Counter()
        self.sides = Counter()

    def update(self, g, step):
        self.games += step
        self.league_n[g.league] += step
        for seat, picks in enumerate(g.picks):
            for i, c in enumerate(picks):
                self.count[c] += step
                self.league[g.league, c] += step
                if g.roles[seat]:
                    self.roles[c, g.roles[seat][i]] += step
            for c in g.bans[seat]:
                if c:
                    self.bans[c] += step
            for ab in combinations(sorted(picks), 2):
                self.allies[ab] += step
                self.sides[ab, seat] += step
                self.local[g.league, ab] += step
        for a in g.picks[0]:
            for b in g.picks[1]:
                self.rivals[pair(a, b)] += step


class History:
    """Only immutable, fully released fixtures cross into any evidence view."""

    def __init__(self, fixtures):
        self.clock = None
        self.pending = deque(sorted(fixtures, key=lambda s: (s.ready, s.maps[0].ref)))
        self.totals = Field()
        self.prior = defaultdict(list)
        self.windows = {days: Field() for days in (14, 42)}
        self.change = {days: deque() for days in (14, 42, 56)}
        self.owners = defaultdict(Counter)
        self.last = {}
        self.done = set()

    def _window(self, g, days, step):
        if days != 56:
            self.windows[days].update(g, step)
            return
        for ident, names in zip(g.teams, g.picks):
            for ab in combinations(sorted(names), 2):
                key = (g.league, ident)
                owners = self.owners[ab]
                owners[key] += step
                if not owners[key]:
                    del owners[key]
                if not owners:
                    del self.owners[ab]

    def move(self, at):
        if self.clock and self.clock > at:
            raise ValueError("The season history is chronological.")
        self.clock = at
        for days, q in self.change.items():
            while q and q[0].at < at - timedelta(days=days):
                self._window(q.popleft(), days, -1)
        reorder = set()
        while self.pending and self.pending[0].ready <= at:
            series = self.pending.popleft()
            for g in series.maps:
                if g.ref in self.done or g.at > series.maps[-1].at:
                    raise ValueError("Duplicate or out-of-order historical map.")
                self.done.add(g.ref)
                self.totals.update(g, 1)
                for lineup in g.picks:
                    for ab in combinations(sorted(lineup), 2):
                        self.last[ab] = max(g.at, self.last.get(ab, g.at))
                for days, q in self.change.items():
                    if g.at >= at - timedelta(days=days):
                        self._window(g, days, 1)
                        if q and g.at < q[-1].at:
                            reorder.add(days)
                        q.append(g)
            first = series.maps[0]
            for team in first.teams:
                self.prior[first.at.year, first.league, team].append(series)
        for days in reorder:
            self.change[days] = deque(sorted(self.change[days], key=lambda g: g.at))

    def view(self, query):
        self.move(query.at)
        return Candidates(self, query)


class Club:
    """A bit for each completed draft, indexed by champion and availability."""

    def __init__(self, history, q, club):
        self.n = 0
        self.season = Counter()
        self.recent = Counter()
        self.short = Counter()
        self.bans = Counter()
        self.against = Counter()
        self.recent_against = Counter()
        self.last = {}
        self.own = Counter()
        self.series = Counter()
        self.enemy = Counter()
        self.unavailable = Counter()
        self.roles = defaultdict(Counter)
        self.people = defaultdict(set)
        self.overlap = set()
        self.examples = defaultdict(list)
        self.series_count = 0
        for i, fixture in enumerate(history.prior.get((q.at.year, q.league, club), ())):
            self.series_count += 1
            locked = set()
            for g in fixture.maps:
                seat = g.teams.index(club)
                ours = g.picks[seat]
                theirs = g.picks[1 - seat]
                recent = g.at >= q.at - timedelta(days=42)
                bit = 1 << self.n
                self.n += 1
                self.season.update(ours)
                self.bans.update(g.bans[seat])
                self.against.update(g.bans[1 - seat])
                if recent:
                    self.recent.update(ours)
                    self.recent_against.update(g.bans[1 - seat])
                if g.at >= q.at - timedelta(days=14):
                    self.short.update(ours)
                self.overlap.update(combinations(sorted(ours), 2))
                for c in locked.union(*g.bans, *g.picks):
                    self.unavailable[c] |= bit
                for c in theirs:
                    self.enemy[c] |= bit
                for j, c in enumerate(ours):
                    self.own[c] |= bit
                    self.series[c] |= 1 << i
                    self.last[c] = max(g.at, self.last.get(c, g.at))
                    self.examples[c].append((g, seat))
                    if g.roles[seat]:
                        self.roles[c][g.roles[seat][j]] += 1
                        self.people[c].add(g.players[seat][j])
                locked.update(ours)
                locked.update(theirs)


def normal(seq):
    total = sum(seq)
    return tuple(n / total for n in seq) if total else (0.2,) * 5


def separate(a, b):
    return max(0.0, 1.0 - fsum(x * y for x, y in zip(a, b)))


def passes(team, a, b):
    # The unchosen champion was neither locked, drafted nor banned at the end.
    count_a = (team.own[a] & ~team.unavailable[b]).bit_count()
    count_b = (team.own[b] & ~team.unavailable[a]).bit_count()
    return count_a, count_b


def familiarity(team, c):
    return team.season[c] + 4 * team.recent[c]


def hand_rules(h, f, regional):
    if not (h > 0 and f >= regional >= 0):
        raise ValueError("Inconsistent prior pair evidence.")
    return (
        (h, f, regional),
        (regional, f, h),
        (f - regional, h, regional),
        (h * (f + 1), regional, h),
    )


class Candidates:
    def __init__(self, h, q):
        self.q = q
        self.h = h
        self.us = Club(h, q, q.club)
        self.them = Club(h, q, q.opponent)
        viable = sorted(c for c, n in self.us.season.items() if n >= 2)
        self.options = [
            ab for ab in combinations(viable, 2) if ab not in self.us.overlap
        ]
        self.champs = viable

    def known(self, ab):
        if self.h.clock != self.q.at:
            raise ValueError("Query has expired.")
        a, b = ab
        recent = self.h.windows[42]
        return (
            familiarity(self.us, a) * familiarity(self.us, b),
            recent.allies[ab],
            recent.local[self.q.league, ab],
        )

    def abroad(self, ab):
        return len(
            {
                team
                for (league, team), n in self.h.owners.get(ab, {}).items()
                if league != self.q.league and n > 0
            }
        )

    def baselines(self):
        values = [hand_rules(*self.known(ab)) for ab in self.options]
        return {
            method: [
                self.options[i]
                for i in sorted(
                    range(len(values)), key=lambda j: values[j][k], reverse=True
                )[:2]
            ]
            for k, method in enumerate(METHODS[1:])
        }

    def matrix(self):
        q, t, o = self.q, self.us, self.them
        prior = self.h.totals
        short, recent = self.h.windows[14], self.h.windows[42]
        attrs = {}
        for c in self.champs:
            counts = t.roles[c]
            pos = normal([counts[r] for r in ROLES])
            global_role = normal([prior.roles[c, r] for r in ROLES])
            fresh_role = normal([recent.roles[c, r] for r in ROLES])
            # Per-champion terms are symmetric in the two members of the pair.
            recent_drafts = (t.own[c] >> max(0, t.n - 5)).bit_count()
            age = max(0, (q.at - t.last[c]).total_seconds() / 86400)
            popularity = recent.count[c]
            league = recent.league[q.league, c]
            weight = familiarity(t, c)
            attrs[c] = (
                pos,
                global_role,
                fresh_role,
                counts.most_common(1)[0][0] if counts else None,
                age,
                weight,
                league,
                (
                    log1p(t.season[c]),
                    log1p(t.recent[c]),
                    log1p(t.short[c]),
                    log1p(recent_drafts),
                ),
                tuple(
                    log1p(n)
                    for n in (
                        t.bans[c],
                        t.against[c],
                        t.recent_against[c],
                        o.season[c],
                        o.bans[c],
                    )
                ),
                tuple(
                    log1p(n)
                    for n in (
                        prior.count[c],
                        popularity,
                        short.count[c],
                        league,
                        recent.bans[c],
                        popularity + recent.bans[c],
                    )
                ),
            )
        for ab in self.options:
            a, b = ab
            p, v = attrs[a], attrs[b]
            h, f, regional = self.known(ab)
            k, m = passes(t, a, b)
            no_role = not (p[3] and v[3])
            rivals = (t.own[a] & t.enemy[b]).bit_count() + (
                t.own[b] & t.enemy[a]
            ).bit_count()
            owners = self.h.owners.get(ab, {})
            abroad = self.abroad(ab)
            local = len(owners) - sum(league != q.league for league, _ in owners)
            same = t.people[a] & t.people[b]
            old = prior.allies[ab]
            enemy = recent.rivals[ab]
            r = short.allies[ab]
            d = t.season[a] * t.season[b]
            freq = recent.count[a] * recent.count[b]
            residual = (f + 1) / (freq / (2 * max(1, recent.games)) + 1)
            local_excess = (regional + 1) / (
                p[6] * v[6] / (2 * max(1, recent.league_n[q.league])) + 1
            )
            since = (q.at - self.h.last[ab]).days if ab in self.h.last else 365
            data = (
                log(h),
                log(d),
                log1p(min(t.season[a], t.season[b])),
                *(x + y for x, y in zip(p[7], v[7])),
                log1p(min(p[4], v[4])),
                log1p(max(p[4], v[4])),
                *(x + y for x, y in zip(p[8], v[8])),
                float(not no_role and p[3] == v[3]),
                float(not no_role),
                log(0.02 + separate(p[0], v[0])),
                log(0.02 + separate(p[1], v[1])),
                log(0.02 + separate(p[2], v[2])),
                log1p(k + m),
                float(not (k + m)),
                float(k > 0 and m > 0),
                log1p(rivals),
                log1p((t.series[a] & t.series[b]).bit_count()),
                float(bool(same)),
                float(bool(t.people[a] and t.people[b] and not same)),
                *(x + y for x, y in zip(p[9], v[9])),
                log1p(freq),
                log(h) + log1p(f),
                log1p(f),
                log1p(regional),
                log1p(f - regional),
                log1p(r),
                log1p(old - f),
                log((regional + 1) / (f + 2)),
                log((f - regional + 1) / (f + 2)),
                log(residual),
                log(local_excess),
                log1p(enemy),
                log1p(f + enemy),
                log((f + 1) / (enemy + 1)),
                log1p(abroad),
                log1p(local),
                float(not regional and abroad >= 2),
                log((r + 1) / (f + 3)),
                log((f + 1) / max(1, recent.games)),
                log1p(min(365, since)),
                log1p(min(recent.sides[ab, 0], recent.sides[ab, 1])),
                log1p(old),
            )
            if len(data) != len(FEATURES):
                raise ValueError("Unexpected pair inputs.")
            yield data

    def forecast(self, weights):
        if len(weights) != len(FEATURES):
            raise ValueError("Pair coefficients do not match the feature set.")
        rows = zip(self.options, self.matrix(), strict=True)
        scores = {ab: fsum(w * x for w, x in zip(weights, xs)) for ab, xs in rows}
        return dict(
            model=sorted(scores, key=lambda ab: (-scores[ab], ab))[:2],
            **self.baselines(),
        )
