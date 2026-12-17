"""Can first selection take every recorded partner of the fourth pick?

Read the draft through the end of round-two bans only. Match the two closing
names to actual players and roles. Preserve every flex and at least one real
reply. See docs/PARTNER_PROTOCOL.md for the retrospective population check.
"""

from __future__ import annotations

from collections import defaultdict
from functools import lru_cache
import json

from .catalog import ROLES
from .draft import ARCHIVE, REPLAYS, completions, picks, snapshot, validate
from .lab import DEFAULT, context
from .wave import (
    Route,
    assignments,
    credit,
    first_seat,
    threats,
    OTHER,
    settings,
    load,
)

DRAFTS = {(g["series"], g["game"]): g["actions"] for g in ARCHIVE}
VARIANTS = {"base": (2, 1), "bothTwo": (2, 2), "bothOne": (1, 1)}


def mapped_pair(mapping, pair):
    return tuple((role, mapping[role]) for role in ROLES if mapping[role] in pair)


def records(scout):
    """Index prior player starts in their reported roles. No imputation."""
    found = defaultdict(list)
    for game in scout["games"]:
        roles = game.get("players", {})
        matches = [
            (r, roles[r][1])
            for r in ROLES
            if r in roles and roles[r][0] == scout["lineup"][r]
        ]
        for i, a in enumerate(matches):
            for b in matches[i + 1 :]:
                found[a, b].append(game)
    return found


def evidence(game, pair):
    draft = DRAFTS[game["series"], game["game"]]
    return dict(
        at=game["at"],
        game=game["game"],
        vs=game["vs"],
        patch=game["patch"],
        ref=game.get("reference"),
        seat=game["seat"],
        turns={c: draft.index(c) + 1 for c in pair},
    )


def holding_routes(s, mapping, opponent, fourth, replies):
    """Require the same assignments and job plan for every remaining fifth."""
    tags = s["tags"]
    for action in assignments(mapping, tags, s["sequential"]):
        without_solo = [mapping[r] for r in ROLES if mapping[r] != action["solo"]]
        tools = {k: credit(without_solo, tags, k) for k in ("reset", "start", "reach")}
        route = Route((), action["mode"], [], tools, 0)
        checks = []
        for name in replies:
            enemy = {
                k: credit(opponent + [fourth, name], tags, k)
                for k in ("start", "reset", "anchor", "side")
            }
            lost = threats(route, enemy, s.get("duel", False))
            checks.append(
                dict(last=name, starts=enemy["start"], enemy=enemy, miss=lost)
            )
        yield dict(
            **action,
            tools=tools,
            checks=checks,
            passes=not any(c["miss"] for c in checks),
        )


