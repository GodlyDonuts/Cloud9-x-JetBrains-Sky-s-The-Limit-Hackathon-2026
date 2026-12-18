"""Score candidate final picks using only turn-17 information and old games.

The live ranking path uses only the standard library. Training and scoring
actual outcomes are separate from projecting an opening and suggesting names.
"""

from __future__ import annotations

from collections import Counter, defaultdict, deque
from datetime import timedelta
from itertools import combinations, permutations
from math import fsum, log, log1p

from .role_transfer import ROLES

ROLE_SET = tuple(range(len(ROLES)))
PLACES = tuple(permutations(ROLE_SET))
INDEX = {r: i for i, r in enumerate(ROLES)}
METHODS = ("model", "field", "team", "role", "comfort")
DAYS = (14, 42, 56)
WINDOW = timedelta(days=42)


class Counts:
    """Reversible sufficient statistics. Teams are stable source IDs."""

    def __init__(self):
        self.picked = Counter()
        self.banned = Counter()
        self.last = Counter()
        self.late = Counter()
        self.role = Counter()
        self.last_role = Counter()
        self.order = Counter()
        self.position = Counter()
        self.team = Counter()
        self.seat = Counter()
        self.lane = Counter()
        self.league = Counter()
        self.partner = Counter()
        self.versus = Counter()
        self.late_pair = Counter()
        self.adjacent = Counter()
        self.counter = Counter()
        self.ban_against = Counter()
        self.self_ban = Counter()
        self.own_last = Counter()
        self.own_ally = Counter()
        self.own_picks = Counter()
        self.mirrors = Counter()

    def update(self, g, step):
        for seat in range(2):
            team = g.teams[seat]
            allies = g.picks[seat]
            opponents = g.picks[1 - seat]
            for c in g.bans[seat]:
                self.banned[c] += step
                self.ban_against[g.teams[1 - seat], c] += step
                self.self_ban[team, c] += step
            self.own_picks[team] += step
            for j, c in enumerate(allies):
                self.picked[c] += step
                self.seat[c, seat] += step
                self.league[g.league, c] += step
                self.team[team, c] += step
                if j >= 3:
                    self.late[c] += step
                if j == 4 and seat:
                    self.last[c] += step
                    self.own_last[team, c] += step
                    self.late_pair[allies[3], c] += step
                if g.roles[seat]:
                    r = INDEX[g.roles[seat][j]]
                    self.role[c, r] += step
                    self.lane[team, c, r] += step
                    self.position[seat, j, r] += step
                    if seat and j == 4:
                        self.last_role[c, r] += step
                        self.order[INDEX[g.roles[seat][3]], r] += step
                for a in allies:
                    if c != a:
                        self.partner[c, a] += step
                        self.own_ally[team, c, a] += step
                for k, a in enumerate(opponents):
                    self.versus[c, a] += step
                    if g.roles[seat] and g.roles[seat][j] == g.roles[1 - seat][k]:
                        self.mirrors[c, a] += step
                        if seat and j == 4:
                            self.counter[c, a] += step
            self.adjacent[allies[3], allies[4]] += step
            self.adjacent[allies[4], allies[3]] += step


class Chronology:
    """Each history is streamed in readiness order. The clock cannot reverse."""

    def __init__(self, series):
        self.pending = deque(sorted(series, key=lambda s: (s.ready, s.maps[0].ref)))
        self.clock = None
        self.games = 0
        self.total = Counts()
        self.year = Counts()
        self.past = {d: Counts() for d in DAYS}
        self.active = {d: deque() for d in DAYS}
        self.patch = Counter()
        self.latest = {}
        self.player = Counter()
        self.outside = Counter()
        self.seen = set()

    def move(self, t):
        if self.clock and t < self.clock:
            raise ValueError("History cannot move backward.")
        if self.clock and t.year != self.clock.year:
            self.year = Counts()
        self.clock = t
        for days, q in self.active.items():
            start = t - timedelta(days=days)
            while q and q[0].at < start:
                self._window(q.popleft(), days, -1)
        while self.pending and self.pending[0].ready <= t:
            prior = self.pending.popleft()
            for g in prior.maps:
                if g.ref in self.seen:
                    raise ValueError("Duplicate history game.")
                self.seen.add(g.ref)
                self.games += 1
                self.total.update(g, 1)
                if g.at.year == t.year:
                    self.year.update(g, 1)
                for seat in range(2):
                    team = g.teams[seat]
                    for j, c in enumerate(g.picks[seat]):
                        self.patch[g.patch, c] += 1
                        if g.roles[seat]:
                            r = INDEX[g.roles[seat][j]]
                            person = g.players[seat][j]
                            self.player[person, c, r] += 1
                            if (team, r) not in self.latest or self.latest[team, r][
                                0
                            ] < g.at:
                                self.latest[team, r] = (g.at, person)
                for days, q in self.active.items():
                    if g.at >= t - timedelta(days=days):
                        self._window(g, days, 1)
                        # Earlier games of a long series can precede maps in
                        # a series released first. Keep expiry in map order.
                        if q and q[-1].at > g.at:
                            q.append(g)
                            self.active[days] = deque(sorted(q, key=lambda v: v.at))
                        else:
                            q.append(g)

    def _window(self, g, days, step):
        if days != 56:
            self.past[days].update(g, step)
            return
        for i, team in enumerate(g.teams):
            for a, b in combinations(g.picks[i], 2):
                key = (min(a, b), max(a, b), g.league, team)
                self.outside[key] += step
                if self.outside[key] == 0:
                    del self.outside[key]

    def view(self, op):
        self.move(op.cutoff)
        if op.ref in self.seen:
            raise ValueError("The requested game was present in its own history.")
        return Board(self, op)


