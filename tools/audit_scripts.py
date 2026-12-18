"""Offline audit of concrete Team Liquid scripts from game 153, turn 15.

Run python3 -m tools.audit_scripts. For a full table add --all-bans.
Add --details to include pair-level witnesses and every minimum book.
Uses only the open draft and player observations, tag catalog and patch roster.
The search independently checks the quantifier order: for each final C9 ban,
can Liquid choose an ordered fourth and last before seeing C9's pair?

Terminal counts distinguish legal drafts (regardless of the macro result)
from C9 denials. Adaptive winning terminals have a denying last pick after a
fourth pick that guarantees at least one such last pick for every C9 pair.
Fixed winning terminals belong to scripts that survive every C9 pair,
including pairs that could steal the designated closer.
"""

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from itertools import combinations, permutations
import json
from pathlib import Path

from metis.catalog import ROLES, TAGS
from metis.patches import roster


SOURCE = Path(__file__).resolve().parents[1] / "metis" / "open"
# Archive indices are zero-based. Each team's two final picks follow the bans.
FIRST_PICKS = (6, 9, 10, 17, 18)
SECOND_PICKS = (7, 8, 11, 16, 19)
VARIANTS = {
    "split": (False, ()),
    "sequential": (True, ()),
    "ambessa_start": (True, ("Ambessa",)),
    "jax_start": (True, ("Jax",)),
    "both_top_starts": (True, ("Ambessa", "Jax")),
}
Pair = tuple[str, str]
Assignment = tuple[str, ...]


@dataclass
class Board:
    prefix: list
    patch: str
    cutoff: str
    bans: tuple[str, ...]
    c9_open: tuple[str, ...]
    tl_open: tuple[str, ...]
    c9_pairs: dict[Pair, list[Assignment]]
    tl_pairs: dict[Pair, list[Assignment]]
    tl_played_pairs: Counter
    tl_played_scripts: Counter


def role_pool(team, minimum, games, players, opening):
    """Apply one previous start by the latest observed player in each role."""
    latest = {}
    starts = Counter()
    team_picks = Counter()
    for game in games:
        if team not in (game["first"], game["second"]):
            continue
        indices = FIRST_PICKS if game["first"] == team else SECOND_PICKS
        own = {game["actions"][i] for i in indices}
        team_picks.update(own)
        lineup = players.get(f"{game['series']}/{game['game']}", {}).get(team)
        if not lineup:
            continue
        if own != {row[1] for row in lineup.values()}:
            raise ValueError(
                "Open player observations disagree with the draft archive."
            )
        for role, (player, champion, *_) in lineup.items():
            latest[role] = player
            starts[role, player, champion] += 1
    return {
        role: {
            name
            for name in team_picks
            if starts[role, latest[role], name]
            and (team_picks[name] >= minimum or name in opening)
        }
        for role in ROLES
    }


def finishes(opening, pool, available):
    """Brute-force both open champions and all five role permutations."""
    options = sorted(available.intersection(set().union(*pool.values())))
    out = {}
    for pair in combinations(options, 2):
        roles = [
            assignment
            for assignment in permutations((*opening, *pair))
            if all(name in pool[role] for role, name in zip(ROLES, assignment))
        ]
        if roles:
            out[pair] = roles
    return out