class Closing:
    """An information set after the last ban, before seeing the second seat's fourth pick."""

    def __init__(self, state):
        self.s = state
        if not 16 <= len(state["games"][-1]) <= 17:
            raise ValueError(
                "Finish the second ban phase and leave the final pair open."
            )
        self.prefix = state["games"][-1][:16]
        self.current = state["games"][-1][16:]
        self.first = "F" if state["first"] == "Cloud9" else "S"
        self.second = "S" if self.first == "F" else "F"
        self.seats = (self.first, self.second)
        self.us, self.them = (state["scouts"][k] for k in self.seats)
        self.own = picks(self.prefix, "F")
        self.opponent = picks(self.prefix, "S")
        blocked = set(state["locked"]) | set(self.prefix)
        self.ours, self.theirs = (
            completions(names, state["pools"][bench], blocked)
            for names, bench in zip((self.own, self.opponent), self.seats)
        )
        self.history = records(self.us)
        self.prior = records(self.them)
        self.lasts = defaultdict(dict)
        for (x, y), seats in self.theirs.items():
            self.lasts[x][y] = seats
            self.lasts[y][x] = seats

    def prior_games(self, x, y):
        """Any feasible role allocation counts, including the least helpful to us."""
        examples = {}
        for lineup in self.lasts[x][y]:
            signature = mapped_pair(lineup, (x, y))
            for game in self.prior.get(signature, ()):
                examples[game["series"], game["game"]] = game
        return list(examples.values())

    def ours_with_reply(self, x):
        targets = self.lasts.get(x, {})
        for pair in sorted(self.ours):
            if x not in pair and any(c not in pair for c in targets):
                yield pair

    def row(self, x, same_seat=False):
        options = list(self.ours_with_reply(x))
        if not options:
            return None
        names = tuple(
            sorted(
                y
                for y in self.lasts[x]
                if any(
                    not same_seat or g["seat"] == "S" for g in self.prior_games(x, y)
                )
            )
        )
        row = dict(
            fourth=x,
            partners=names,
            lasts=len(self.lasts[x]),
            pairs=len(options),
            double=len(names) == 2,
            legal=False,
            shown=False,
            holds=False,
        )
        if len(names) != 2 or names not in options:
            return row
        row["legal"] = True
        replies = sorted(set(self.lasts[x]) - set(names))
        for mapping in self.ours[names]:
            if not self.history.get(mapped_pair(mapping, names)):
                continue
            row["shown"] = True
            row["holds"] |= any(
                r["passes"]
                for r in holding_routes(self.s, mapping, self.opponent, x, replies)
            )
        return row

    def menu(self, same_seat=False):
        return [r for x in sorted(self.lasts) if (r := self.row(x, same_seat))]

    def partner_list(self, x):
        """Also explain where earlier partners went, including bans and locks."""
        seen = set()
        entries = []
        for y, seats in sorted(self.lasts[x].items()):
            examples = self.prior_games(x, y)
            entries.append(
                dict(
                    name=y,
                    unavailable=None,
                    games=[evidence(g, (x, y)) for g in examples],
                    roles=[dict(mapped_pair(m, (x, y))) for m in seats],
                )
            )
            seen.add(y)
        # Restrict gone partners to historical roles still possible in this opening.
        patterns = {
            (r, u)
            for y, seats in self.lasts[x].items()
            for m in seats
            for r in ROLES
            for u in ROLES
            if m[r] == x and m[u] == y
        }
        extra = defaultdict(dict)
        for key, gs in self.prior.items():
            m = dict(key)
            for r, u in patterns:
                if m.get(r) == x and u in m and m[u] not in seen:
                    for g in gs:
                        extra[m[u]][g["series"], g["game"]] = (g, m)
        for y, games in sorted(extra.items()):
            reason = (
                "Series lock"
                if y in self.s["locked"]
                else ("Picked" if y in self.own + self.opponent else "Banned")
                + " at "
                + str(self.prefix.index(y) + 1)
                if y in self.prefix
                else "Outside this role pool"
            )
            entries.append(
                dict(
                    name=y,
                    unavailable=reason,
                    games=[evidence(g, (x, y)) for g, _ in games.values()],
                    roles=[
                        dict(r)
                        for r in dict.fromkeys(
                            tuple(m.items()) for _, m in games.values()
                        )
                    ],
                )
            )
        return entries

    def pairs(self, x):
        targets = self.lasts[x]
        known = {y for y in targets if self.prior_games(x, y)}
        for pair in self.ours_with_reply(x):
            replies = sorted(set(targets) - set(pair))
            # One legal full witness is enough per last pick since threat
            # credits depend only on the last name and not on its role.
            results = []
            for mapping in self.ours[pair]:
                assignment = dict(mapped_pair(mapping, pair))
                played = self.history.get(mapped_pair(mapping, pair), [])
                trials = list(
                    holding_routes(self.s, mapping, self.opponent, x, replies)
                )
                results.append(
                    dict(
                        roles=assignment,
                        mapping=mapping,
                        earlier=[evidence(g, pair) for g in played],
                        table=trials,
                        passes=any(t["passes"] for t in trials),
                    )
                )
            yield dict(
                names=pair,
                replies=replies,
                still=sorted(known - set(pair)),
                seats=results,
                shown=any(a["earlier"] for a in results),
                witnessed=any(a["earlier"] and a["passes"] for a in results),
                holds=any(a["passes"] for a in results),
            )

    def report(self, x=None):
        choices = self.menu()
        choices.sort(
            key=lambda r: (
                not r["shown"],
                not r["legal"],
                not r["double"],
                -len(r["partners"]),
                r["fourth"],
            )
        )
        if self.current:
            if x is not None and x != self.current[0]:
                raise ValueError("Undo the fourth pick to compare another reply.")
            x = self.current[0]
        out = dict(
            choices=choices,
            fourth=x,
            occupied=bool(self.current),
            first=self.us["team"],
            second=self.them["team"],
            prefix=self.prefix,
            cutoff=self.s["before"],
            locked=self.s["locked"],
            lineup=[self.us["lineup"], self.them["lineup"]],
            public=[self.own, self.opponent],
            starts=self.us["played"],
            patch=self.s["patch"],
            games=[len(self.us["games"]), len(self.them["games"])],
            pools=[
                self.s["minimum" if c == "F" else "opponentMinimum"] for c in self.seats
            ],
            seated=[
                sum(g["seat"] == seat for g in sc["games"])
                for seat, sc in zip("FS", (self.us, self.them))
            ],
            staged=self.s["sequential"],
            duel=self.s.get("duel", False),
            depth=self.s["playerMinimum"],
            tags=self.s["tags"],
            game=len(self.s["games"]),
        )
        if x is None:
            if not choices:
                return out
            x = out["fourth"] = choices[0]["fourth"]
        if not any(r["fourth"] == x for r in choices):
            if self.current:
                return out
            raise ValueError("Choose a fourth pick with simultaneous completions.")
        pairs = list(self.pairs(x))
        pairs.sort(
            key=lambda p: (len(p["still"]), not p["holds"], not p["shown"], p["names"])
        )
        games = [g for g in self.them["games"] if x in g["picks"]]
        out.update(
            partners=self.partner_list(x),
            enemyLineups=self.lasts[x],
            strict=self.row(x, True),
            pairs=pairs,
            opposing=[evidence(g, (x,)) for g in games],
            matchingTurn=sum(g["seat"] == "S" and g["picks"][3] == x for g in games),
            assignments=sum(len(p["seats"]) for p in pairs),
        )
        return out


