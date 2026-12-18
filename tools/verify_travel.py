"""Enumerate the retrospective travel audit from bundled public draft inputs."""

import argparse
import hashlib
import json
from collections import defaultdict
from itertools import combinations
from pathlib import Path

from metis.catalog import CHAMPIONS
from metis.draft import picks, snapshot
from metis.lab import DEFAULT, context
from tools.verify_switch import OTHER, completions, duties, price

REFERENCE = "Annie", "Gragas"
GWEN_XIN = (("Jungle", "Xin Zhao"), ("Top", "Gwen"))
ROSTER_HASH = "ec8a81d773f4ac17d79050ec6057cc35e06717b58f19a94ea8b949e1e6bb1282"


def featured_state(opponent_minimum=1):
    games = snapshot(DEFAULT)
    games[-1] = games[-1][:14]
    state = context(
        dict(
            games=games,
            minimum=2,
            opponentMinimum=opponent_minimum,
            playerMinimum=1,
            sequential=True,
        )
    )
    roster = set(CHAMPIONS) - {"Locke"}
    roster_hash = hashlib.sha256("\n".join(sorted(roster)).encode()).hexdigest()
    if state["patch"] != "26.11" or roster_hash != ROSTER_HASH:
        raise ValueError("The verifier requires the published 26.11 roster.")
    blocked = set(games[-1] + state["locked"])
    return state, blocked, roster - blocked


def foreign_series():
    """Count earlier distinct Morgan top series for each free, new permission."""
    state, _, legal = featured_state()
    file = Path(__file__).resolve().parents[1] / "metis" / "open" / "morgan.json"
    evidence = json.loads(file.read_text(encoding="utf-8"))
    if (evidence["name"], evidence["role"], evidence["league"]) != (
        "Morgan",
        "Top",
        "LCK",
    ):
        raise ValueError("Expected Morgan's LCK top starts.")
    fresh = legal.difference(state["pools"]["S"]["Top"])
    series = defaultdict(set)
    for game in evidence["games"]:
        if game["at"][:10] < state["before"] and game["champion"] in fresh:
            series[game["champion"]].add(game["series"])
    return {name: len(series[name]) for name in sorted(series)}


def side_threat(tags, fixed, pair, engage):
    credit = sum("start" in tags.get(champion, ()) for champion in (*fixed, *pair))
    if engage and {engage, "Wukong"} == set(pair):
        credit += 1
    return credit


def search(incoming, prices):
    """Test complete signature inventories, then every card subset by size."""
    by_signature = defaultdict(int)
    for ident, signature in enumerate(prices):
        by_signature[signature] |= 1 << ident
    prior = by_signature.pop(None, 0)
    signatures = tuple(by_signature)

    def covers(menu):
        return all(
            any(all(menu & c for c in second) for second in first) for first in incoming
        )

    one = {
        signature: prior | by_signature[signature]
        for signature in signatures
        if covers(prior | by_signature[signature])
    }
    if covers(prior):
        novelty = 0
    elif one:
        novelty = 1
    else:
        for size in range(2, len(signatures) + 1):
            if any(
                covers(prior | sum(selected))
                for selected in combinations(by_signature.values(), size)
            ):
                novelty = size
                break
        else:
            return one, None, (), None, ()

    short_score, novel_score = None, None
    short_ties, novel_ties = [], []
    for size in range(1, len(prices) + 1):
        for candidate in combinations(range(len(prices)), size):
            cost = len({prices[ident] for ident in candidate} - {None})
            if (
                short_score
                and cost != novelty
                and (short_score[1] < size or short_score[0] < cost)
            ):
                continue
            menu = sum(1 << ident for ident in candidate)
            if not covers(menu):
                continue
            score = cost, size
            if short_score is None or (size, cost) < short_score[::-1]:
                short_score = score
                short_ties.clear()
            if score == short_score:
                short_ties.append(candidate)
            if cost == novelty:
                novel_score = score
                novel_ties.append(candidate)
        if novel_score:
            break
    return one, novel_score, novel_ties, short_score, short_ties


