"""Prior-only S4 reply ranking and public LCS replay."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from functools import lru_cache
from hashlib import sha256
from math import sqrt
from pathlib import Path
from random import Random
import json

from .catalog import CHAMPIONS, LANES, ROLES
from .draft import ARCHIVE, assignments, completions, picks

METHOD = "conditional-s4"
MODELS = (METHOD, "league-s4", "club-use", "recent-league-s4", "context-free-s4")
BASELINES = MODELS[1:4]
CUTOFF = datetime(2026, 6, 1)
PROTOCOL_SHA256 = "d19a3f74028fd962b1b6ded53c801bd6ef6c807bf7b29b8781f0a04a02accff4"
CATALOG_POOLS = {role: frozenset(c for c in CHAMPIONS if role in LANES[c]) for role in ROLES}


@dataclass(frozen=True)
class Window:
    game: dict
    opened: tuple
    faced: tuple
    legal_exclusions: frozenset
    weight: float

    @property
    def pick(self):
        return self.game["actions"][16]


@lru_cache(maxsize=65536)
def _roles(opened, champion):
    return frozenset(role for a in assignments(opened + (champion,), CATALOG_POOLS)
                     for role, name in a.items() if name == champion)


def _prior_exclusions(games):
    return set(games[-1]).union(*(picks(game) for game in games[:-1]))


def _as_time(game):
    return datetime.fromisoformat(game["at"])


def _weights(past):
    if not past:
        return {}
    starts = [_as_time(game) for game in past]
    latest = max(starts)
    return {start: 2 ** (-(latest - start).total_seconds() / (60 * 86400))
            for start in sorted(set(starts))}


def _visible_context(prefix):
    return tuple(sorted(picks(prefix, "S"))), tuple(sorted(picks(prefix, "F")))


def _history(past, team):
    """Historical windows use only the exclusions visible before their own S4."""
    weights = _weights(past)
    locked = defaultdict(set)
    windows = []
    counts = {True: Counter(), False: Counter()}
    decayed_counts = {True: Counter(), False: Counter()}
    decayed_games = Counter()
    for game in sorted(past, key=lambda g: (g["series"], g["game"])):
        weight = weights[_as_time(game)]
        actions = game["actions"]
        opened, faced = _visible_context(actions[:16])
        series_locks = locked[game["series"]]
        windows.append(Window(game, opened, faced, frozenset(series_locks.union(actions[:16])), weight))
        series_locks.update(picks(actions))
        for seat, field in (("S", "second"), ("F", "first")):
            is_club = game[field] == team
            decayed_games[is_club] += weight
            for c in picks(actions, seat):
                counts[is_club][c] += 1
                decayed_counts[is_club][c] += weight
    return windows, counts, decayed_counts, decayed_games


def _example(window, same, other, same_depth, role_match):
    game = window.game
    return dict(at=game["at"], series=game["series"], game=game["game"], patch=game["patch"],
                against=game["first"], picked=window.pick, sharedOpens=sorted(same),
                sharedOpposingOpens=sorted(other), sameDepth=same_depth,
                sharedCatalogRoles=[r for r in ROLES if r in role_match], candidateAvailable=True)


def _scores(champion, team, opened, faced, depth, history):
    windows, counts, decay, decayed_games = history
    current_roles = _roles(opened, champion)
    opportunities, selections = Counter(), Counter()
    context_opens, context_picks = Counter(), Counter()
    decay_opens, decay_picks = Counter(), Counter()
    recent_league_s4 = 0
    examples = {}
    for w in windows:
        club = w.game["second"] == team
        selected = w.pick == champion
        if selected:
            recent_league_s4 += w.weight
        if champion in w.legal_exclusions:
            continue
        same = set(opened).intersection(w.opened)
        other = set(faced).intersection(w.faced)
        same_depth = (depth == 1) == (w.game["game"] == 1)
        roles = current_roles.intersection(_roles(w.opened, champion))
        context = 1 + (len(same) + len(other)) / 3 + .25 * same_depth + .5 * bool(roles)

        opportunities[club] += 1
        selections[club] += selected
        decay_opens[club] += w.weight
        decay_picks[club] += w.weight * selected
        context_opens[club] += w.weight * context
        context_picks[club] += w.weight * context * selected
        if club:
            key = (len(same) + len(other), same_depth, w.game["at"], w.game["series"], w.game["game"])
            if selected not in examples or key > examples[selected][0]:
                examples[selected] = (key, _example(w, same, other, same_depth, roles))

    other_use = (1 + decay[False][champion]) / (20 + decayed_games[False])
    experience = sqrt((2 + decay[True][champion]) / (2 + decayed_games[True] * other_use))
    league_rate = (.25 + context_picks[False]) / (25 + context_opens[False])
    score = (context_picks[True] + 24 * league_rate * experience) / (24 + context_opens[True])
    bare_rate = (.25 + decay_picks[False]) / (25 + decay_opens[False])
    bare_score = (decay_picks[True] + 24 * bare_rate * experience) / (24 + decay_opens[True])
    league_s4 = selections.total()
    league_picks = counts[True][champion] + counts[False][champion]
    orders = {METHOD: (score,), "league-s4": (league_s4, league_picks),
              "club-use": (counts[True][champion], league_s4),
              "recent-league-s4": (recent_league_s4, league_picks), "context-free-s4": (bare_score,)}
    row = dict(champion=champion, score=score, roles=[r for r in ROLES if r in current_roles],
               factors=dict(clubPicks=counts[True][champion], clubS4Picks=selections[True],
                            clubS4Open=opportunities[True], otherS4Picks=selections[False],
                            otherS4Open=opportunities[False], experienceMultiplier=experience,
                            weightedClubS4Picks=context_picks[True], weightedClubS4Open=context_opens[True],
                            pooledS4Rate=league_rate, contextFreeScore=bare_score),
               examples=dict(support=examples.get(True, (None, None))[1],
                             counterexample=examples.get(False, (None, None))[1]))
    return row, orders


def _sort(tables, method):
    return sorted(tables, key=lambda c: (*(-s for s in tables[c][1][method]), c))


def _rank(past, team, games, candidates):
    if not games or len(games[-1]) != 16 or any(len(game) != 20 for game in games[:-1]):
        raise ValueError("Use complete earlier games and a 16-action visible draft.")
    candidates = sorted(set(candidates))
    if set(candidates).intersection(_prior_exclusions(games)):
        raise ValueError("Reply candidates must be available after visible actions and Fearless locks.")
    opened, faced = _visible_context(games[-1])
    historical = _history(past, team)
    tables = {c: _scores(c, team, opened, faced, len(games), historical) for c in candidates}
    club_windows = [window.game for window in historical[0] if window.game["second"] == team]
    return tables, club_windows


def rank(past, team, games, candidates):
    """Return a model-derived reply order, raw history counts and comparable examples.

    past must contain whole, cutoff-safe archive series. games must contain complete
    previous in-series drafts and exactly 16 visible actions from the current game.
    candidates are the legal, reachable S4 champions chosen by the caller. Any legal
    candidate edited into a role can be ranked. Displayed roles use the catalog.
    """
    tables, windows = _rank(past, team, games, candidates)
    rows = [dict(tables[c][0], rank=i) for i, c in enumerate(_sort(tables, METHOD), 1)]
    return dict(method=METHOD, priorS4Games=len(windows),
                priorS4Series=len({w["series"] for w in windows}), rows=rows)


def _valid_series(archive):
    by_series = defaultdict(list)
    for game in archive:
        by_series[game["series"]].append(game)
    valid = []
    rejected = []
    for series, games in sorted(by_series.items()):
        games = sorted(games, key=lambda g: g["game"])
        starts = [_as_time(g) for g in games]
        teams = {games[0]["first"], games[0]["second"]}
        patches = {g["patch"] for g in games}
        locked = set()
        for index, game in enumerate(games, 1):
            actions = game["actions"]
            if (not series or index > 5 or index != game["game"]
                    or len(teams) != 2 or "" in teams or teams != {game["first"], game["second"]}
                    or len(patches) != 1 or "" in patches
                    or (index > 1 and starts[index-2] >= starts[index-1])
                    or len(actions) != 20 or len(set(actions)) != 20
                    or any(not isinstance(c, str) or not c.strip() for c in actions)
                    or locked.intersection(actions)):
                rejected.append(series)
                break
            locked.update(picks(actions))
        else:
            valid.append((starts[0], starts[-1], games))
    return sorted(valid, key=lambda s: (s[0], s[2][0]["series"])), rejected


def _benchmark_support(past, game, visible):
    """Catalog/club-history support with a legal continuation for both seats."""
    denied = _prior_exclusions(visible)
    counts = {game[seat]: Counter() for seat in ("first", "second")}
    for known in past:
        for field, seat in (("first", "F"), ("second", "S")):
            if known[field] in counts:
                counts[known[field]].update(picks(known["actions"], seat))
    ends = {}
    for field, seat in (("first", "F"), ("second", "S")):
        opened = picks(visible[-1], seat)
        eligible = {c for c, n in counts[game[field]].items() if n >= 2}.union(opened)
        pools = {r: sorted(CATALOG_POOLS[r].intersection(eligible)) for r in ROLES}
        ends[field] = [frozenset(pair) for pair in completions(opened, pools, denied)]
    return sorted({c for second_pair in ends["second"]
                   if any(second_pair.isdisjoint(first_pair) for first_pair in ends["first"])
                   for c in second_pair})


def _series_rows(valid):
    for starts, _, series in valid:
        if starts < CUTOFF:
            continue
        past = [g for _, earlier_end, earlier in valid
                if earlier_end.date() < starts.date() and earlier_end + timedelta(hours=6) <= starts
                for g in earlier]
        earlier_in_series = []
        for game in series:
            visible = earlier_in_series + [game["actions"][:16]]
            actual = game["actions"][16]
            candidates = _benchmark_support(past, game, visible)
            tables, _ = _rank(past, game["second"], visible, candidates)
            ranks = {}
            if actual in tables:
                ranks = {m: _sort(tables, m).index(actual) + 1 for m in MODELS}
            yield dict(series=game["series"], first=game["first"], second=game["second"],
                       at=game["at"], game=game["game"], patch=game["patch"],
                       available=actual not in _prior_exclusions(visible),
                       inCatalog=actual in LANES, actual=actual, candidates=len(tables), ranks=ranks)
            earlier_in_series.append(game["actions"])


def _interval(values):
    if not values:
        return None
    values.sort()
    last = len(values) - 1
    return [values[round(.025 * last)], values[round(.975 * last)]]


def _rmrr(rank):
    return 1 / rank if rank else 0


def _uncertainty(rows):
    # Store additive per-series sufficient statistics, preserving map weight.
    # Refit is not appropriate here because each forecast already has a prior-only cutoff.
    per_series = defaultdict(list)
    for row in rows:
        per_series[row["series"]].append(row)
    clusters = []
    references = (*BASELINES, "context-free-s4")
    for group in per_series.values():
        covered = [row["ranks"] for row in group if row["ranks"]]
        differences = [sum(_rmrr(r[METHOD]) - _rmrr(r[base]) for r in covered)
                       for base in references]
        clusters.append((len(group), len(covered), *differences))
    if not clusters:
        return dict(coverage=None, pairedMrr={base: None for base in references})
    random = Random(20261217)
    coverage, changes = [], defaultdict(list)
    for _ in range(4000):
        drawn = random.choices(clusters, k=len(clusters))
        trials, covered, *delta = [sum(values) for values in zip(*drawn)]
        coverage.append(covered / trials)
        if covered:
            for base, d in zip(references, delta):
                changes[base].append(d / covered)
    return dict(coverage=_interval(coverage),
                pairedMrr={base: _interval(changes[base]) for base in references})


def _summarize(rows):
    in_support = [row for row in rows if row["ranks"]]
    n = len(rows)
    k = len(in_support)
    totals = {}
    for method in MODELS:
        rs = [r["ranks"][method] for r in in_support]
        rr = sum(_rmrr(rank) for rank in rs)
        totals[method] = dict(top1=sum(rank == 1 for rank in rs),
                              top3=sum(rank <= 3 for rank in rs),
                              withinMrr=rr / k if k else None, overallMrr=rr / n if n else None)
    menu = [row["candidates"] for row in rows]
    return dict(games=n, series=len({r["series"] for r in rows}),
                patches=dict(sorted(Counter(r["patch"] for r in rows).items())),
                legal=sum(r["available"] for r in rows),
                catalogLegal=sum(r["inCatalog"] and r["available"] for r in rows),
                supported=k, supportedSeries=len({r["series"] for r in in_support}),
                menus=dict(empty=sum(not count for count in menu), minimum=min(menu, default=0),
                           maximum=max(menu, default=0), mean=sum(menu) / n if n else None),
                ranking=totals, intervals=_uncertainty(rows))


def benchmark(archive=ARCHIVE):
    """Run the frozen series-prequential replay and return results and game-level ranks."""
    valid, rejected = _valid_series(archive)
    rows = list(_series_rows(valid))
    primary = _summarize(rows)
    intervals = primary["intervals"]["pairedMrr"]
    success = (primary["games"] > 0 and primary["supported"] / primary["games"] >= .7
               and primary["supportedSeries"] >= 20
               and all(intervals[b] and intervals[b][0] > 0 for b in BASELINES))
    return dict(method=METHOD, success=success, primary=primary,
                cloud9First=_summarize([r for r in rows if r["first"] == "Cloud9"]),
                rejectedSeries=rejected, rows=rows)


def main():
    protocol = Path(__file__).resolve().parents[1] / "docs" / "REPLY_PROTOCOL.md"
    digest = sha256(protocol.read_bytes()).hexdigest()
    if digest != PROTOCOL_SHA256:
        raise SystemExit("Reply-ranking protocol changed since the frozen replay definition.")
    print(json.dumps(benchmark(), indent=2))


if __name__ == "__main__":
    main()