def missing(mass):
    """Unnormalised probability for the unused role across all assignments.

    Integer weights leave exact ties intact, because all denominators used
    in normalising a champion's five entries cancel in every assignment.
    """
    a, b, c, d = mass
    sums = [0] * 5
    for i, j, k, u, r in PLACES:
        sums[r] += a[i] * b[j] * c[k] * d[u]
    return sums


def normal(row):
    total = sum(row)
    return tuple(x / total for x in row) if total else (0.2,) * 5


def inner(left, right):
    return sum(x * y for x, y in zip(left, right))


class Board:
    """Lives only at one history cutoff, shared across all rankers."""

    def __init__(self, h, op):
        self.history = h
        self.op = op
        self.options = sorted(set(h.total.picked).difference(op.taken))
        self.team = op.teams[1]
        self.annual = h.year
        self.old = h.total
        self.recent = h.past[42]
        self.short = h.past[14]
        self.foreign = defaultdict(set)
        fourth = op.second[-1]
        for (a, b, league, team), n in h.outside.items():
            if league != op.league and fourth in (a, b) and n > 0:
                self.foreign[b if a == fourth else a].add(team)

    def transfer(self, c):
        return (
            self.annual.own_ally[self.team, self.op.second[-1], c],
            len(self.foreign.get(c, ())),
        )

    def simple(self, c):
        return tuple(
            5 + 9 * self.recent.role[c, r] + self.old.role[c, r] for r in ROLE_SET
        )

    def controls(self):
        op = self.op
        exact = missing([self.simple(c) for c in op.second])
        role = max(ROLE_SET, key=exact.__getitem__)
        t = self.team

        def field(c):
            return (-self.recent.picked[c], -self.old.picked[c], c)

        def team(c):
            return (-self.annual.team[t, c], -self.recent.team[t, c], *field(c))

        def lane(c):
            return (-self.recent.role[c, role], *field(c))

        def comfort(c):
            return (-self.annual.lane[t, c, role], *lane(c))

        return {
            name: sorted(self.options, key=criterion)[:2]
            for name, criterion in zip(METHODS[1:], (field, team, lane, comfort))
        }

    def role_weights(self, c, team):
        # Recent roles get most weight. Older observed roles leave a path for
        # a genuine flex even when the local lineup has never shown it.
        return tuple(
            0.08
            + self.old.role[c, r] * 0.015
            + self.annual.role[c, r] * 0.12
            + self.recent.role[c, r]
            + self.short.role[c, r]
            + 3 * self.annual.lane[team, c, r]
            for r in ROLE_SET
        )

    def role_mix(self):
        """Marginalise historical role assignments, never using a live label."""
        op = self.op
        probs = [self.role_weights(c, self.team) for c in op.second]
        open_role = [0.0] * 5
        for i, j, k, fourth, r in PLACES:
            mass = probs[0][i] * probs[1][j] * probs[2][k] * probs[3][fourth]
            # Many lanes are saved for last. Use counts of roles locked
            # fourth then fifth. The pseudocount protects early-season data.
            order = self.old.order[fourth, r] * 0.10 + self.recent.order[fourth, r] + 2
            open_role[r] += mass * order**0.65
        return normal(open_role)

    def contested(self):
        # How likely is the other seat to need each lane at 18–19?
        a, b, c = [
            self.role_weights(champ, self.op.teams[0]) for champ in self.op.first
        ]
        remaining = [0.0] * 5
        for i, j, k, fourth, r in PLACES:
            remaining[r] += a[i] * b[j] * c[k]
        return tuple(2 * x for x in normal(remaining))

    def matrix(self):
        op = self.op
        alltime = self.old
        recent = self.recent
        last = self.short
        annual = self.annual
        us, them = op.teams
        four = op.second[3]
        free = self.role_mix()
        classic = normal(missing([self.simple(c) for c in op.second]))
        contested = self.contested()
        players = tuple(
            self.history.latest.get((them, r), (None, None))[1] for r in ROLE_SET
        )
        a, b = map(Counter, op.previous_bans)
        # A matchup count alone rewards globally common champions. Shrink the
        # ratio to field frequency and separate each side of the draft.
        games = max(1, self.history.games)
        p = {name: alltime.picked[name] / games for name in op.second + op.first}
        for c in self.options:
            x = alltime.picked[c]
            y = recent.picked[c]
            raw = self.role_weights(c, them)
            distribution = normal(raw)
            fit = inner(free, distribution)
            simple_fit = inner(classic, normal(self.simple(c)))
            local = tuple(annual.lane[them, c, r] for r in ROLE_SET)
            common = tuple(recent.role[c, r] for r in ROLE_SET)
            prior = tuple(alltime.role[c, r] for r in ROLE_SET)
            late = tuple(alltime.last_role[c, r] for r in ROLE_SET)
            player = tuple(self.history.player[players[r], c, r] for r in ROLE_SET)
            at_risk = inner(contested, distribution)
            own = annual.team[them, c]
            exposed = annual.team[us, c]
            among = op.second
            past_pair = tuple(alltime.partner[c, n] for n in among)
            past_enemy = tuple(alltime.versus[c, n] for n in op.first)
            ally_residual = tuple(
                log((num + 3) / (3 + 0.44 * p[n] * x))
                for n, num in zip(among, past_pair)
            )
            enemy_residual = tuple(
                log((num + 3) / (3 + 0.56 * p[n] * x))
                for n, num in zip(op.first, past_enemy)
            )
            placed = tuple(annual.own_ally[them, c, n] for n in among)
            moved = self.transfer(c)
            has_recent = recent.team[them, c]
            features = (
                log(0.0001 + fit),
                log(0.0001 + simple_fit),
                fit,
                simple_fit,
                log1p(inner(free, common)),
                log1p(inner(free, prior)),
                log1p(inner(free, late)),
                log1p(inner(free, local)),
                log1p(inner(free, player)),
                float(inner(free, player) > 0.5),
                float(inner(free, local) > 0.5),
                float(inner(free, common) > 0.5),
                log1p(x),
                log1p(y),
                log1p(last.picked[c]),
                log1p(annual.picked[c]),
                log1p(self.history.patch[op.patch, c]),
                log1p(recent.league[op.league, c]),
                log1p(annual.league[op.league, c]),
                log1p(alltime.late[c]),
                log1p(alltime.last[c]),
                log1p(recent.late[c]),
                log1p(recent.last[c]),
                log1p(alltime.seat[c, 1]),
                log1p(recent.banned[c]),
                log1p(last.banned[c]),
                log1p(alltime.banned[c]),
                log1p(alltime.team[them, c]),
                log1p(own),
                log1p(has_recent),
                log1p(last.team[them, c]),
                log1p(annual.own_last[them, c]),
                log1p(annual.ban_against[them, c]),
                log1p(annual.self_ban[them, c]),
                log1p(exposed),
                log1p(exposed * at_risk),
                at_risk,
                at_risk * log1p(y),
                log1p(a[c]),
                log1p(b[c]),
                log1p(sum(past_pair)),
                log1p(sum(past_enemy)),
                sum(ally_residual),
                max(ally_residual),
                min(ally_residual),
                sum(enemy_residual),
                max(enemy_residual),
                min(enemy_residual),
                log1p(sum(placed)),
                log1p(sum(recent.partner[c, n] for n in among)),
                log1p(sum(recent.versus[c, n] for n in op.first)),
                log1p(sum(alltime.counter[c, n] for n in op.first)),
                log1p(sum(alltime.mirrors[c, n] for n in op.first)),
                log1p(alltime.partner[four, c]),
                log1p(alltime.late_pair[four, c]),
                log1p(recent.late_pair[four, c]),
                log1p(alltime.adjacent[four, c]),
                log1p(moved[0]),
                log1p(moved[1]),
                float(moved[0] == 0 and moved[1] >= 2),
            )
            yield features

    def forecast(self, weights):
        if self.op.cutoff != self.history.clock:
            raise ValueError("This board is stale. Rebuild the earlier history.")
        if len(weights) != len(FEATURES):
            raise ValueError("Wrong weight count.")
        scores = {
            c: fsum(a * b for a, b in zip(weights, x))
            for c, x in zip(self.options, self.matrix())
        }
        first = sorted(scores, key=lambda c: (-scores[c], c))[:2]
        return dict(model=first, **self.controls())


FEATURES = tuple(
    """role_log simple_log role_match simple_match lane_recent lane_all lane_last
lane_team lane_player seen_player seen_team seen_field
picks_all picks_42 picks_14 season patch league_42 league_year closer_all last_all
closer_42 last_42 second_all bans_42 bans_14 bans_all
team_all own_year own_42 own_14 own_last ban_against self_ban
their_picks risk_picks risk risk_priority expired_first expired_second
allies enemies ally_excess ally_high ally_low enemy_excess enemy_high enemy_low
team_allies allies_42 enemies_42 counter lane_opponent duo duo_late duo_late_42
duo_both team_duo foreign_duo imported""".split()
)