def calculate(additions=(), *, engage=None, opponent_minimum=1, gwen_last=False):
    """Return scores, exact assigned-card ties, and literal ban diagnostics.

    Both score tuples are ordered as (unseen role pairs, assigned plans).
    A card key is (sorted full role assignment, (mode, solo, holder, mover)).
    Each obstruction gives (uncovered fourth count, reply ban, uncovered fourths).
    """
    if engage not in (None, "Shen", "Camille"):
        raise ValueError("Choose Shen or Camille for the Wukong combination.")
    state, blocked, legal = featured_state(opponent_minimum)
    prefix = state["games"][-1]
    home, away = (picks(prefix, team) for team in "FS")
    tags = state["tags"]
    our = completions(home, state["pools"]["F"], blocked)
    away_pools = dict(state["pools"]["S"])
    added = set(additions)
    if added - legal:
        raise ValueError("Additional top champions must be legal after the prefix.")
    away_pools["Top"] = sorted(set(away_pools["Top"]) | added)
    their = completions(away, away_pools, blocked)
    active = {champion for pair in our.keys() | their.keys() for champion in pair}

    def effect(champion):
        return champion if champion in active else OTHER

    groups = defaultdict(list)
    for champion in sorted(legal):
        groups[effect(champion)].append(champion)

    cards = []
    for pair, mappings in sorted(our.items()):
        for mapping in mappings:
            for job in duties(mapping, tags):
                key = tuple(sorted(mapping.items())), job
                signature = price(mapping, pair, state["scouts"]["F"])
                cards.append((key, pair, signature))
    cards.sort(key=lambda card: card[0])

    def count(action, group):
        return sum(action in tags.get(champion, ()) for champion in group)

    survives = {}
    for pair in their:
        opposition = (*away, *pair)
        threat = side_threat(tags, away, pair, engage)
        resets = count("reset", opposition)
        anchors = count("anchor", opposition)
        allowed = 0
        for index, (key, _, _) in enumerate(cards):
            mapping, job = key
            names = [champion for _, champion in mapping]
            if job[0] == "river":
                passes = (
                    count("start", names) > resets or count("reach", names) > anchors
                )
            else:
                four = [name for name in names if name != job[1]]
                passes = count("reset", four) >= threat
            if passes:
                allowed |= 1 << index
        survives[pair] = allowed

    by_banned_champion = {
        name: sum(
            1 << index for index, (_, pair, _) in enumerate(cards) if name in pair
        )
        for name in groups
    }
    by_first_ban = defaultdict(dict)
    reference = {}
    reference_effect = tuple(sorted(map(effect, REFERENCE)))
    for first, second in combinations(sorted(legal), 2):
        a, b = sorted((effect(first), effect(second)))
        if b in by_first_ban[a]:
            continue
        banned = {a, b}
        lasts = defaultdict(set)
        for x, y in their:
            if not banned.intersection((x, y)):
                if not (gwen_last and x=='Gwen'):
                    lasts[x].add(y)
                if not (gwen_last and y=='Gwen'):
                    lasts[y].add(x)
        forbidden = by_banned_champion[a] | by_banned_champion[b]
        fourths = {}
        for fourth, finals in sorted(lasts.items()):
            allowed = 0
            for ident, (_, pair, _) in enumerate(cards):
                bit = 1 << ident
                if forbidden & bit or fourth in pair:
                    continue
                available = finals.difference(pair)
                if available and all(
                    survives[tuple(sorted((fourth, end)))] & bit for end in available
                ):
                    allowed |= bit
            fourths[fourth] = allowed
        row = tuple(fourths.items())
        by_first_ban[a][b] = by_first_ban[b][a] = row
        if (a, b) == reference_effect:
            for fourth, finals in sorted(lasts.items()):
                details = {}
                for ident, (key, pair, _) in enumerate(cards):
                    if forbidden & (1 << ident):
                        continue
                    details[key] = {
                        end: (
                            "reuse"
                            if fourth in pair or end in pair
                            else "passes"
                            if survives[tuple(sorted((fourth, end)))] & (1 << ident)
                            else "loses"
                        )
                        for end in sorted(finals)
                    }
                reference[fourth] = dict(
                    lasts=tuple(sorted(finals)),
                    replay=details,
                    gwen_xin={
                        key: details[key]
                        for key, _, signature in cards
                        if signature == GWEN_XIN and key in details
                    },
                    cards=frozenset(
                        key
                        for ident, (key, _, _) in enumerate(cards)
                        if fourths[fourth] & (1 << ident)
                    ),
                )

    full = (1 << len(cards)) - 1
    prior = sum(1 << i for i, (_, _, sig) in enumerate(cards) if sig is None)

    def covered(row, mask):
        return bool(row) and all(options & mask for _, options in row)

    def replies(mask):
        return {
            first: tuple(
                second
                for second in sorted(legal)
                if first != second
                and covered(by_first_ban[effect(first)][effect(second)], mask)
            )
            for first in sorted(legal)
        }

    def best_reply(first, mask):
        choices = []
        for second in sorted(legal - {first}):
            row = by_first_ban[effect(first)][effect(second)]
            if row:
                gaps = tuple(fourth for fourth, options in row if not options & mask)
                choices.append((len(gaps), second, gaps))
        return min(choices, default=None)

    # Weakest incoming effects first. Remove duplicate reply clauses only.
    incoming = [
        tuple(
            sorted(
                {
                    tuple(sorted(set(mask for _, mask in row)))
                    for row in choices.values()
                    if covered(row, full)
                }
            )
        )
        for choices in by_first_ban.values()
    ]
    incoming.sort(key=len)

    def defeats(mask):
        effects = {
            name
            for name, rows in by_first_ban.items()
            if not any(covered(row, mask) for row in rows.values())
        }
        return tuple(name for name in sorted(legal) if effect(name) in effects)

    forcing = defeats(full)
    one, novel_score, novel, short_score, short = (
        ({}, None, (), None, ())
        if forcing
        else search(incoming, [signature for _, _, signature in cards])
    )

    def witnesses(ties):
        return frozenset(frozenset(cards[ident][0] for ident in menu) for menu in ties)

    by_novel_pair = defaultdict(int)
    for ident, (_, _, signature) in enumerate(cards):
        if signature is not None:
            by_novel_pair[signature] |= 1 << ident

    return dict(
        legal=tuple(sorted(legal)),
        effects=len(groups),
        ordered_bans=len(legal) * (len(legal) - 1),
        additions=tuple(sorted(added)),
        forcing=forcing,
        obstructions={first: best_reply(first, full) for first in forcing},
        novel_first=novel_score,
        novel_ties=witnesses(novel),
        size_first=short_score,
        size_ties=witnesses(short),
        prior_replies=replies(prior),
        one_new={signature: replies(mask) for signature, mask in one.items()},
        one_new_failures={
            signature: defeats(prior | mask)
            for signature, mask in by_novel_pair.items()
        },
        reference=reference,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--all", action="store_true", help="Also audit every single Morgan addition."
    )
    args = parser.parse_args()
    foreign = foreign_series()
    scenarios = [
        ("LCS prior", (), {}),
        ("Gwen", ("Gwen",), {}),
        ("Five LCK picks", foreign, {}),
        ("Multiple LCK series", [c for c, count in foreign.items() if count > 1], {}),
        ("Two team starts", (), {"opponent_minimum": 2}),
        ("Shen with Wukong", (), {"engage": "Shen"}),
        ("Camille with Wukong", (), {"engage": "Camille"}),
    ]
    if args.all:
        scenarios.extend((name, (name,), {}) for name in foreign if name != "Gwen")
    for name, additions, config in scenarios:
        result = calculate(additions, **config)
        replies = result["one_new"].get(GWEN_XIN, {})
        print(
            f"{name}: novelty first {result['novel_first']} ({len(result['novel_ties'])} ties), "
            f"size first {result['size_first']} ({len(result['size_ties'])} ties), "
            f"one-new {sorted(result['one_new'])}, "
            f"forcing {result['forcing']}, Annie replies with Gwen–Xin Zhao {replies.get('Annie', ())}"
        )
        if name in ("LCS prior", "Gwen"):
            ref = result["reference"].get("Wukong", {}).get("gwen_xin", {})
            contests = sorted(
                {
                    last
                    for lasts in ref.values()
                    for last, verdict in lasts.items()
                    if verdict == "reuse"
                }
            )
            misses = result["one_new_failures"].get(GWEN_XIN, ())
            print(
                f"  Annie / Gragas / Wukong with Gwen–Xin Zhao. "
                f"Conflicting last picks {contests}, one-pair forcing bans {misses}."
            )


if __name__ == "__main__":
    main()
