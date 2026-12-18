"""Verify the turn-five Maokai counterfactual without importing metis.relay.

Run python3 -m tools.verify_ban_timing for the independent model audit.
The observed draft supplies the board. Announced-roster 2026 starts and
explicit role grants define the model pools for this mixed-date exercise.
"""

from collections import Counter
from functools import lru_cache
import json
from time import perf_counter

from metis.clubs import pools
from metis.draft import ARCHIVE, PICKS, SEATS, snapshot, validate
from metis.lab import DEFAULT
from metis.patches import roster
from tools.verify_relay import Experiment

TALIYAH_EZREAL = ("Taliyah", "Ezreal")
GRANTS = (
    ("F", "Jungle", "Zyra"),
    ("S", "Jungle", "Poppy"),
    ("S", "Top", "Poppy"),
)


def replace_actions(prefix, edits):
    return [edits.get(turn, name) for turn, name in enumerate(prefix, 1)]


def available_at(edits, variable_turn, last_turn):
    """Release the recorded action in the variable slot and retain all others."""
    games = snapshot(DEFAULT)
    recorded = [*games[-1][:10], *TALIYAH_EZREAL, "Ambessa"][:last_turn]
    fixed = replace_actions(recorded, edits)
    del fixed[variable_turn - 1]
    locked = validate([*games[:-1], fixed])
    return roster(ARCHIVE[DEFAULT]["patch"]) - locked - set(fixed)


class BanTiming:
    def __init__(self, fifth="Akali", ninth="Viktor"):
        games = snapshot(DEFAULT)
        prefix = replace_actions(games[-1][:10], {5: fifth, 9: ninth})
        validate([*games[:-1], [*prefix, *TALIYAH_EZREAL]])
        self.study = Experiment(
            prefix=prefix,
            separate_pairs=True,
            additions=[grant for grant in GRANTS if grant[2] not in prefix],
        )
        self.branch = self.study.branch(*TALIYAH_EZREAL)
        self.free = set(self.branch.relevant) | set(self.branch.neutrals)
        self.relevant_codes = {
            name: self.branch.codes[name] for name in self.branch.relevant
        }

    def winning_bans(self, history):
        """Find C9's exact menu, collapsing bans of irrelevant names by count."""
        if len(history) not in (1, 3) or not set(history) <= self.free:
            raise ValueError("Use a legal history ending at turn 13 or 15.")
        if len(set(history)) != len(history):
            raise ValueError("Every ban must be distinct.")

        blocked = sum(self.relevant_codes.get(name, 0) for name in history)
        neutral_count = sum(name not in self.relevant_codes for name in history)
        blocked |= sum(self.branch.neutral_codes[:neutral_count])

        @lru_cache(maxsize=None)
        def holds(mask, left):
            if left == 0:
                return self.branch.terminal(mask)
            outcomes = (
                holds(mask | ban, left - 1) for ban in self.branch.choices(mask)
            )
            return any(outcomes) if left == 1 else all(outcomes)

        left = 3 - len(history)
        winners = {
            name
            for name, code in self.relevant_codes.items()
            if not code & blocked and holds(blocked | code, left)
        }
        if neutral_count < len(self.branch.neutral_codes) and holds(
            blocked | self.branch.neutral_codes[neutral_count], left
        ):
            winners.update(set(self.branch.neutrals) - set(history))
        return winners

    def defense_histories(self):
        """Yield witnessed ordered bans 13–16 for every legal TL 13/15 pair."""
        for first in sorted(self.free):
            answer = "Gragas" if first in {"Poppy", "Xin Zhao", "Zyra"} else "Poppy"
            for second in sorted(self.free - {first, answer}):
                liquid_bans = {first, second}
                used = liquid_bans | {answer}
                if liquid_bans == {"Ambessa", "Kennen"}:
                    last = "Xin Zhao"
                elif liquid_bans == {"Xin Zhao", "Zyra"}:
                    last = "K'Sante"
                elif first in {"Xin Zhao", "Zyra"} and "Poppy" not in used:
                    last = "Poppy"
                else:
                    last = next(
                        name for name in self.branch.neutrals if name not in used
                    )
                bans = (first, answer, second, last)
                # Neutral names still occupy literal draft slots. Only their
                # identities can be omitted from the terminal coverage check.
                mask = sum(self.relevant_codes.get(name, 0) for name in bans)
                if last not in self.free - used or not self.branch.terminal(mask):
                    raise AssertionError(f"Defense failed on turns 13–16: {bans}")
                yield bans

    def legal_replay(self, bans):
        games = self.study.games
        draft = [*games[-1], *TALIYAH_EZREAL, *bans]
        validate([*games[:-1], draft])
        return draft

    def two_finishes(self, bans, fourth):
        """Find different river and side pairs for one supported Liquid fourth."""
        mask = sum(self.relevant_codes.get(name, 0) for name in bans)
        bit = self.relevant_codes[fourth]
        lasts, river, side = self.branch.fourths[bit]
        if bit & mask or not lasts & ~mask:
            raise ValueError("Liquid fourth is unavailable or has no last pick.")
        for river_pair in sorted(set(self.branch.surviving_pairs(river, mask))):
            for side_pair in sorted(set(self.branch.surviving_pairs(side, mask))):
                if river_pair != side_pair:
                    return {
                        mode: sorted(
                            name
                            for name, code in self.relevant_codes.items()
                            if code & pair
                        )
                        for mode, pair in (("river", river_pair), ("side", side_pair))
                    }
        raise AssertionError(f"Missing distinct finishes after {bans}, then {fourth}")


