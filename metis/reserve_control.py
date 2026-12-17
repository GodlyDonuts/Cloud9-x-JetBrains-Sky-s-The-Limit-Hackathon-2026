"""Post-reveal challenge. How well could a domestic queue do among the same one-offs?"""

import argparse
import json
from math import comb
from pathlib import Path

from .reserve_forecast import (
    CUTOFF,
    END,
    FROZEN_DIGEST,
    ROLES,
    SLOTS,
    TARGET,
    candidate_outcome,
    freeze,
    object_sha256,
    read_window,
    team_maps,
)


def draw_distribution(n, positive, slots):
    """Exact number of ways to draw each possible hit total without replacement."""
    return [comb(positive, k) * comb(n - positive, slots - k) for k in range(slots + 1)]


def combine(left, right):
    result = [0] * (len(left) + len(right) - 1)
    for i, a in enumerate(left):
        for j, b in enumerate(right):
            result[i + j] += a * b
    return result


def controls(directory):
    manifest = freeze(directory)
    if object_sha256(manifest) != FROZEN_DIGEST:
        raise ValueError("Use the frozen reserve forecast.")
    maps = team_maps(read_window(directory, {TARGET}, CUTOFF, END)[0])
    distribution = [1]
    clubs = []
    for team in manifest["teams"]:
        lineup = tuple(team["lineup"][role] for role in ROLES)
        held = maps[team["team_id"]]
        # Exactly match the historical frequency of the nominations. This
        # conditioning was chosen after inspecting the original queue.
        one = [c for c in team["candidates"] if c["player_role_games"] == 1]
        if len(one) < SLOTS or sum(c["regional_player"] <= SLOTS for c in one) != SLOTS:
            raise ValueError("One-off conditioning does not hold for this queue.")
        positive = [c for c in one if candidate_outcome(c, held, lineup)[1]]
        distribution = combine(distribution, draw_distribution(len(one), len(positive), SLOTS))

        def hits(key):
            return sum(c in positive for c in sorted(one, key=lambda c: c[key])[:SLOTS])

        clubs.append(
            dict(
                team=team["team"],
                eligible=len(one),
                positive=len(positive),
                regional=hits("regional_player"),
                domestic=hits("domestic_priority"),
            )
        )
    total = sum(distribution)
    benchmark = sum(t["regional"] for t in clubs)
    return dict(
        forecast=FROZEN_DIGEST,
        teams=clubs,
        slots=SLOTS,
        regional=benchmark,
        matched=sum(t["domestic"] for t in clubs),
        expected=sum(i * v for i, v in enumerate(distribution)) / total,
        tail=sum(distribution[benchmark:]) / total,
        probabilities=[n / total for n in distribution],
        source="ChainCC 2026 · CC BY 4.0 · https://chaincc.lol/free/data",
        status="Post-reveal diagnostic with targets fixed. No inference to future series.",
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    print(json.dumps(controls(cli.parse_args().directory), indent=2, sort_keys=True))
