# When the fourth player changes sides

**Pause [Top Esports vs G2, game 1](https://www.youtube.com/watch?v=Y-amt3aw994&t=1889s) at 24:00 game time.** Baron is a minute away. G2 has two people within 3,000 units. Top Esports has none. Give the caller 30 seconds to name a wave, a fourth player and a reason to stay out. At 25:00 the numbers are 4–1 to Top Esports. The capture comes 147.096 seconds later. The setups are visible from an observer’s perspective. Check what information the teams actually had before teaching a call.

The result holds in a stronger sense than the 3,000-unit example. No radius around Baron puts Top Esports ahead at the start. No radius puts G2 ahead a minute later. In the Film room, make the call, choose **See all five ranks reverse**, then move the circle. Try to find a counterexample. Change the map art, use the keys for single-unit steps or select a player’s distance in the table. The two measured frames stay fixed.

## What a radius measures

For each side, order the five straight-line distances from nearest to farthest. If A has a strictly shorter distance in each slot than B, then whenever B has at least k people inside a radius, A’s kth player must already be inside. Counts can tie at many radii. The test requires all five strict inequalities and discards ties at matching ranks. A reversal requires all five inequalities in the opposite direction at the second minute. Ranks can change hands. The same role need not be closer both times.

In the example the first whole radius including the fourth Top Esports player is 2,861. G2 needs 5,238. Only Top Esports has four or more at all integer radii from **2,861 through 5,237**. A rounded distance label in the replay can differ by one unit from the first whole radius in the comparison. The comparison always tests the unrounded distance. The art, radar markers and displaced text labels have no role in scoring.

## How often this happened

The [descriptive protocol](ORDER_PROTOCOL.md) recorded the Worlds observations and fixed an older-event check before the MSI rank calculation. We had used MSI in [a different study](MOVEMENT.md). Both tournaments are historical. The games are disjoint. This analysis supports an existence claim. We selected the demonstration after reviewing Worlds. There is no prospective test of a team’s choice here.

| Stage | Worlds 2025 | MSI 2025 |
|---|---:|---:|
| Complete at cue | 321 | 318 |
| One team nearer at every rank | 130 | 129 |
| Also complete a minute later | 64 | 82 |
| Reversals | 19 | 18 |
| Games with reversals | 15 | 18 |
| Series with reversals | 12 | 15 |
| Ordered at start, missing at end | 66 | 47 |
| Reversals over all ordered starts allowing missing positions | 19–60 of 130 | 18–43 of 129 |
| Role to same role at both ends, among complete observations with a strict initial role lead | 6 of 27 | 2 of 29 |

A second calculation counted how many of A were strictly inside at each distance where another member of B entered. It reproduced both tournaments' reversal lists. For missing distances we put every missing member of the initial leader at the site and every missing member of the other team at the farthest corner of the 15,000-unit square for the lower bound. Swap the two for the upper bound. Moving any slot farther away can only increase or preserve every ordered distance on its team, so these extrema suffice. No two variable outcomes share the same missing minute in either event. The calculation allows any position, including coincident positions, without requiring plausible travel or a living player. These are bounds under an unrestricted completion rule. Missingness can depend on coverage, estimated alive status and other game events.

| Capture relative to second tick | Worlds reversals / complete starts | Also only farther side at four | MSI reversals / complete starts | Also only farther side at four |
|---|---:|---:|---:|---:|
| Strictly later | 16 / 52 | 2 | 14 / 58 | 4 |
| At or before | 2 / 10 | 2 | 4 / 15 | 1 |
| Missing capture time | 1 / 2 | 0 | 0 / 9 | 0 |

The last two columns for each event use complete ordered cases. The split condition uses 3,000 units at the second tick. The older event clears the limited criterion of one later-capture example. In [game four of the same Worlds series](https://www.youtube.com/watch?v=OIXO37S96fs) the second dragon is recorded **0.664 seconds before** the 16:00 check, despite its time rounding to 15:59. The order here uses original timestamps. Never count a later gathering as evidence of an earlier contest.

## What does a reversal buy the team?

Often, neither team actually reaches four. Each row counts endings in blue/red-independent terms. “Near” means the side that was closer at every initial rank, “far” the other side. Four means at least four. The four counts are mutually exclusive.

| Event | Radius | All complete ordered starts, near / far / both / neither | Reversals, near / far / both / neither |
|---|---:|---|---|
| Worlds | 2,500 | 5 / 5 / 7 / 47 | 0 / 4 / 2 / 13 |
| Worlds | 3,000 | 7 / 4 / 9 / 44 | 0 / 4 / 3 / 12 |
| Worlds | 3,500 | 8 / 7 / 10 / 39 | 0 / 7 / 3 / 9 |
| MSI | 2,500 | 4 / 4 / 7 / 67 | 0 / 2 / 1 / 15 |
| MSI | 3,000 | 8 / 9 / 7 / 58 | 0 / 5 / 1 / 12 |
| MSI | 3,500 | 11 / 11 / 11 / 49 | 0 / 8 / 2 / 8 |

The zeroes for near-only among reversals follow mechanically from the definition. No claim of predictive skill follows. Team, game and series repeats invalidate a simple independent-trials interpretation. Both selected examples and reviewed ending lists are excluded from the in-tab blind exercise. The [earlier frozen formation forecast](MOVEMENT.md) did worse than a headcount baseline. The useful action is to challenge an early commitment to a contest and request a specific follow-up call once more information is available.

## Reproduce

Use the [movement source and licenses](MOVEMENT.md#rebuild) for the pinned public files. Run the following in the same environment. The MSI test needs that cache. Worlds and the exhaustive small completion checks run offline against the bundled adaptation.

```sh
METIS_MOVEMENT_SNAPSHOTS=/tmp/metis-movement python -m unittest discover -s tests -p test_ordering.py -v
python tools/movement.py /tmp/metis-movement --check
```

[Implementation](../metis/ordering.py) · [Independent checks](../tests/test_ordering.py) · [Data and map credits](../metis/open/NOTICE.md) · [Film room](../metis/public/order-view.js)
