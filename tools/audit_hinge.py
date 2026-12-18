"""Independently audit the exploratory May 16 Game 2 WAVE draft.

Run from the repository root with python3 -m tools.audit_hinge.
"""

from collections import Counter
from dataclasses import dataclass
from itertools import combinations, permutations, product
import json

from metis.catalog import ROLES
from metis.draft import picks, snapshot
from metis.lab import context
from metis.patches import roster


CASE = 120
RECORDED_BANS = ("Naafiri", "Gnar")


@dataclass(frozen=True, order=True)
class Job:
    mode: str
    solo: str = ""
    holder: str = ""
    mover: str = ""


def previous_pairs(scout):
    """Admit exact top and jungle champion/role pairs from the current players."""
    pairs = set()
    for game in scout["games"]:
        top = game.get("players", {}).get("Top")
        jungle = game.get("players", {}).get("Jungle")
        if (
            top
            and jungle
            and (top[0], jungle[0])
            == (scout["lineup"]["Top"], scout["lineup"]["Jungle"])
        ):
            pairs.add((top[1], jungle[1]))
    return pairs


def finishes(opened, pools, free, paired=None):
    """Independently find suffixes by filling the unoccupied roles."""
    for roles in permutations(ROLES, len(opened)):
        fixed = dict(zip(roles, opened))
        if any(name not in pools[role] for role, name in fixed.items()):
            continue
        missing = [role for role in ROLES if role not in fixed]
        for pair in product(
            *(sorted(free.intersection(pools[role])) for role in missing)
        ):
            if pair[0] == pair[1]:
                continue
            mapping = fixed | dict(zip(missing, pair))
            if paired is None or (mapping["Top"], mapping["Jungle"]) in paired:
                yield tuple(sorted(pair)), tuple(mapping[role] for role in ROLES)


def traits(names, tags):
    return Counter(tag for name in names for tag in tags[name])


def jobs(mapping, tags):
    full = traits(mapping, tags)
    if full["start"] >= 2 and full["zone"] >= 1:
        yield Job("river"), full
    for role in ("Top", "Mid"):
        solo = mapping[ROLES.index(role)]
        if "side" not in tags[solo]:
            continue
        four = tuple(name for name in mapping if name != solo)
        supply = traits(four, tags)
        for holder, mover in permutations(four, 2):
            if "clear" in tags[holder] and "move" in tags[mover]:
                yield Job("side", solo, holder, mover), supply


def passes(job, own, enemy):
    if job.mode == "side":
        return own["reset"] >= enemy["start"]
    return own["start"] > enemy["reset"] or own["reach"] > enemy["anchor"]


def best_menu(coverage):
    options = sorted(card for card, mask in coverage.items() if mask)
    best = 0
    best_pair = None
    ties = 0
    for left, right in combinations(options, 2):
        size = (coverage[left] | coverage[right]).bit_count()
        if size > best:
            best, best_pair, ties = size, (left, right), 1
        elif size == best:
            ties += 1
    return {
        "winning_cards_by_job": dict(Counter(card[3].mode for card in options)),
        "best_one_card_coverage": max(
            (mask.bit_count() for mask in coverage.values()), default=0
        ),
        "best_two_card_coverage": best,
        "best_two_card_menu": None
        if best_pair is None
        else [(*card[:3], vars(card[3])) for card in best_pair],
        "tied_two_card_menus": ties,
    }