def freeze():
    games = json.loads((SOURCE / "lcs.json").read_text(encoding="utf-8"))
    players = json.loads((SOURCE / "players.json").read_text(encoding="utf-8"))
    target = games[153]
    expected = ("Cloud9", "Team Liquid", 3, "2026-06-13")
    if (
        target["first"],
        target["second"],
        target["game"],
        target["at"][:10],
    ) != expected:
        raise ValueError("Unexpected draft at index 153.")
    series = [game for game in games if game["series"] == target["series"]]
    cutoff = min(game["at"][:10] for game in series)
    boundary = datetime.fromisoformat(cutoff) - timedelta(hours=6)
    future_series = {
        game["series"]
        for game in games
        if datetime.fromisoformat(game["at"]) > boundary
    }
    earlier_games = [game for game in games if game["series"] not in future_series]
    # Use earlier completed games for locks only. Override turn 15; the real ban was Jayce.
    prefix = [*target["actions"][:14], "Annie"]
    locked = {
        game["actions"][i]
        for game in series
        if game["game"] < target["game"]
        for i in (*FIRST_PICKS, *SECOND_PICKS)
    }
    patch_roster = roster(target["patch"])
    if len(locked) != 20 or len(set(prefix)) != 15 or locked.intersection(prefix):
        raise ValueError(
            "The turn-15 replay violates Fearless or duplicate-champion rules."
        )
    if (locked | set(prefix)) - patch_roster:
        raise ValueError("The turn-15 replay uses an unreleased champion.")
    available = patch_roster - locked - set(prefix)
    c9 = tuple(prefix[i] for i in FIRST_PICKS[:3])
    tl = tuple(prefix[i] for i in SECOND_PICKS[:3])
    c9_pool = role_pool("Cloud9", 2, earlier_games, players, c9)
    tl_pool = role_pool("Team Liquid", 1, earlier_games, players, tl)
    played_pairs = Counter()
    played_scripts = Counter()
    for game in earlier_games:
        if game["first"] == "Team Liquid":
            indices = FIRST_PICKS
        elif game["second"] == "Team Liquid":
            indices = SECOND_PICKS
            played_scripts[tuple(game["actions"][i] for i in indices[-2:])] += 1
        else:
            continue
        names = sorted(game["actions"][i] for i in indices)
        played_pairs.update(combinations(names, 2))
    return Board(
        prefix,
        target["patch"],
        cutoff,
        tuple(sorted(available)),
        c9,
        tl,
        finishes(c9, c9_pool, available),
        finishes(tl, tl_pool, available),
        played_pairs,
        played_scripts,
    )


def count_job(names, tags, job):
    return sum(job in tags[name] for name in names)


def own_plans(assignment, tags, sequential):
    """Describe each macro-qualified role assignment by its opposing condition."""
    starts = count_job(assignment, tags, "start")
    if starts >= 2 and count_job(assignment, tags, "zone"):
        yield ("river", starts, count_job(assignment, tags, "reach"))
    for lane in ("Top", "Mid"):
        solo = assignment[ROLES.index(lane)]
        if "side" not in tags[solo]:
            continue
        four = set(assignment) - {solo}
        holders = {name for name in four if "clear" in tags[name]}
        movers = {name for name in four if "move" in tags[name]}
        if any(sequential or hold != move for hold in holders for move in movers):
            yield ("side", count_job(four, tags, "reset"), 0)


def c9_passes(plans, enemy, tags):
    starts = count_job(enemy, tags, "start")
    resets = count_job(enemy, tags, "reset")
    anchors = count_job(enemy, tags, "anchor")
    return any(
        (tools >= starts if mode == "side" else tools > resets or reach > anchors)
        for mode, tools, reach in plans
    )


def evaluate_ban(ban, board, plans, wins):
    """Count only live replies and preserve stolen or winning counterexamples."""
    c9 = {pair for pair in board.c9_pairs if ban not in pair}
    scripts = defaultdict(dict)
    for pair in board.tl_pairs:
        if ban not in pair:
            a, b = pair
            scripts[a][b] = pair
            scripts[b][a] = pair
    rows = {}
    for fourth, lasts in sorted(scripts.items()):
        replies = sorted(pair for pair in c9 if fourth not in pair)
        tests = {}
        for last, pair in sorted(lasts.items()):
            steals = [reply for reply in replies if last in reply]
            passes = sorted(set(replies).intersection(wins[pair]))
            tests[last] = {
                "steals": steals,
                "passes": passes,
                "fixedWin": bool(replies) and not steals and not passes,
                "earlierTLPairGames": board.tl_played_pairs[pair],
                "earlierTLSecondSeatScripts": board.tl_played_scripts[fourth, last],
            }
        reactive_witnesses = [
            reply
            for reply in replies
            if all(last in reply or reply in wins[pair] for last, pair in lasts.items())
        ]
        rows[fourth] = {
            "roleCompleteC9Pairs": len(replies),
            "macroQualifiedC9Pairs": sum(bool(plans[reply]) for reply in replies),
            "adaptiveWin": bool(replies) and not reactive_witnesses,
            "adaptiveFailures": reactive_witnesses,
            "lasts": tests,
        }
    return rows


def winning_scripts(rows, require_macro=False):
    return {
        (fourth, last)
        for fourth, row in rows.items()
        for last, result in row["lasts"].items()
        if result["fixedWin"] and (not require_macro or row["macroQualifiedC9Pairs"])
    }


