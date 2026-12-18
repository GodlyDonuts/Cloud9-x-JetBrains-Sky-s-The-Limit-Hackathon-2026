"""Exact zero-sum certificates for small simultaneous tactical assignments."""

from fractions import Fraction
from itertools import combinations

Q = Fraction


def solve(matrix, rhs):
    """A singular basis contributes no vertex. Accept only exact solutions."""
    a = [[*map(Q, row), Q(b)] for row, b in zip(matrix, rhs, strict=True)]
    n = len(a)
    for i in range(n):
        pivot = next((j for j in range(i, n) if a[j][i]), None)
        if pivot is None:
            return None
        a[i], a[pivot] = a[pivot], a[i]
        a[i] = [x / a[i][i] for x in a[i]]
        for j in range(n):
            if j != i and a[j][i]:
                a[j] = [x - a[j][i] * y for x, y in zip(a[j], a[i])]
    return [row[-1] for row in a]


def guarantee(table):
    """Maximize a lower bound on every column. Enumerate support vertices.

    A vertex with k positive weights has at least k independent tight payoff
    constraints in addition to the normalization equation. This includes
    degenerate faces. Test all constraints after solving each candidate basis.
    """
    m, n = len(table), len(table[0])
    best = None
    ceiling = min(map(max, zip(*table)))
    for k in range(1, min(m, n) + 1):
        for support in combinations(range(m), k):
            for tight in combinations(range(n), k):
                rows = [[table[i][j] for i in support] + [-1] for j in tight]
                z = solve([[1] * k + [0], *rows], [1] + [0] * k)
                if z is None or min(z[:-1]) <= 0 or (best and z[-1] <= best[0]):
                    continue
                v = z[-1]
                p = [Q(0)] * m
                for i, w in zip(support, z[:-1]):
                    p[i] = w
                if all(sum(w * x for w, x in zip(p, col)) >= v for col in zip(*table)):
                    best = (v, p)
                    if v == ceiling:
                        return best
    if best is None:
        raise ArithmeticError("No valid lower-bound certificate.")
    return best


def equilibrium(scores):
    if (
        not scores
        or len(scores) > 6
        or not 1 <= len(scores[0]) <= 6
        or any(len(row) != len(scores[0]) or any(type(x) is not int for x in row) for row in scores)
    ):
        raise ValueError("Use a rectangular matrix of at most six pure actions per side.")
    value, ours = guarantee(scores)
    cost, theirs = guarantee([[-n for n in col] for col in zip(*scores)])
    if value != -cost:
        raise ArithmeticError("The two game certificates disagree.")
    return dict(
        value=str(value), expected=float(value), ours=list(map(str, ours)), theirs=list(map(str, theirs))
    )
