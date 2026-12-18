"""Replay the registered turn-12 exit sensitivities on bundled public inputs."""

import argparse
from collections import Counter, defaultdict
from copy import copy
from itertools import combinations, permutations, product
import json
from pathlib import Path

from .catalog import ROLES
from .patches import roster
from .draft import picks, snapshot, validate
from .lab import context
from .playbook import Window
from .pressure import cost, legal_line

RULES = ("jobs", "baseline", "exit", "duel", "one", "both")
BOOKS = Path(__file__).parent / "public" / "book-audit.json"
JUNE = 153


def passes(rule, mode, checks, target):
    if rule not in RULES:
        raise ValueError("Unknown staff requirement.")
    if rule == "jobs":
        return True
    if sum(checks) < target:
        return False
    if rule == "exit" and mode == "side":
        return checks[3]
    if rule == "duel" and mode == "side":
        return checks[4]
    if rule == "one":
        return any(checks[3:])
    if rule == "both":
        return all(checks[3:])
    return True


def opening(case, our_minimum=2, their_minimum=2):
    games = snapshot(case)
    return context(
        dict(
            id=case,
            games=[*games[:-1], games[-1][:12]],
            minimum=our_minimum,
            opponentMinimum=their_minimum,
        )
    )


def variant(window, rule):
    """Rebuild terminal coverage while retaining the original three-point floor."""
    if rule == "baseline":
        return window
    trial = copy(window)

    def judge(plan, fourth, last):
        checks = window.checks(plan, fourth, last)
        return (passes(rule, plan["mode"], checks, window.target),)

    trial.prepare(1, window.contract, judge=judge)
    return trial


def evaluate(window, menu):
    result = {}
    for rule in RULES:
        trial = variant(window, rule)
        active = trial.success(trial.admitted)
        result[rule] = {
            **cost(trial, menu),
            "inventory": trial.win(active),
        }
    return result


def by_name(window, book):
    index = {(p["mode"], tuple(p["pair"])): i for i, p in enumerate(window.plans)}
    menu = tuple(index[r["mode"], tuple(r["pair"])] for r in book)
    if not set(menu) <= set(window.admitted):
        raise ValueError("The frozen menu changed.")
    return menu


def audit():
    records = []
    for case in json.loads(BOOKS.read_text(encoding="utf-8"))["cases"]:
        if case["status"] != "book":
            continue
        row = {k: case[k] for k in ("id", "opponent", "game", "date")}
        for label, minimum in (("original", 2), ("wider", 1)):
            try:
                window = Window(opening(case["id"], their_minimum=minimum))
            except ValueError as error:
                row[label] = dict(reason=str(error))
                continue
            window.prepare(3, "jobs")
            menu = by_name(window, case["book"])
            row[label] = evaluate(window, menu)
            if case["id"] == JUNE:
                repaired = [
                    dict(mode="side", pair=["Pantheon", "Renekton"]) if r["mode"] == "side" else r
                    for r in case["book"]
                ]
                swapped = by_name(window, repaired)
                reserved = {
                    rule: reserved_ban(window, menu, rule, "Xin Zhao") for rule in ("baseline", "exit")
                }
                row["repairs" + label.title()] = dict(
                    swapped=evaluate(window, swapped), reserved=reserved
                )
                if label == "wider":
                    bans = ["Gnar", "Naafiri", "Wukong", "Jax"]
                    fourth = "K'Sante"
                    row["replays"] = dict(
                        original=legal_line(window, menu, bans, fourth),
                        reserved=legal_line(window, menu, [bans[0], "Xin Zhao", *bans[2:]], fourth),
                        swapped=legal_line(window, swapped, bans, fourth),
                    )
        if case["id"] == JUNE:
            row["bothWiderExit"] = widened_exit()
        records.append(row)
    return records


def widened_exit():
    try:
        window = Window(opening(JUNE, 1, 1))
    except ValueError as error:
        return dict(reason=str(error))
    window.prepare(3, "jobs")
    exit_window = variant(window, "exit")
    return dict(
        ourPairs=window.counts[0],
        theirPairs=window.counts[1],
        admitted=len(window.admitted),
        force=exit_window.win(exit_window.success(exit_window.admitted)),
    )


def reserved_ban(window, menu, rule, champion):
    """C14 always names the reserved ban unless S13 already supplied it."""
    trial = variant(window, rule)
    won = trial.success(menu)
    code = trial.codes[champion]
    for first in trial.active_first:
        if first == code:
            if trial.can_force(won, first) is None:
                return False
        elif code not in trial.next[first] or not all(
            trial.finals[first | code | third] & won for third in trial.next[first | code]
        ):
            return False
    return True


def role_finishes(opened, pools, unavailable):
    """Independently enumerate every identity-to-role permutation of each five."""
    candidates = sorted(set().union(*pools.values()) - unavailable)
    for pair in combinations(candidates, 2):
        for champions in permutations((*opened, *pair)):
            if all(name in pools[role] for role, name in zip(ROLES, champions)):
                yield pair, champions


