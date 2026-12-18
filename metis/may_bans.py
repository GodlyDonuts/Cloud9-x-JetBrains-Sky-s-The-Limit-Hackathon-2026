"""What does denying the opponent's river setup cost in the May 16 draft?

Cloud9 drafts fourth, then Liquid takes two champions. Cloud9 has to
guarantee its last pick survives both intervening picks. Both ordered bans
range over the exact free patch roster. A bit stands for one Liquid ban.
"""

from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import lru_cache, reduce
from itertools import combinations
from operator import and_, or_
import json

from .catalog import TAGS
from .draft import REPLAYS, completions, picks, snapshot, validate
from .lab import context
from .patches import roster
from .wave import plans, threats

MAY = 120
PAIR_RULES = ("cloud9", "both", "either")
DEFAULT = dict(mega=True, traps=False, familiar="cloud9", deny=True)


def _prior(scout, mapping):
    duo = {r: (scout["lineup"][r], mapping[r]) for r in ("Top", "Jungle")}
    return [
        dict(at=g["at"], vs=g["vs"], game=g["game"], ref=g["reference"])
        for g in scout["games"]
        if all(
            tuple(g.get("players", {}).get(r, ())[:2]) == pair
            for r, pair in duo.items()
        )
    ]


def _defense(mapping, tags):
    return {
        job: [c for c in mapping.values() if job in tags[c]]
        for job in ("reset", "start", "anchor", "side")
    }


def _plan(r):
    return dict(mode=r.mode, tools=r.tags, assignment=r.seats[0])


@dataclass
class Line:
    fourth: str
    last: str
    mapping: dict
    past: list
    mode: str
    tools: dict
    failures: dict
    assignment: dict

    def available(self, a, b):
        return self.fourth not in (a, b) and self.last not in (a, b)


def _lines(state, free, ours, theirs, deny):
    """Never merge seat assignments with different pair records."""
    tags, staff = state["tags"], state["scouts"]["F"]
    tokens = dict.fromkeys(free, 0)
    answers = defaultdict(list)
    for route in plans(theirs, state, tokens):
        answers[route.pair].append(route)
    their_tools = {p: _defense(m[0], tags) for p, m in theirs.items()}
    lines = []
    for pair, maps in sorted(ours.items()):
        for mapping in maps:
            if {mapping["Top"], mapping["Jungle"]} != set(pair):
                raise ValueError("Use a board with both top and jungle open.")
            past = _prior(staff, mapping)
            defense = _defense(mapping, tags)
            for route in plans({pair: [mapping]}, state, tokens):
                for fourth, last in (pair, pair[::-1]):
                    failures = {}
                    for enemy, tools in their_tools.items():
                        if fourth in enemy:
                            continue
                        if last in enemy:
                            failures[enemy] = "stolen"
                        elif threats(route, tools, False):
                            failures[enemy] = "ours"
                        elif deny and any(
                            not threats(r, defense, False) for r in answers[enemy]
                        ):
                            failures[enemy] = "theirs"
                    lines.append(
                        Line(
                            fourth,
                            last,
                            mapping,
                            past,
                            route.mode,
                            route.tags,
                            failures,
                            route.seats[0],
                        )
                    )
    lines.sort(key=lambda c: (-len(c.past), c.fourth, c.last, c.mode))
    return lines, answers


