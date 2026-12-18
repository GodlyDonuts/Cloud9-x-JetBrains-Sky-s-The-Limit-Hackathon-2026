"""Independent replay of the sequential switch from literal draft positions.

Do not use Hinge, Wave plans, or route masks to generate the answers. Enumerate
the actual role assignments left after each unordered ban combination. One
co-start signature may support multiple duty plans. On each complete ban line the
optimum never needs more than two cards. Explicitly reject any case in which a
larger book could improve the cost. Compare to the solver only at the end.
"""

from itertools import combinations, permutations, product
from collections import defaultdict

from metis.catalog import CHAMPIONS, ROLES
from metis.draft import snapshot, picks, validate
from metis.lab import DEFAULT, context

OTHER = "Other"


def completions(visible, pools, blocked):
    choices = defaultdict(list)
    # Try all ordered role allocations, regardless of champion metadata.
    for slots in permutations(ROLES):
        roles = dict(zip(slots, visible))
        if not all(name in pools[r] for r, name in roles.items()):
            continue
        a, b = slots[3:]
        for x, y in product(pools[a], pools[b]):
            if x in blocked or y in blocked or x >= y:
                continue
            choices[x, y].append({**roles, a: x, b: y})
    return choices


def duties(roles, tags):
    names = list(roles.values())
    if sum("start" in tags.get(c, []) for c in names) >= 2 and any(
        "zone" in tags.get(c, []) for c in names
    ):
        yield ("river", None, None, None)
    for position in ("Mid", "Top"):
        solo = roles[position]
        if "side" not in tags.get(solo, []):
            continue
        four = [c for c in names if c != solo]
        for first, second in product(four, repeat=2):
            if "clear" in tags.get(first, []) and "move" in tags.get(second, []):
                yield ("side", solo, first, second)


def clears(roles, tags, opponent, job):
    names = list(roles.values())

    def n(action, group):
        return sum(action in tags.get(c, []) for c in group)

    if job[0] == "river":
        return n("start", names) > n("reset", opponent) or n("reach", names) > n(
            "anchor", opponent
        )
    return n("reset", [c for c in names if c != job[1]]) >= n("start", opponent)


def price(mapping, pair, scout):
    names = tuple(sorted((r, c) for r, c in mapping.items() if c in pair))
    for g in scout["games"]:
        if all(
            tuple(g.get("players", {}).get(role, [])[:2]) == (scout["lineup"][role], c)
            for role, c in names
        ):
            return None
    return names


def rank(menus, target):
    affordable = None
    compact = None
    cards = [(names, cost) for names, cost in menus if names]
    all_gaps = target.difference(*(a for a, _ in cards))
    if all_gaps:
        return None, None
    # Direct enumeration of every single card and unordered two-card book.
    for n in (1, 2):
        for selected in combinations(cards, n):
            if set.union(*(picks for picks, _ in selected)) == target:
                cost = len({cost for _, cost in selected} - {None})
                affordable = min(affordable or (100, 100), (cost, n))
                compact = min(compact or (100, 100), (n, cost))
    if not affordable:
        raise ValueError("A larger menu may be required.")
    # Could more cards achieve a smaller novelty count? Even the union of
    # ALL cards allowed under each cheaper set of role pairs must miss.
    for size in range(affordable[0]):
        for cheaper in combinations({c for _, c in cards} - {None}, size):
            if not target.difference(
                *(p for p, c in cards if c is None or c in cheaper)
            ):
                raise ValueError("A larger menu could cost fewer unseen pairs.")
    return affordable, compact


def pair_result(prefix, state, one, two):
    bans = prefix + [one, two]
    locked = validate(state["games"][:-1] + [bans])
    unavailable = set(bans).union(locked)
    home = picks(prefix, "F")
    away = picks(prefix, "S")
    our = completions(home, state["pools"]["F"], unavailable)
    their = completions(away, state["pools"]["S"], unavailable)
    opening = defaultdict(set)
    for x, y in their:
        opening[x].add(y)
        opening[y].add(x)
    if not opening:
        return None
    cards = []
    passed = {}
    common = defaultdict(list)
    for pair, seats in our.items():
        for roles in seats:
            for job in duties(roles, state["tags"]):
                wins = set()
                for fourth, lasts in opening.items():
                    valid = lasts.difference(pair)
                    if fourth in pair or not valid:
                        continue
                    if all(
                        clears(roles, state["tags"], away + [fourth, last], job)
                        for last in valid
                    ):
                        wins.add(fourth)
                        common[fourth].append(set(pair))
                if wins:
                    cost = price(roles, pair, state["scouts"]["F"])
                    cards.append((wins, cost))
                    passed[tuple(sorted(roles.items())), job] = (wins, cost)
    familiar, compact = rank(cards, set(opening))
    if familiar is None:
        return None
    return dict(
        familiar=familiar,
        passed=passed,
        compact=compact,
        cover=(0, 0),
        fourths={x: set.intersection(*common[x]) for x in opening},
    )