def minimum_books(by_ban):
    """Exhaust smaller books, then return all minimum-size covering books."""
    if any(not scripts for scripts in by_ban.values()):
        return []
    scripts = sorted(set().union(*by_ban.values()))
    for size in range(1, len(scripts) + 1):
        books = [
            book
            for book in combinations(scripts, size)
            if all(answers.intersection(book) for answers in by_ban.values())
        ]
        if books:
            return books
    return []


def smallest_refutation(rows):
    """Find a small set of replies that defeats even an adaptive last pick."""
    failures = [
        set(row["adaptiveFailures"])
        for row in rows.values()
        if row["roleCompleteC9Pairs"]
    ]
    if not failures or any(not group for group in failures):
        return None
    replies = sorted(set().union(*failures))
    for size in range(1, len(replies) + 1):
        for book in combinations(replies, size):
            if all(group.intersection(book) for group in failures):
                return {
                    name: next(
                        reply for reply in book if reply in row["adaptiveFailures"]
                    )
                    for name, row in rows.items()
                    if row["roleCompleteC9Pairs"]
                }
    return None


def summarize(rows):
    terminals = Counter()
    for row in rows.values():
        for result in row["lasts"].values():
            legal = row["roleCompleteC9Pairs"] - len(result["steals"])
            liquid_wins = legal - len(result["passes"])
            terminals["roleCompleteTerminals"] += legal
            terminals["deniedC9Terminals"] += liquid_wins
            if row["adaptiveWin"]:
                terminals["adaptiveWinningTerminals"] += liquid_wins
            if result["fixedWin"]:
                terminals["fixedWinningTerminals"] += liquid_wins
    last_names = sorted({last for row in rows.values() for last in row["lasts"]})
    return {
        "rawFourths": len(rows),
        "rawLastCount": len(last_names),
        "rawLastNames": last_names,
        "rawScripts": sum(len(row["lasts"]) for row in rows.values()),
        "terminals": {
            key: terminals[key]
            for key in (
                "roleCompleteTerminals",
                "deniedC9Terminals",
                "adaptiveWinningTerminals",
                "fixedWinningTerminals",
            )
        },
        "noC9RoleFinishFourths": [
            name for name, row in rows.items() if not row["roleCompleteC9Pairs"]
        ],
        "noC9MacroFinishFourths": [
            name
            for name, row in rows.items()
            if row["roleCompleteC9Pairs"] and not row["macroQualifiedC9Pairs"]
        ],
        "adaptiveFourths": [name for name, row in rows.items() if row["adaptiveWin"]],
        "fixedScripts": sorted(winning_scripts(rows)),
    }