class ExitWitness:
    """Construct a forcing policy without using Window or its coverage masks."""

    def __init__(self, state):
        self.games = state["games"]
        self.prefix = self.games[-1]
        self.locked = validate(self.games)
        self.tags = state["tags"]
        taken = self.locked.union(self.prefix)
        self.taken = taken
        ours, theirs = (picks(self.prefix, seat) for seat in "FS")
        my_ends, their_ends = (
            list(role_finishes(opened, state["pools"][seat], taken))
            for seat, opened in zip("FS", (ours, theirs))
        )
        self.material = sorted(set().union(*(pair for pair, _ in my_ends + their_ends)))
        self.neutrals = sorted(roster(state["patch"]) - taken - set(self.material))
        self.cards = defaultdict(list)
        for pair, champs in my_ends:
            tags = self.count(champs)
            if tags["start"] >= 2 and tags["zone"]:
                self.cards[pair, "river"].append(self.card(champs, tags))
            for role in ("Top", "Mid"):
                solo = champs[ROLES.index(role)]
                if "side" not in self.tags[solo]:
                    continue
                group = [c for c in champs if c != solo]
                movers = [c for c in group if "move" in self.tags[c]]
                holders = [c for c in group if "clear" in self.tags[c]]
                for mover, holder in product(movers, holders):
                    if mover != holder:
                        self.cards[pair, "side"].append(
                            self.card(champs, self.count(group), solo, mover, holder)
                        )
        self.replies = defaultdict(dict)
        for (a, b), champs in their_ends:
            self.replies[a].setdefault(b, []).append(champs)
            self.replies[b].setdefault(a, []).append(champs)
        self.calls = sorted(self.replies, key=lambda c: (c != "Wukong", c))
        self.bad = {}
        for fourth, replies in self.replies.items():
            for last in replies:
                foe = self.count(replies[last][0])
                self.bad[fourth, last] = {
                    (key, i): checks
                    for key, cards in self.cards.items()
                    if fourth not in key[0] and last not in key[0]
                    for i, card in enumerate(cards)
                    if not passes("exit", key[1], checks := self.checks(key[1], card, foe), 3)
                }

    def count(self, champs):
        return Counter(tag for c in champs for tag in self.tags[c])

    @staticmethod
    def card(champs, tags, solo=None, mover=None, holder=None):
        return dict(roles=dict(zip(ROLES, champs)), solo=solo, mover=mover, holder=holder, tags=tags)

    @staticmethod
    def checks(mode, card, foe):
        tags = card["tags"]
        if mode == "river":
            return (
                tags["start"] >= 2,
                tags["zone"] >= 1,
                tags["anchor"] >= 2,
                tags["start"] > foe["reset"],
                tags["reach"] > foe["anchor"],
            )
        return (True, True, True, tags["reset"] >= foe["start"], foe["side"] == 0)

    def foes(self, bans):
        return any(bans.isdisjoint((a, b)) for a, replies in self.replies.items() for b in replies)

    def choices(self, bans):
        """One representative for every legal move class, including fresh neutral bans."""
        used = set(bans)
        for name in [*self.material, next(c for c in self.neutrals if c not in used)]:
            if name not in used and self.foes(used | {name}):
                yield name

    def terminal(self, bans, fourth):
        """Give a last pick defeating each legal surviving assignment, or return None."""
        if fourth in bans:
            return None
        denied = set(bans) | {fourth}
        last_options = [last for last in sorted(self.replies[fourth]) if last not in denied]
        if not last_options:
            return None
        answers = []
        for (pair, mode), cards in self.cards.items():
            if denied.intersection(pair):
                continue
            legal_last = [last for last in last_options if last not in pair]
            counters = []
            for i in range(len(cards)):
                counter = next(
                    (last for last in legal_last if ((pair, mode), i) in self.bad[fourth, last]), None
                )
                if legal_last and counter is None:
                    return None
                counters.append(counter)
            answers.append(dict(pair=pair, mode=mode, last=counters))
        return dict(fourth=fourth, supportedLast=last_options[0], answers=answers)

    def policy(self):
        """Seek a response to every C14 and C16 class after Annie at S13."""
        first = "Annie"
        if first not in self.choices([]):
            raise ValueError("Annie is unavailable at S13.")
        replies = {}
        for second in self.choices([first]):
            prior = [first, second]
            candidates = list(self.choices(prior))
            # If Cloud9 already banned Gnar, spend the spare attack ban on Wukong.
            candidates.sort(key=lambda c: (c != "Gnar", c != "Wukong", c))
            for third in candidates:
                leaves = {}
                for final in self.choices([*prior, third]):
                    bans = [*prior, third, final]
                    leaf = next(
                        (
                            leaf
                            for fourth in self.calls
                            if (leaf := self.terminal(bans, fourth)) is not None
                        ),
                        None,
                    )
                    if leaf is None:
                        break
                    leaves[final] = leaf
                else:
                    replies[second] = dict(third=third, replies=leaves)
                    break
            else:
                raise ValueError(f"No complete attack after Cloud9 bans {second} at C14.")
        inventory = [
            dict(
                pair=pair,
                mode=mode,
                assignments=[{k: v for k, v in card.items() if k != "tags"} for card in cards],
            )
            for (pair, mode), cards in self.cards.items()
        ]
        return dict(
            prefix=self.prefix,
            locked=sorted(self.locked),
            first=first,
            replies=replies,
            material=self.material,
            neutrals=self.neutrals,
            inventory=inventory,
        )


WITNESS_POOLS = {"original": (2, 2), "wider": (2, 1), "bothWider": (1, 1)}


def witnesses():
    return {
        label: ExitWitness(opening(JUNE, *minima)).policy() for label, minima in WITNESS_POOLS.items()
    }


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", type=Path)
    cli.add_argument("--witness", type=Path, help="Also save the complete June 13 forcing policies.")
    cli.add_argument("--witness-only", action="store_true", help="Skip the nine-book comparison.")
    args = cli.parse_args(argv)
    if args.witness_only and not args.witness:
        cli.error("--witness-only requires --witness")
    if args.witness:
        args.witness.write_text(json.dumps(witnesses(), ensure_ascii=False) + "\n", encoding="utf-8")
    if not args.witness_only:
        data = json.dumps(audit(), indent=2, ensure_ascii=False) + "\n"
        if args.output:
            args.output.write_text(data, encoding="utf-8")
        else:
            print(data, end="")


if __name__ == "__main__":
    main()