def calculate():
    games = snapshot(DEFAULT)
    games[-1] = games[-1][:14]
    state = context(
        dict(
            games=games, minimum=2, opponentMinimum=1, playerMinimum=1, sequential=True
        )
    )
    blocked = set(state["locked"] + games[-1])
    # Independently reconstruct the featured 26.11 public roster. Riot's
    # 16.11.1 manifest contains every catalog name except Locke.
    if state["patch"] != "26.11":
        raise AssertionError("This independent check is tied to the June draft.")
    legal = sorted(set(CHAMPIONS) - {"Locke"} - blocked)
    active = set()
    for seat in "FS":
        for pair in completions(picks(games[-1], seat), state["pools"][seat], blocked):
            active.update(pair)
    cache = {}
    menus = defaultdict(dict)

    def code(x):
        return x if x in active else OTHER

    # Every ordered pair appears. Exchanging the last two bans changes no pick
    # availability, and names outside both opening pools remove no option.
    for one, two in combinations(legal, 2):
        effects = tuple(sorted([code(one), code(two)]))
        if effects not in cache:
            cache[effects] = pair_result(games[-1], state, one, two)
        result = cache[effects]
        if result:
            menus[one][two] = menus[two][one] = result
    answer = {}
    for objective in ("familiar", "compact", "cover"):
        actual = {}
        ban = defaultdict(set)
        keep = defaultdict(set)
        for name in legal:
            if not menus[name]:
                actual[name] = (None, [], {})
                continue
            best = min(x[objective] for x in menus[name].values())
            replies = sorted(c for c, r in menus[name].items() if r[objective] == best)
            common = set.intersection(
                *(set(menus[name][c]["fourths"]) for c in replies)
            )
            forced = {
                x: set.intersection(*(menus[name][c]["fourths"][x] for c in replies))
                for x in common
            }
            actual[name] = (
                best,
                replies,
                {x: sorted(v) for x, v in forced.items() if v},
            )
            for x in common:
                if len(replies) == 1:
                    ban[x, replies[0]].add(name)
                for c in forced[x]:
                    keep[x, c].add(name)
        pairs = {
            (x, c): (len(ban[x, c]), len(keep[x, c]))
            for x, c in ban.keys() & keep.keys()
        }
        answer[objective] = (actual, pairs)
    return legal, active, len(cache), answer, whole(cache, active)


def whole(cache, active):
    """Global brute force, including arbitrary numbers of role-matched prior cards."""
    price_by_card = {}
    tests = defaultdict(list)
    for (a, b), row in cache.items():
        if not row:
            continue
        by_fourth = {c: set() for c in row["fourths"]}
        for card, (wins, cost) in row["passed"].items():
            price_by_card[card] = cost
            for fourth in wins:
                by_fourth[fourth].add(card)
        choices = sorted(by_fourth.values(), key=len)
        tests[a].append(choices)
        if a != b:
            tests[b].append(choices)
    if set(tests) != (active | {OTHER}):
        raise ValueError("No comprehensive menus exist.")
    clauses = sorted(tests.values(), key=len)

    def covers(menu):
        for first in clauses:
            if not any(all(not s.isdisjoint(menu) for s in second) for second in first):
                return False
        return True

    if covers({c for c, v in price_by_card.items() if v is None}):
        raise ValueError("Already covered with no novelty.")
    single = set()
    for pair in set(price_by_card.values()) - {None}:
        if covers({c for c, v in price_by_card.items() if v is None or v == pair}):
            single.add(pair)
    if not single:
        raise ValueError("A second new pair is needed.")
    best = {}
    witnesses = defaultdict(set)
    for size in range(1, 5):
        for candidate in combinations(price_by_card, size):
            cost = len({price_by_card[c] for c in candidate} - {None})
            if cost in best and best[cost] < size:
                continue
            if covers(set(candidate)):
                best[cost] = size
                witnesses[cost].add(frozenset(candidate))
    if 1 not in best:
        raise ValueError("Minimum novel menu exceeds four cards.")
    shortest = min(best, key=lambda n: (best[n], n))
    return (single, (shortest, best[shortest]), (1, best[1]), witnesses)


def verify():
    legal, active, n, answers, global_result = calculate()
    print(
        len(legal) * (len(legal) - 1), "ordered bans,", n, "distinct unordered effects"
    )
    from metis.switch import study

    for objective, (rows, pairs) in answers.items():
        r = study("sequential", objective)
        lookup = {a["name"]: a for a in r["arms"]}
        for name in legal:
            a = lookup[name if name in active else OTHER]
            candidates = sorted(
                c
                for c in legal
                if c != name and (c if c in active else OTHER) in a["groups"]
            )
            got = (a["score"], candidates, a["forced"])
            if got != rows[name]:
                raise ValueError((objective, name, got, rows[name]))
        solver = {
            (t["fourth"], t["champion"]): (t["banCount"], t["needCount"])
            for t in r["reversals"]
        }
        if solver != pairs:
            raise ValueError((objective, pairs, solver))
        print(objective, pairs)
    from metis.whole_book import api

    single, shortest, familiar, witnesses = global_result
    output = api({})
    if {tuple(sorted(q["roles"].items())) for q in output["oneNew"]} != single:
        raise ValueError("Different one-pair allowances")
    for key, score in (("minimumBook", shortest), ("book", familiar)):
        result = output[key]
        if (result["newPairs"], result["plans"]) != score:
            raise ValueError((key, score))
        solution = frozenset(
            (
                tuple(sorted(c["mapping"].items())),
                tuple(c[k] for k in ("mode", "solo", "holder", "mover")),
            )
            for c in output["cards"]
            if c["id"] in result["ids"]
        )
        if solution not in witnesses[score[0]]:
            raise ValueError("Returned set is missing from the independent search.")
        print(key, score, "tied minimal witnesses", len(witnesses[score[0]]))
    print("Single novelty options", sorted(single))


if __name__ == "__main__":
    verify()