def audit(variant, include_details=False, include_all_bans=False):
    board = freeze()
    sequential, extra_starts = VARIANTS[variant]
    tags = {
        name: set(jobs).union({"start"} if name in extra_starts else set())
        for name, jobs in TAGS.items()
    }
    plans = {
        pair: {
            plan
            for assignment in assignments
            for plan in own_plans(assignment, tags, sequential)
        }
        for pair, assignments in board.c9_pairs.items()
    }
    wins = {
        tl: {
            c9
            for c9, routes in plans.items()
            if not set(c9).intersection(tl)
            and c9_passes(routes, (*board.tl_open, *tl), tags)
        }
        for tl in board.tl_pairs
    }
    exact = {ban: evaluate_ban(ban, board, plans, wins) for ban in board.bans}
    material = {name for pair in (*board.c9_pairs, *board.tl_pairs) for name in pair}
    neutral = sorted(set(exact) - material)
    if not neutral or any(exact[ban] != exact[neutral[0]] for ban in neutral):
        raise ValueError("Neutral representatives differ in the concrete enumeration.")
    compressed = {ban: rows for ban, rows in exact.items() if ban in material}
    compressed["Other"] = exact[neutral[0]]
    books = minimum_books({ban: winning_scripts(rows) for ban, rows in exact.items()})
    if books != minimum_books(
        {ban: winning_scripts(rows) for ban, rows in compressed.items()}
    ):
        raise ValueError("The exact and compressed minimum books disagree.")
    distinct_counts = [
        len({name for script in book for name in script}) for book in books
    ]
    strict = {
        ban: winning_scripts(rows, require_macro=True) for ban, rows in exact.items()
    }
    strict_books = minimum_books(strict)
    summaries = {ban: summarize(rows) for ban, rows in exact.items()}
    compressed_summaries = {ban: summarize(rows) for ban, rows in compressed.items()}
    history_checks = {}
    for field in ("earlierTLPairGames", "earlierTLSecondSeatScripts"):
        familiar = {
            ban: {
                (fourth, last)
                for fourth, row in rows.items()
                for last, result in row["lasts"].items()
                if result["fixedWin"] and result[field]
            }
            for ban, rows in exact.items()
        }
        familiar_books = minimum_books(familiar)
        history_checks[field] = {
            "distinctFixedScriptsWithHistory": sorted(set().union(*familiar.values())),
            "exactBansWithFixedScript": sum(
                bool(scripts) for scripts in familiar.values()
            ),
            "compressedBansWithFixedScript": sum(
                bool(familiar[neutral[0] if ban == "Other" else ban])
                for ban in compressed
            ),
            "minimumScriptCount": len(familiar_books[0]) if familiar_books else None,
            "bookExample": familiar_books[0] if familiar_books else None,
        }
    terminal_counts = {}
    for scope, table in (("exact", summaries), ("compressed", compressed_summaries)):
        total = Counter()
        for row in table.values():
            total.update(row["terminals"])
        terminal_counts[scope] = dict(total)
    result = {
        "scope": "Model-derived case 153 after a hypothetical Annie ban at turn 15",
        "cutoff": board.cutoff,
        "patch": board.patch,
        "variant": variant,
        "prefix": board.prefix,
        "unbannedC9RoleCompletePairs": len(board.c9_pairs),
        "unbannedC9MacroQualifiedPairs": sum(bool(routes) for routes in plans.values()),
        "unbannedTLRoleCompletePairs": len(board.tl_pairs),
        "exactBans": len(exact),
        "compressedBans": len(compressed),
        "otherRepresentatives": len(neutral),
        "otherExample": neutral[0],
        "exactBansWithFixedScript": sum(
            bool(row["fixedScripts"]) for row in summaries.values()
        ),
        "exactBansWithAdaptiveFourth": sum(
            bool(row["adaptiveFourths"]) for row in summaries.values()
        ),
        "compressedBansWithFixedScript": sum(
            bool(row["fixedScripts"]) for row in compressed_summaries.values()
        ),
        "compressedBansWithAdaptiveFourth": sum(
            bool(row["adaptiveFourths"]) for row in compressed_summaries.values()
        ),
        "minimumScriptCount": len(books[0]) if books else None,
        "smallestDistinctCountInMinimumBook": min(distinct_counts, default=None),
        "minimumBookCount": len(books),
        "minimumBookExample": next(
            (
                book
                for book, count in zip(books, distinct_counts)
                if count == min(distinct_counts)
            ),
            None,
        ),
        "sameWinningFourthsForFixedAndAdaptive": all(
            {fourth for fourth, _ in row["fixedScripts"]} == set(row["adaptiveFourths"])
            for row in summaries.values()
        ),
        "requireMacroQualifiedReply": {
            "exactBansWithFixedScript": sum(
                bool(scripts) for scripts in strict.values()
            ),
            "compressedBansWithFixedScript": sum(
                bool(strict[neutral[0] if ban == "Other" else ban])
                for ban in compressed
            ),
            "minimumScriptCount": len(strict_books[0]) if strict_books else None,
        },
        "adaptiveBanFailureWitnesses": {
            ban: smallest_refutation(rows)
            for ban, rows in compressed.items()
            if not compressed_summaries[ban]["adaptiveFourths"]
        },
        "historyChecks": history_checks,
        "terminalCounts": terminal_counts,
        "compressed": compressed if include_details else compressed_summaries,
    }
    if include_details:
        result["minimumBooks"] = books
    if include_all_bans:
        result["exact"] = exact if include_details else summaries
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--variant", choices=VARIANTS)
    parser.add_argument(
        "--details",
        action="store_true",
        help="Include fourth/last tables and C9 witnesses.",
    )
    parser.add_argument(
        "--all-bans", action="store_true", help="Include every concrete legal ban."
    )
    args = parser.parse_args()
    variants = (args.variant,) if args.variant else VARIANTS
    print(
        json.dumps(
            [audit(name, args.details, args.all_bans) for name in variants], indent=2
        )
    )