class Board:
    def __init__(self, *, mega=True, traps=False, familiar="cloud9", deny=True):
        games = snapshot(MAY)
        games[-1] = prefix = games[-1][:14]
        edits = {}
        if not mega:
            edits["Gnar"] = sorted(set(TAGS["Gnar"]) - {"start"})
        if traps:
            edits["Caitlyn"] = sorted(set(TAGS["Caitlyn"]) | {"zone"})
        self.state = state = context(
            dict(id=MAY, games=games, minimum=2, opponentMinimum=1, traits=edits)
        )
        if state["first"] != "Team Liquid" or len(prefix) != 14:
            raise ValueError("The May board needs Liquid first through action 14.")
        unavailable = validate(games) | set(prefix)
        self.free = sorted(roster(state["patch"]) - unavailable)
        self.bit = bits = {n: 1 << i for i, n in enumerate(self.free)}
        self.full = sum(bits.values())
        own = completions(picks(prefix, "S"), state["pools"]["F"], unavailable)
        enemy = completions(picks(prefix, "F"), state["pools"]["S"], unavailable)
        if familiar == "both":
            scout = state["scouts"]["S"]
            eligible = {
                p: [m for m in maps if _prior(scout, m)] for p, maps in enemy.items()
            }
            enemy = {p: maps for p, maps in eligible.items() if maps}
        lines, self.routes = _lines(state, self.free, own, enemy, deny)
        self.lines = [c for c in lines if c.past or familiar == "either"]
        self.enemy = enemy
        self.deny = deny
        self.masks = {p: bits[p[0]] | bits[p[1]] for p in enemy}
        self.cache = {}
        self.fourths = defaultdict(list)
        for i, c in enumerate(self.lines):
            self.fourths[c.fourth].append(i)
        self.relevant = set().union(
            *self.masks, *((c.fourth, c.last) for c in self.lines)
        )

    def _front(self, a):
        """A second ban must hit every breaking pair left after the first.

        Never claim success by deleting the opponent’s entire pool. A fourth
        pick is public. Liquid may still take the intended fifth.
        """
        bits, full = self.bit, self.full
        available = {}
        for fourth in self.fourths:
            pairs = [v for p, v in self.masks.items() if a not in p and fourth not in p]
            available[fourth] = full & ~bits[fourth] & ~reduce(and_, pairs, full)
        fixed = []
        for c in self.lines:
            threats_left = (self.masks[p] for p in c.failures if a not in p)
            mask = (
                available[c.fourth] & ~bits[c.last] & reduce(and_, threats_left, full)
            )
            fixed.append(0 if a in (c.fourth, c.last) else mask)
        return fixed, available

    def coverage(self, a):
        key = a if a in self.relevant else None
        if key not in self.cache:
            self.cache[key] = self._front(key)
        return [mask & ~self.bit[a] for mask in self.cache[key][0]]

    def adaptive(self, a):
        """Same fourth. Allow a different last and jobs for each visible pair."""
        key = a if a in self.relevant else None
        self.coverage(a)
        available = self.cache[key][1]
        covered = 0
        for fourth, ids in self.fourths.items():
            if fourth == a:
                continue
            options = [self.lines[i] for i in ids if self.lines[i].last != a]
            permitted = available[fourth] & ~self.bit[a]
            for p, banned in self.masks.items():
                if fourth in p or a in p:
                    continue
                # Either this pair disappears or some intact line answers it.
                answers = banned
                for line in options:
                    if p not in line.failures:
                        answers |= self.full ^ self.bit[line.last]
                permitted &= answers
                if not permitted:
                    break
            covered |= permitted
        return covered

    def surface(self, *, adaptive=False):
        lookup = {}
        result = {}
        for name in self.free:
            key = name if name in self.relevant else None
            if key not in lookup:
                mask = (
                    self.adaptive(name)
                    if adaptive
                    else reduce(or_, self.coverage(name), 0)
                )
                lookup[key] = mask.bit_count()
            result[name] = lookup[key]
        return result

    def menu(self, a):
        """Find all one- and two-line covers of every defensible ban."""
        masks = self.coverage(a)
        target = reduce(or_, masks, 0)
        ids = [i for i, b in enumerate(masks) if b]
        singles = [(i,) for i in ids if masks[i] == target]
        pairs = [
            (i, j) for i, j in combinations(ids, 2) if masks[i] | masks[j] == target
        ]
        winners = singles or pairs
        return dict(
            target=target.bit_count(),
            best=max((m.bit_count() for m in masks), default=0),
            count=len(winners),
            chosen=list(winners[0]) if winners else [],
            live=ids,
        )

    def failures(self, i, a, b):
        return {
            p: why
            for p, why in self.lines[i].failures.items()
            if a not in p and b not in p
        }


@lru_cache(maxsize=16)
def board(mega=True, traps=False, familiar="cloud9", deny=True):
    return Board(mega=mega, traps=traps, familiar=familiar, deny=deny)


