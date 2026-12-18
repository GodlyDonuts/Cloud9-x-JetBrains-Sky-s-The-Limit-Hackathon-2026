# Pre-series selection and analysis lock

December 17, 2026 Eastern. This fixes the pair coefficients, analysis code and reporting conventions **before reading the 2026 Challengers draft columns**. An earlier schedule-only join established the [inventory](CHALLENGE_CALENDAR.md). This is an internal retrospective analysis. Its order of operations can be checked in Git. It is neither a prospective forecast nor external registration.

## What was selected

[Fit plan](PAIR_FIT.md) and implementation `8683c37`. The [question, controls and decision thresholds](CHALLENGE_PROTOCOL.md) were fixed in `f3edea9`. Use the exact development corpus in [the prior study](CLOSING_DEVELOPMENT.md), with 2,658 background maps from 2024 and 1,835 development maps from 2025. The first-pair model sees 1,055,816 candidate rows in 1,484 club opportunities. There were 715 positive opportunities released before or at the July boundary. Of the 460 later opportunities, 456 contained at least one eligible pair that appeared. Keep all 460 in every validation denominator.

| Terms | Penalty | Equal weight by opportunity | Weight by number of positives |
|---|---:|---:|---:|
| 12 | 3 | 47 | 46 |
| 12 | 30 | 48 | 49 |
| 54 | 3 | 50 | 52 |
| 54 | 30 | **57** | 49 |

The four control totals were 15 club, 48 local, 54 other leagues and 57 combined. The winner among the fitted variants tied the simple combined rule. These figures informed selection and do not demonstrate an improvement. Its 57 hits comprised 14 LCK, 7 LEC, 24 LPL and 12 LTA North opportunities.

Use all 54 columns in [this exact order](../metis/new_pair.py), equal group weights, L2 penalty 30 and no nonlinear postprocessing. The final conditional logit fit used 1,171 positive opportunities, with the last released September 28, 2025 at 23:10:18 UTC. Use the [seven-decimal vector](../metis/open/first-pair-weights.json) directly. The model can learn proxies for compatible roles and whether a pair has recently been used abroad. A high rank says nothing about causation, scrims or strength.

## Reproduce

On Python 3.11 with NumPy 2.3.5 and SciPy 1.17.0, the following fit made identical files twice locally. Use [the public development snapshots](CLOSING_CALENDAR.md), [2026 files](CLOSING_LCS.md) and [calendar](CHALLENGE_CALENDAR.md) outside the repository. Different optimization environments may yield numerical differences. Scoring uses the fixed weights and standard library only.

```sh
OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 python3 -m tools.fit_pair /tmp/metis-calendar /tmp/first-pair-fit.json
cmp /tmp/first-pair-fit.json metis/open/first-pair-weights.json
python3 -m unittest discover -s tests -p 'test*challenge*.py'
python3 -m unittest discover -s tests -p test_new_pair.py
python3 -m tools.challengers /tmp/metis-extra-calendar /tmp/metis-2026 /tmp/proposals.json --freeze /tmp/metis-calendar
```

Save the proposal object digest separately and commit that record before using `--reveal`. Reordering or modifying any line of evidence changes the digest except for immaterial JSON formatting and key order. No label-join function is called by the freeze command. Building the inputs still entails reading raw drafts to check legality and to supply earlier history to later fixtures. The ranking functions see only a club query or a turn-17 opening with eligible history.

| Frozen material | SHA-256 |
|---|---|
| Protocol bytes | `860c48ced90113a2ea80a0ed430da6659c0fc3f3debf2bd6ad9527b1cd51d566` |
| Pair selection plan bytes | `742b2f77632f16d44602ecdebd854987c8a10a22571b559f7c590f0db4b09c65` |
| Pair feature code bytes | `711c1fe21d9605bbdb9e4bc6eb62b2f3e9ef9f181fb3a92d269abf29fcc3e4ef` |
| Fit code bytes | `1cdb7b57c83dcd0364b850f632c5dc8dd78c7f92d9557a21e3b4be3edf2c0e11` |
| Pair fit object | `01e4dbf9c5782cf9d4a50a26b3c56f007bf49eda73c0cc0641091945582c932d` |
| Closing fit object, use September 1 version | `af6950c404546aaef86382e1e7c0852738f6f12ad1b8507b0db7c2214ea0516c` |

## Exact conventions

- Tables use first selection independently of side. One blank or repeated pick quarantines both tasks for that fixture. It prevents a clean certificate of later non-use by either team. Missing bans alone exclude a fixture from the closing comparison's history. The pair model may retain those picks. A missing ban gives no evidence that a champion was banned. In that circumstance a pair reported as previously open might actually have been unavailable. Missing role joins do not impute player assignments.
- All first-pair frequencies use complete earlier series. A fixture releases six hours after its last source timestamp. Calendar windows are inclusive at the old end. For each chosen pair record the latest example for each champion, recent and seasonal starts, prior apparent passes and counts outside the domestic league. Monitor historical foreign team IDs over 56 days independently of the 42-day control.
- Count a false suggestion once per issued spot that fails to appear. Include an ungradeable issue as a miss. Report unused spots separately. If two selected pairs appear in the same fixture the primary method still earns one club hit. The first success example must have no hit from any of the four controls. The first failure example must be a miss against the pooled best control, whether or not other controls also caught it.
- Resolve equal pooled control totals in protocol order. For pairs this is club, local, foreign, combined. For closing it is field, team, role, team in role. Report the extra-slot diagnostic for all five methods. Use it only after one or both names are taken at 18–19 and the third name remains free. Every forecast with a third option costs one preparation unit, even when it never comes into play. The extra option has no effect on the two-name comparison.
- The [separate scorer](../metis/challenge_score.py) checks the original fixture boundaries and independently reconstructs the pre-series candidate pool and earlier appearances. [Shared draws](../metis/challenge_stats.py) are whole fixtures within league. Leaving one team out removes that club's predictions. It does not remove estimates for its opponents or erase it from the historical records. No model is refitted.
- After the outcome join, compare ordered actions to public Cargo records where available. Describe any ambiguity in that audit separately. Do not replace or omit primary cases based on the comparison.
