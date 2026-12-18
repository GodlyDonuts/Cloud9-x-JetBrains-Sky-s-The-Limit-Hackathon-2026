# Two names before the last three picks

At turn 17, which two final replies should the coach put on the table before committing the next pair? In a retrospective test on two leagues excluded from fitting, MĒTIS named the eventual champion in **167 of 435 games**. Taking the two recent leaders in the inferred role got **140**. The two rules disagreed in useful ways. MĒTIS caught 71 the role rule missed and lost 44 it caught.

**Decision.** Use this to decide which replies to *rehearse first*. Keep checking the full set of replies, including those the model ranks lower. In 268 games the answer escaped the shortlist. The study measures identification of the actual last pick on a recorded path. It cannot tell us what would have happened if our own team had drafted differently.

## The test before the reveal

The [protocol](CLOSING_PROTOCOL.md) went into Git at `10e790a`, [development comparison](CLOSING_DEVELOPMENT.md) at `e89068d`, final model choice and scoring code at `91a5857` and [predictions](CLOSING_LOCK.md) at `2e33d48`. The two-league predictions were generated before scoring and have their own digest. Team and calendar reconciliation preceded the exercise. All games had already taken place. This process records our analysis order and does not provide an independent time stamp or evidence of a live forecast.

At the start of each fixture, freeze eligible history and use the most recent checkpoint trained on other leagues. Eligible earlier series from the target leagues may contribute observations. Wait six hours from their last source map timestamp. Inside the current series, use locks and earlier ban histories. At turn 17, consider every previously picked champion still visible as available. The ranking sees the first three picks, opposing four, ten bans, historic roles and interactions. The model distributes weight over all 120 ways to place four picks in five roles. It never gets the subsequent two picks, the actual final roles, players in that game or the remaining length of the series. Every rule gets the same candidate set. After the first team takes two of its own, **no replacement names** are allowed.

[Source schedule](CLOSING_CALENDAR.md) · [Feature construction](../metis/closing.py) · [All openings and predictions](../metis/open/closing-forecasts.json) · [All endings and scores](../metis/open/closing-results.json) · [Independent audit implementation](../tools/audit_closing.py)

| Target | Games | MĒTIS | Recent role | Team in role | Recent field | Team |
|---|---:|---:|---:|---:|---:|---:|
| LCP | 271 | 111 | 90 | 77 | 30 | 23 |
| LTA South | 164 | 56 | 50 | 51 | 27 | 22 |
| Combined | 435 | 167 | 140 | 128 | 57 | 45 |
| Game two onward, both leagues | 274 | 99 | 81 | 81 | 32 | 27 |

All 161 eligible multi-game series enter the comparison. Five series with missing bans cost all methods 15 misses. The [action cross-check](CLOSING_ORDER.md) found the same gaps, plus agreement on **8,400** action slots and 420 Fearless lock sets across the other games. Public records may share upstream data. One three-game LCP fixture lacks a map in the primary source and was excluded as planned. Counting that entire series as three further misses gives **167/438** against **140/438**. One of the 420 actual choices lay outside the observed candidate pool.

| Comparator | Extra hits | Difference, pp | Simultaneous one-sided lower bound, pp | Worst omission of one closing team, pp |
|---|---:|---:|---:|---:|
| Recent role | +27 | +6.21 | +0.91 | +4.33 |
| Team in role | +39 | +8.97 | +3.42 | +6.11 |
| Recent field | +110 | +25.29 | +20.14 | +23.66 |
| Team | +122 | +28.05 | +22.48 | +20.14 |

The comparison qualified for a prospective test. All differences exceeded five percentage points in the pooled sample, stayed positive in both leagues and in later games, and had positive lower bounds. The 95% family procedure resampled paired series within league 20,000 times with replacement, taking the 250th smallest map-weighted difference for each of the four controls. Patches and teams recur. Removing Team Secret Whales alone reduces the gain over the role rule below five points. This argues for fresh testing before relying on the size of the gain.

## Failure cases

Both methods hit in 96 games. Neither hit in 209 scored openings and all 15 quarantined games. Of 840 suggested names, **112** were taken before the closing seat. The first name hit 104 times, the second added 63. Among suggestions that would make a new fourth–fifth pair for that team this year after at least two other-league teams showed it in the last 56 days, **88 of 448** materialized. The other 360 went unused. That flag gives ample reasons to doubt a story of international transfer. A shared combination cannot establish who learned what from whom.

| League, game | Games | MĒTIS | Recent role | Team in role | Recent field | Team |
|---|---:|---:|---:|---:|---:|---:|
| LCP 1 | 105 | 47 | 39 | 29 | 14 | 10 |
| LCP 2 | 105 | 41 | 35 | 33 | 9 | 9 |
| LCP 3 | 47 | 19 | 14 | 12 | 5 | 3 |
| LCP 4 | 11 | 2 | 1 | 2 | 1 | 1 |
| LCP 5 | 3 | 2 | 1 | 1 | 1 | 0 |
| LTA South 1 | 56 | 21 | 20 | 18 | 8 | 8 |
| LTA South 2 | 56 | 22 | 18 | 17 | 12 | 9 |
| LTA South 3 | 40 | 9 | 10 | **14** | 3 | 3 |
| LTA South 4 | 10 | 3 | 2 | 2 | 2 | 2 |
| LTA South 5 | 2 | 1 | 0 | 0 | 0 | 0 |

## Reproduce from public snapshots

Place the [pinned public files](CLOSING_CALENDAR.md) and [2024 history](CLOSING_DEVELOPMENT.md) outside the checkout. Use fresh output paths. Only fitting requires the optional research stack. The scorer, frozen ranker and audit use the Python standard library.

```sh
python3 -m metis.closing_trial /tmp/metis-calendar /tmp/turn17.json --forecast
python3 -m tools.audit_closing /tmp/metis-calendar --cohort targets --predictions /tmp/turn17.json
python3 -m metis.closing_trial /tmp/metis-calendar /tmp/turn20.json --reveal /tmp/turn17.json --expected 2d2fd27c3e780d426973581a274a8fc987321efdfedc7d8bb755a3f16fbdafbc
python3 -m tools.audit_closing /tmp/metis-calendar --cohort targets --predictions /tmp/turn17.json --reveal /tmp/turn20.json
```

The canonical reveal digest is `3d6b8849eb93a91899279c4a78065bde67c426ad81a7aa5626dcc9629fc2e5f3`. The audit independently rebuilds the historical controls, checks the legality of the forecast names, joins observed endings, resamples the whole-series comparisons and rejects mismatches. Repeating the study on these public ledgers checks execution. A new prediction experiment needs a new set of unseen fixtures.

## After the registered comparison

[Exploratory checks](CLOSING_STRESS.md) replay seven additional simpler rules and alternate dependence assumptions. The registered role control and MĒTIS identified the same open role in 404 of 420 forecasts. Where **both** identified the actual last-pick role, MĒTIS found the champion 159 times against 140 on 383 drafts. Correctly naming the lane leaves the harder scouting question open.