def from_wave(query):
    """The same public prefix and representative neutral bans as Match Study."""
    key = query.get("variant", "default")
    source = load(DEFAULT, key)
    a, b, x = (query.get(k) for k in ("first", "second", "fourth"))
    source.explain(a, b, x)
    bans = [
        source.neutral[i] if name == OTHER else name for i, name in enumerate((a, b))
    ]
    games = snapshot(DEFAULT)
    games[-1] = source.prefix + bans
    validate(games)
    config = settings(key)
    extras = query.get("extra", [])
    if not isinstance(extras, list) or any(x not in ("Ambessa", "Jax") for x in extras):
        raise ValueError("Choose an eligible top engage challenge.")
    if extras:
        from .catalog import TAGS

        for name in extras:
            config["traits"][name] = sorted(set(TAGS[name]) | {"start"})
    state = context(dict(id=DEFAULT, games=games, **config))
    state["duel"] = key == "duelist_veto"
    return Closing(state).report(x)


def branch(query):
    """Rewind only the two last bans, allowing literal champions in either slot."""
    if not isinstance(query, dict) or set(query) - {
        "first",
        "second",
        "fourth",
        "variant",
        "id",
    }:
        raise ValueError("Choose a first-selection replay and the closing actions.")
    ident = query.get("id", DEFAULT)
    if type(ident) is not int or ident not in {x["id"] for x in first_seat()}:
        raise ValueError("Use a Cloud9 first-selection replay.")
    key = query.get("variant", "sequential")
    games = snapshot(ident)
    prefix = games[-1]
    games[-1] = prefix[:14] + [
        query.get("first", prefix[14]),
        query.get("second", prefix[15]),
    ]
    validate(games)
    state = context(dict(id=ident, games=games, **settings(key)))
    state["duel"] = key == "duelist_veto"
    return Closing(state).report(query.get("fourth"))


def api(payload):
    if "branch" in payload:
        return branch(payload["branch"])
    if "wave" in payload:
        return from_wave(payload["wave"])
    return Closing(context(payload["config"])).report(payload.get("fourth"))


@lru_cache(maxsize=3)
def audit(variant="base"):
    if variant not in VARIANTS:
        raise ValueError("Unknown partner population.")
    minimum, opponent = VARIANTS[variant]
    rows = []
    for case in sorted(first_seat(), key=lambda g: g["id"]):
        state = context(
            dict(
                id=case["id"],
                minimum=minimum,
                opponentMinimum=opponent,
                playerMinimum=1,
                sequential=True,
            )
        )
        table = Closing(state)
        choices = table.menu()
        same = table.menu(True)
        # Reveal the actual fourth only after both sets of counts are fixed.
        actual = REPLAYS[case["id"]]["actions"][16]
        rows.append(
            dict(
                id=case["id"],
                series=case["series"],
                at=case["at"],
                opponent=case["opponent"],
                game=case["game"],
                actual=actual,
                choices=choices,
                same=same,
            )
        )
    return rows


def totals(rows, key="choices", played=False):
    counts = {}
    for label in ("any", "double", "legal", "shown", "holds"):
        selected = [
            (r, c)
            for r in rows
            for c in r[key]
            if (label == "any" or c[label])
            and (not played or r["actual"] == c["fourth"])
        ]
        counts[label] = [
            len(selected),
            len({v["id"] for v, _ in selected}),
            len({v["series"] for v, _ in selected}),
        ]
    return counts


if __name__ == "__main__":
    for v in VARIANTS:
        rows = audit(v)
        for key in ("choices", "same"):
            for played in (False, True):
                print(
                    v,
                    key,
                    "played" if played else "eligible",
                    json.dumps(totals(rows, key, played)),
                )
