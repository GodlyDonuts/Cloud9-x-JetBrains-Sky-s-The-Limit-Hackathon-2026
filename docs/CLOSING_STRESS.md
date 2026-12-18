# Post-hoc checks on the closing-pick shortlist

The frozen model named the observed turn-20 champion on **167 of 435** drafts. The registered role control reached **140 of 435**. The model alone hit 71 times and the control alone hit 44 times. These checks use the same revealed retrospective cohort and leave every registered result and pass criterion in place. The counts measure exact picks on the observed draft paths. [Protocol](CLOSING_PROTOCOL.md) · [Frozen forecasts](../metis/open/closing-forecasts.json) · [Primary result](../metis/open/closing-results.json)

## Simpler ways to rank the same names

Each rule infers the same missing role from the four visible picks as the registered role control. It uses the same legal observed-pick pool, ranks at most two distinct champions and keeps both slots fixed after turn 17. Each denominator includes the 15 quarantined maps as misses. Rank ties use all field picks in the last 42 days, then all historical field picks, then ascending source champion name.

| Ranking rule in the inferred role | Hits / 435 | Model-only hits | Rule-only hits | Model net on maps 2–5 / 274 |
| --- | ---: | ---: | ---: | ---: |
| 42-day role popularity, registered | 140 | 71 | 44 | +18 |
| 14-day role popularity | 139 | 72 | 44 | +17 |
| 28-day role popularity | 139 | 72 | 44 | +17 |
| 56-day role popularity | 136 | 74 | 43 | +21 |
| 42-day turn-20 counts, then all-time turn-20 counts | 116 | 96 | 45 | +20 |
| All-time turn-20 counts, then 42-day turn-20 counts | 122 | 90 | 45 | +24 |
| Same-league 42-day popularity, then same-league calendar-year popularity, then 42-day global popularity | 126 | 85 | 44 | +23 |
| Ten times 42-day popularity plus older popularity, then 42-day popularity | 124 | 83 | 40 | +27 |

On LTA South's 40 third maps, the model hit nine times. The registered role control hit ten and the 56-day role rule hit twelve. This slice illustrates a miss pattern to examine in the study cohort. It has a small denominator and was inspected after reveal.

## How much does the role estimate explain?

The two methods' most likely roles agreed on **404 of 420** forecasted maps. The model's top role matched the recorded last-pick role on 393 maps and the control's matched on 387. Where both role estimates were correct, the model hit 159 of 383 and the control hit 140. Where the top roles disagreed, the model hit three of 16 and the control hit zero. The model ranks champions across role assignments, while the control ranks for a single inferred role. These paired counts do not identify which model feature caused the improvement.

## Concentration and dependence

The lowest remaining gap after removing all maps with any one last-pick team was **+4.33 percentage points**. Removing Team Secret Whales in that seat left 145 model hits versus 128 role-control hits on 393 maps. On the 40 maps where GAM Esports drafted the last pick, the model hit 12 times and the control hit 14. Both counts describe these drafts only.

Each bootstrap draw resamples whole clusters with replacement within each league and recomputes the pooled difference across the drawn maps. Series blocks preserve paired errors and any dependence among maps in the same series. Grouping by the last-pick team or unordered matchup tests sensitivity to those repeat observations. The percentiles use 20,000 draws with seed 17702025.

| Cluster | Count | 1.25th percentile, pp | 2.5th to 97.5th percentiles, pp | Draws at or below zero |
| --- | ---: | ---: | ---: | ---: |
| Series | 161 | +0.91 | +1.61 to +10.83 | 96 |
| Last-pick team | 17 | +0.44 | +0.96 to +11.93 | 177 |
| Unordered matchup | 56 | +0.59 | +1.28 to +11.41 | 149 |

The series value reproduces the registered lower bound for this comparator. The additional cluster choices provide descriptive sensitivity. Only 17 last-pick teams recur, seats can swap in a series and the same team can recur in different matchup blocks. These draws leave cross-cluster dependence and generalization to a new league unresolved.

## Timing and information boundary

Replacing hidden picks and current player assignments and dropping later maps preserved all 420 projected openings. Replaying the full frozen scorer on those altered inputs reproduced all 48 forecasts from the last admitted multi-game fixture of each league-month, with future fixtures removed from history.

Adding the recorded final-map duration to its source timestamp provides an end-time proxy. No admitted historical fixture had a proxy end after the target cutoff. On 19 of 156 forecasted fixtures, at least one admitted historical fixture would have missed a full six-hour embargo measured from the proxy end. The registered rule measures the six hours from the source timestamp. The proxy supplies a sensitivity check and may differ from actual completion time.

## Reproduce

Place the five pinned public inputs in one directory outside Git using the [calendar and snapshot instructions](CLOSING_CALENDAR.md). Run from the repository root. Python 3.10+ and its standard library suffice. The tool reads local files and writes a JSON report to standard output. Add `--boundary` for the timing and hidden-input checks.

```sh
python3 -m tools.closing_stress /tmp/metis-calendar --boundary
python3 -m unittest discover -s tests -p 'test_closing_stress.py' -q
```

To specify the frozen artifacts explicitly, pass `--forecasts metis/open/closing-forecasts.json --results metis/open/closing-results.json`. The tool checks the frozen forecast digest, reconstructs each scored opening and verifies its pool and registered role shortlist. It also checks each revealed ending and role against the pinned public draft tables. The focused tests use synthetic inputs and run without the snapshots.