def audit(
    state,
    *,
    gnar_start=True,
    caitlyn_zone=False,
    paired_c9=True,
    paired_tl=False,
    deny_tl=True,
    menu=False,
):
    prefix = state["games"][-1]
    free = roster(state["patch"]) - set(prefix) - set(state["locked"])
    tags = {name: frozenset(values) for name, values in state["tags"].items()}
    if not gnar_start:
        tags["Gnar"] -= {"start"}
    if caitlyn_zone:
        tags["Caitlyn"] |= {"zone"}
    c9_open, tl_open = picks(prefix, "S"), picks(prefix, "F")
    c9_prior = previous_pairs(state["scouts"]["F"])
    tl_prior = previous_pairs(state["scouts"]["S"])
    c9 = tuple(
        sorted(
            finishes(
                c9_open,
                state["pools"]["F"],
                free,
                c9_prior if paired_c9 else None,
            )
        )
    )
    tl = {}
    for pair, mapping in finishes(
        tl_open, state["pools"]["S"], free, tl_prior if paired_tl else None
    ):
        tl.setdefault(pair, []).extend(jobs(mapping, tags))

    # Each bit identifies a complete TL pick pair. Bans and the C9 fourth
    # remove pairs containing their champion, including legal TL steals.
    taken = dict.fromkeys(free, 0)
    tl_rows = []
    for index, (pair, reply_jobs) in enumerate(sorted(tl.items())):
        bit = 1 << index
        for name in pair:
            taken[name] |= bit
        tl_rows.append((bit, traits([*tl_open, *pair], tags), tuple(reply_jobs)))
    all_replies = (1 << len(tl_rows)) - 1

    signed = []
    for pair, mapping in c9:
        c9_full = traits(mapping, tags)
        tl_passes = 0
        if deny_tl:
            for bit, _, reply_jobs in tl_rows:
                if any(passes(job, own, c9_full) for job, own in reply_jobs):
                    tl_passes |= bit
        for job, supply in jobs(mapping, tags):
            bad = tl_passes
            for bit, enemy, _ in tl_rows:
                if not passes(job, supply, enemy):
                    bad |= bit
            for fourth, fifth in (pair, pair[::-1]):
                replies = all_replies & ~taken[fourth]
                signed.append(
                    (
                        (fourth, fifth, mapping, job),
                        replies,
                        replies & (bad | taken[fifth]),
                    )
                )

    names = sorted(free)
    viable = Counter()
    recorded = ()
    coverage = {
        first: dict.fromkeys((plan for plan, _, _ in signed), 0)
        for first in RECORDED_BANS
        if menu
    }
    ban_columns = {name: 1 << index for index, name in enumerate(names)}
    for ban15 in names:
        for ban16 in names:
            if ban15 == ban16:
                continue
            removed = taken[ban15] | taken[ban16]
            # Require at least one real TL reply. A card cannot win vacuously
            # by exhausting TL's entire role-complete pool.
            cards = tuple(
                plan
                for plan, replies, bad in signed
                if ban15 not in plan[:2]
                and ban16 not in plan[:2]
                and replies & ~removed
                and not bad & ~removed
            )
            if cards:
                viable[ban15] += 1
            if (ban15, ban16) == RECORDED_BANS:
                recorded = cards
            if ban15 in coverage:
                for card in cards:
                    coverage[ban15][card] |= ban_columns[ban16]

    guarantees = [name for name in viable if viable[name] == len(names) - 1]
    result = {
        "c9_role_completions": len(c9),
        "tl_pick_pairs": len(tl),
        "successful_ban_pairs": sum(viable.values()),
        "successful_first_bans": len(viable),
        "guaranteeing_first_bans": "all"
        if len(guarantees) == len(names)
        else guarantees,
        "recorded_bans_winning_cards": len(recorded),
        "recorded_bans_ordered_completions": 2
        * sum(set(pair).isdisjoint(RECORDED_BANS) for pair, _ in c9),
        "recorded_bans_cards_with_jobs": sum(
            all(ban not in plan[:2] for ban in RECORDED_BANS) for plan, _, _ in signed
        ),
    }
    if menu:
        result["line_menus_by_ban15"] = {
            first: {"successful_ban16": viable[first], **best_menu(masks)}
            for first, masks in coverage.items()
        }
    return result


def main():
    games = snapshot(CASE)
    games[-1] = games[-1][:14]
    state = context(
        {
            "id": CASE,
            "games": games,
            "first": "Team Liquid",
            "minimum": 2,
            "opponentMinimum": 1,
            "playerMinimum": 1,
            "sequential": False,
        }
    )
    free = len(roster(state["patch"]) - set(state["locked"]) - set(games[-1]))
    variants = {
        "default": {"menu": True},
        "gnar_no_start": {"gnar_start": False},
        "caitlyn_zone": {"caitlyn_zone": True},
        "allow_unpaired_c9": {"paired_c9": False},
        "require_paired_tl": {"paired_tl": True},
        "ignore_tl_plan_denial": {"deny_tl": False},
    }
    report = {
        "case": CASE,
        "cutoff": state["before"],
        "patch": state["patch"],
        "first_bans": free,
        "second_bans_per_first": free - 1,
        "variants": {key: audit(state, **kwargs) for key, kwargs in variants.items()},
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