def sweep_fifth_bans():
    before = available_at({}, 5, 12)
    after = available_at({}, 5, 13)
    holds_before = []
    holds_after = {}
    for fifth in sorted(before):
        timing = BanTiming(fifth=fifth)
        if fifth in after:
            menu = timing.winning_bans(("Ambessa",))
            if not menu:
                # Losing to one legal TL13 ban is already a minimax loss.
                continue
            holds_after[fifth] = sorted(menu)
        if timing.branch.solve()[0]:
            holds_before.append(fifth)
    return {
        "eligible_before_13": len(before),
        "eligible_with_ambessa_13": len(after),
        "guarantees_before_13": holds_before,
        "guarantees_after_ambessa_13": holds_after,
    }


def sweep_quid_mids():
    # Enumerate Quid's announced-roster 2026 mids, retaining 10 Yunara and
    # 12 Ezreal. Taliyah can preempt the hypothesized C9 turn 11.
    allowed = set(pools()["S"]["Mid"]) & available_at({5: "Maokai"}, 9, 10)
    results = {}
    for mid in sorted(allowed):
        if mid == "Taliyah":
            results[mid] = {"denies_taliyah_11": True}
            continue
        timing = BanTiming(fifth="Maokai", ninth=mid)
        holds, bans, _ = timing.branch.solve(want_trace=True)
        results[mid] = {"holds": holds}
        if not holds:
            timing.legal_replay(bans)
            results[mid]["witness"] = {
                "bans_13_to_16": bans,
                "liquid_17": timing.branch.counter_fourth(bans),
            }
    return results


def report(label, data, started):
    print(
        json.dumps(
            {"audit": label, **data, "seconds": round(perf_counter() - started, 3)}
        )
    )


def main():
    started = perf_counter()
    archived = ARCHIVE[DEFAULT]
    validate([*snapshot(DEFAULT)[:-1], archived["actions"]])
    report(
        "observed game",
        {
            "date": archived["at"],
            "game": archived["game"],
            "seats": {"F": archived["first"], "S": archived["second"]},
            "actions": [
                [i + 1, SEATS[i], "pick" if i in PICKS else "ban", name]
                for i, name in enumerate(archived["actions"])
            ],
        },
        started,
    )
    started = perf_counter()
    baseline = BanTiming()
    altered = BanTiming(fifth="Maokai")
    histories = Counter(bans[-1] for bans in altered.defense_histories())
    bans = ("Ambessa", "Poppy", "Kennen", "Xin Zhao")
    altered.legal_replay(bans)
    report(
        "modeled fixed Viktor–Taliyah–Ezreal branch",
        {
            "after_ambessa_13": {
                "akali_5_ban_14": sorted(baseline.winning_bans(bans[:1])),
                "maokai_5_ban_14": sorted(altered.winning_bans(bans[:1])),
            },
            "after_kennen_15_ban_16": sorted(altered.winning_bans(bans[:3])),
            "example": {
                "bans_13_to_16": bans,
                "liquid_17": "Gragas",
                **altered.two_finishes(bans, "Gragas"),
            },
            "literal_tl_histories": sum(histories.values()),
            "last_ban_counts": histories,
        },
        started,
    )
    started = perf_counter()
    report("modeled turn-five bans", sweep_fifth_bans(), started)
    started = perf_counter()
    report("modeled Quid turn-nine mids", {"choices": sweep_quid_mids()}, started)


if __name__ == "__main__":
    main()