def _report(study, first, second, selected):
    masks = study.coverage(first)
    menu = study.menu(first)
    totals = study.surface()
    replies = {
        n: sum(bool(mask & study.bit[n]) for mask in masks)
        for n in study.free
        if n != first
    }
    lines = {}
    order = []
    for i, line in enumerate(study.lines):
        active = line.available(first, second)
        if not active and i not in menu["chosen"]:
            continue
        works = bool(masks[i] & study.bit[second])
        lines[i] = dict(
            index=i,
            fourth=line.fourth,
            last=line.last,
            mode=line.mode,
            prior=len(line.past),
            covered=masks[i].bit_count(),
            active=active,
            works=works,
        )
        if active:
            order.append(i)
    order.sort(
        key=lambda i: (
            not lines[i]["works"],
            i not in menu["chosen"],
            -lines[i]["covered"],
            i,
        )
    )
    if selected is None:
        selected = order[0] if order else None
    elif type(selected) is not int or selected not in order:
        raise ValueError("Choose a line surviving both bans.")
    result = dict(
        first=first,
        second=second,
        totals=totals,
        replies=replies,
        menu=menu,
        lines=lines,
        order=order,
        adaptive=study.adaptive(first).bit_count(),
        covering=[name for name, n in totals.items() if n == len(replies)],
        selected=selected,
        opponents=len(study.enemy),
        opening=[picks(study.state["games"][-1], k) for k in "SF"],
    )
    if selected is None:
        return result

    line = study.lines[selected]
    failures = study.failures(selected, first, second)
    defense = _defense(line.mapping, study.state["tags"])
    review = []
    for pair, maps in sorted(study.enemy.items()):
        if set(pair).intersection((first, second, line.fourth)):
            continue
        why = failures.get(pair)
        their_plan = None
        if why == "theirs":
            their_plan = _plan(
                next(r for r in study.routes[pair] if not threats(r, defense, False))
            )
        review.append(
            dict(
                pair=pair,
                why=why,
                together=len(_prior(study.state["scouts"]["S"], maps[0])),
                tools=_defense(maps[0], study.state["tags"]),
                plan=their_plan,
            )
        )
    review.sort(
        key=lambda p: (not p["why"], p["why"] != "theirs", -p["together"], p["pair"])
    )
    if lines[selected]["works"] != (bool(review) and not failures):
        raise AssertionError("Incorrect ban coverage.")
    result.update(
        trial=dict(
            prior=line.past,
            assignment=line.assignment,
            tools=line.tools,
            defense=defense,
            counts=dict(Counter(failures.values())),
            bad=len(failures),
            pairs=review,
            roles={r: study.state["scouts"]["F"]["lineup"][r] for r in line.mapping},
        ),
    )
    return result


def api(query):
    if query == {"mode": "record"}:
        return dict(actions=REPLAYS[MAY]["actions"], key="c" + str(MAY))
    if set(query) - set(DEFAULT) - {"first", "second", "line"}:
        raise ValueError("Unknown May draft setting.")
    opts = {k: query.get(k, v) for k, v in DEFAULT.items()}
    if opts["familiar"] not in PAIR_RULES or any(
        type(opts[k]) is not bool for k in ("traps", "mega", "deny")
    ):
        raise ValueError(
            "Choose the prior pair policy, setup rule and ability credits."
        )
    study = board(**opts)
    first, second = query.get("first", "Naafiri"), query.get("second", "Gnar")
    if first not in study.free or second not in study.free or first == second:
        raise ValueError("Choose two different bans available at turn 14.")
    return dict(settings=opts, **_report(study, first, second, query.get("line")))


def controls():
    scenarios = {
        "catalog": {},
        "noMega": dict(mega=False),
        "traps": dict(traps=True),
        "both": dict(familiar="both"),
        "either": dict(familiar="either"),
        "oneWay": dict(deny=False),
    }
    results = {}
    for key, options in scenarios.items():
        study = board(**{**DEFAULT, **options})
        surface = study.surface()
        adaptive = study.surface(adaptive=True)
        size = len(surface) - 1
        if any(surface[a] > adaptive[a] for a in surface):
            raise AssertionError(
                "Waiting can never remove an available fixed response."
            )
        results[key] = dict(
            possible=len(surface) * size,
            coverage=sum(surface.values()),
            forcing=sum(n == size for n in surface.values()),
            adaptive=sum(adaptive.values()),
            adaptiveForcing=sum(n == size for n in adaptive.values()),
            menu=study.menu("Gnar"),
            opponents=len(study.enemy),
        )
    return results


if __name__ == "__main__":
    print(json.dumps(controls(), indent=2))
