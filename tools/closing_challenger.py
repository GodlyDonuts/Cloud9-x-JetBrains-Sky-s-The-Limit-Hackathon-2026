"""Predeclared development challenger. May follow bans visible by turn 17."""

from collections import Counter, deque
from datetime import timedelta
from math import log, log1p

from metis.closing import Chronology, Board, FEATURES, ROLE_SET, inner, normal
from metis.closing_data import opening

EXTENDED = FEATURES + tuple(
    """
open_42 free_pressure recent_last_rate previous_teams own_penalty
ban_us_late ban_them_late best_ban_us best_ban_them
round_two_us round_two_them priority_taken priority_open
lane_exposed max_lanepair max_previous_answers
own_player_own own_player_enemy same_league_14 cross_pressure
shown_deny our_late_chance our_contest our_priority
""".split()
)


class Challenger(Chronology):
    """Count censors, prior late-ban interactions and role-match replies."""

    def __init__(self, rows):
        super().__init__(rows)
        self.extra = self.pending.copy()
        self.blocked = Counter()
        self.recent_queue = deque()
        self.first = Counter()
        self.second = Counter()
        self.emphasis = Counter()
        self.late_exposure = Counter()
        self.dependent = Counter()
        self.last_source = {}
        self.priority = Counter()

    def move(self, t):
        super().move(t)
        threshold = t - timedelta(days=42)
        while self.recent_queue and self.recent_queue[0][0] < threshold:
            _, taken = self.recent_queue.popleft()
            self.blocked.subtract(taken)
        while self.extra and self.extra[0].ready <= t:
            source = self.extra.popleft()
            for i, g in enumerate(source.maps):
                cx = opening(source, i)
                if g.at >= threshold:
                    self.recent_queue.append((g.at, cx.taken))
                    self.blocked.update(cx.taken)
                key = g.picks[1][-1]
                for seat, counts in enumerate((self.first, self.second)):
                    for c in g.bans[seat][-2:]:
                        counts[key, c] += 1
                        self.emphasis[seat, c] += 1
                    for c in g.picks[seat][:3]:
                        for late in g.picks[seat][3:]:
                            self.dependent[c, late] += 1
                for c in g.picks[0][3:]:
                    self.late_exposure[c] += 1
                    self.priority[g.teams[0], c] += 1
        self.recent_queue = deque(sorted(self.recent_queue, key=lambda x: x[0]))

    def view(self, op):
        self.move(op.cutoff)
        return Extra(self, op)


class Extra(Board):
    def matrix(self):
        h = self.history
        recent = self.recent
        old = self.old
        op = self.op
        us, them = op.teams
        visible = tuple(normal(self.role_weights(a, us)) for a in op.first)
        risk = self.contested()
        free = self.role_mix()
        total = len(h.recent_queue)
        gates = [op.bans[0][-2:], op.bans[1][-2:]]

        def assoc(seat, c, counters):
            res = []
            for x in gates[seat]:
                expected = old.last[c] * h.emphasis[seat, x] / max(1, h.games)
                res.append(log((1 + counters[c, x]) / (1 + expected)))
            return res

        for c, features in zip(self.options, super().matrix()):
            p = normal(self.role_weights(c, them))
            open_count = total - h.blocked[c]
            a, b = assoc(0, c, h.first), assoc(1, c, h.second)
            mirrors = [(old.mirrors[c, x] + 2) / (old.picked[x] + 8) for x in op.first]
            encounters = [
                (old.counter[c, x] + 0.5) / (old.picked[x] + 10) for x in op.first
            ]
            pressure = inner(p, free)
            expected = inner(p, risk)
            yield features + (
                log1p(open_count),
                log((recent.last[c] + 1) / (open_count + 10)),
                log((recent.last[c] + 1) / (recent.picked[c] + 3)),
                log1p(old.team[them, c] + self.annual.team[them, c]),
                log1p(self.annual.team[them, c]) * log(pressure + 0.001),
                sum(a),
                sum(b),
                max(a),
                max(b),
                log1p(sum(h.first[c, x] for x in gates[0])),
                log1p(sum(h.second[c, x] for x in gates[1])),
                log1p(h.blocked[c]),
                h.blocked[c] / max(1, total),
                sum(inner(v, p) for v in visible) * log1p(recent.picked[c]),
                log(max(mirrors)),
                log(max(encounters)),
                log1p(sum(h.dependent[x, c] for x in op.second[:3])),
                log1p(sum(h.dependent[x, c] for x in op.first)),
                log1p(self.short.league[op.league, c]),
                log1p(self.annual.lane[us, c, max(ROLE_SET, key=free.__getitem__)]),
                expected * log1p(self.annual.ban_against[us, c]),
                log1p(h.late_exposure[c]),
                expected * log1p(h.late_exposure[c]),
                log1p(h.priority[us, c]),
            )
