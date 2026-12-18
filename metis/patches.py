"""Patch rosters for the LCS archive, cross-checked against Riot Data Dragon.

These differences concern public release only. An emergency tournament
disable requires its own evidence. See docs/ROSTERS.md.
"""

from .catalog import CHAMPIONS

EARLY = frozenset(
    {"26.02", "26.03", "26.04", "26.07", "26.08", "26.09", "26.10", "26.11"}
)
LATE = frozenset({"26.14", "26.15", "26.16", "26.17"})
_ROSTERS = {
    **dict.fromkeys(EARLY, frozenset(CHAMPIONS) - {"Locke"}),
    **dict.fromkeys(LATE, frozenset(CHAMPIONS)),
}


def roster(patch):
    """Require an explicitly verified manifest for every archived patch."""
    if patch not in _ROSTERS:
        raise ValueError(f"No verified champion roster for patch {patch}.")
    return _ROSTERS[patch]


def unavailable(patch):
    return frozenset(CHAMPIONS) - roster(patch)
