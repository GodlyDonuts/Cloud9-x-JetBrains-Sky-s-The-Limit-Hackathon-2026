"""A pre-match rehearsal for the last damage packet at Infernal Drake.

Use integer fourteenths throughout. Two prior drakes leave 70% of eligible
damage. Three leave 55%. Give the opponent only one in-range Smite between
our actions. A clean sequence here cannot establish safety in the client.
See docs/INFERNAL.md for the observation boundary and the adversary.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import permutations

SAMPLES = (("34:05", 3716), ("34:16", 1802))
TIERS = (0, 600, 1000, 1400)
BASE = 14
SOUL = 11


@dataclass(frozen=True)
class Trial:
    frame: int = 0
    smite: int = 1400
    enemy: int = 1400
    fixed: int = 0
    damage: int = 2316
    rend: int = 0
    access: bool = True
    lost: bool = False

    def __post_init__(self):
        if type(self.lost) is not bool or type(self.access) is not bool:
            raise ValueError("Use an explicit access and carry state.")
        for v in (
            self.frame,
            self.smite,
            self.enemy,
            self.fixed,
            self.damage,
            self.rend,
        ):
            if type(v) is not int or v < 0:
                raise ValueError("Use nonnegative whole numbers for damage.")
        if (
            self.frame >= len(SAMPLES)
            or self.smite not in TIERS
            or self.enemy not in TIERS
        ):
            raise ValueError("Choose an available clock and Smite tier.")
        # Withdrawing a hit keeps the original amount on the sheet. A coach
        # can then add replacement damage up to the same active limit.
        if (
            self.rend > self.damage
            or self.rend > 20000
            or self.available > 20000
            or self.fixed > self.hp
        ):
            raise ValueError(
                "Rend is a part of the two-drake damage. Check the damage totals."
            )
        if self.frame == 1 and self.rend:
            raise ValueError(
                "Tactical was already down. Give no credit for a new Rend."
            )

    @property
    def hp(self):
        return SAMPLES[self.frame][1]

    @property
    def active_rend(self):
        return 0 if self.lost else self.rend

    @property
    def available(self):
        return self.damage - self.rend + self.active_rend

    @property
    def boundary(self):
        return max(0, self.hp - self.smite - self.fixed)


def gap(n, scale):
    """Least whole units of two-drake damage satisfying the inequality."""
    return (BASE * n + scale - 1) // scale


def sequences(t, scale):
    """The opponent can act before, between, or after the known packets.

    Giving the preparation damage a free pass is deliberately favorable to C9.
    Don't certify that part of the fight when it kills the drake by itself.
    """
    pre = BASE * (t.hp - t.fixed) - scale * (t.damage - t.rend)
    spells = {"Rend": scale * t.active_rend, "Smite": BASE * t.smite}
    for order in permutations(k for k, d in spells.items() if d):
        health = pre
        steps = [("Setup", health)]
        for name in order:
            if health <= 0:
                break
            health -= spells[name]
            steps.append((name, health))
        hit = next(
            (
                name
                for name, remaining in steps
                if t.access and 0 < remaining <= BASE * t.enemy
            ),
            None,
        )
        if pre <= 0:
            state = "before"
        elif health > 0:
            state = "short"
        elif hit:
            state = "open"
        else:
            state = "clear"
        yield {
            "order": list(order),
            "steps": [{"after": name, "units": max(0, h)} for name, h in steps],
            "reply": hit,
            "state": state,
        }


def minimum_last(t):
    """Smallest two-drake share making Smite then Rend skip a ready enemy.

    Preserve total physical and magic damage D, but reserve R of it for the
    final Rend. At three drakes the HP between Smite and Rend must be strictly
    above the enemy's threshold. A single large final hit is a mathematical
    requirement, not a statement that Rend can supply it.
    """
    if (
        t.frame
        or t.lost
        or not t.access
        or not t.smite
        or not t.enemy
        or t.damage * SOUL < t.boundary * BASE
    ):
        return None
    line = t.hp - t.fixed - t.smite - t.enemy
    if line <= 0:
        return None
    minimum = max(1, t.damage - (BASE * line - 1) // SOUL)
    return minimum if minimum <= t.damage else None


def outcome(t, scale):
    leftover = BASE * (t.hp - t.smite - t.fixed) - scale * t.available
    target = gap(t.boundary, scale)
    paths = list(sequences(t, scale))
    # Any pass still requires the stated timing and opponent conditions.
    return {
        "target": target,
        "short": max(0, target - t.available),
        "left": max(0, leftover),
        "surplus": max(0, -leftover),
        "paths": paths,
        "clear": any(p["state"] == "clear" for p in paths),
    }


def trial(payload):
    if (
        not isinstance(payload, dict)
        or set(payload) - Trial.__dataclass_fields__.keys()
    ):
        raise ValueError("Unknown rehearsal setting.")
    values = payload.copy()
    if "damage" not in values:
        seed = Trial(**{**values, "rend": 0})
        values["damage"] = seed.boundary
    return Trial(**values)


def api(payload):
    t = trial(payload)
    base = outcome(t, BASE)
    soul = outcome(t, SOUL)
    return {
        "settings": vars(t),
        "clock": SAMPLES[t.frame][0],
        "hp": t.hp,
        "units": BASE,
        "rate": SOUL,
        "available": t.available,
        "baseline": base,
        "soul": soul,
        "minimumLast": minimum_last(t),
        "nextDamage": soul["target"] + (t.rend if t.lost else 0),
        "basis": t.boundary,
    }
