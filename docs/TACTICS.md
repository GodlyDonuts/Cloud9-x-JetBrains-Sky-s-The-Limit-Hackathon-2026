# The river checks add little to a first-dragon forecast

On 512 held-out LCK, LPL and LEC games in 190 inferred series, the five checks improved first-dragon log loss by **0.000079 nats per game** over prior team performance and map side. The 95% series-bootstrap interval was **−0.000063 to +0.000222**, entirely below the pre-set useful gain of **+0.005**. The fitted check coefficient was slightly negative (−0.00164 per check of blue–red difference). The raw higher-scoring team took first dragon **203 times in 423 games without a tie (48.0%)**, with 220 counterexamples and 89 tied scores. The latter counts use only observed compositions and first-dragon flags. The losses and coefficient come from fitted models. [Frozen protocol](TACTIC_PROTOCOL.md) · [Aggregate results](../metis/public/tactics.json)

Use the checks to name assignments in a scrim. Ask who holds the approach, who starts, and what happens if the first initiation gets reset. Let the replies and available players decide which draft branch deserves rehearsal. For each repetition, record whether the team established the setup it called and why it chose to contest, trade or concede. First dragon alone misses each of those decisions.

## Cohort and checks

The file contained 1,571 candidate games across the three leagues. The protocol excluded six games in groups with invalid series numbering and ten holdout games with missing or noncomplementary first-dragon flags. Each remaining game had two consistent team rows, all ten picks resolvable in the frozen catalog, and dragon totals consistent with the flagged side taking a dragon. The source had a game number but lacked a series identifier and a completeness flag. An audit checked that the opponent names on both rows agreed with the paired team names in all 1,571 candidate games. [ChainCC team data and license statement](https://chaincc.lol/free/data)

| Period | Eligible games | Inferred series | Blue first dragon | Red first dragon | Check-score ties |
|---|---:|---:|---:|---:|---:|
| January–February warm-up | 402 | 184 | 141 | 261 | 83 |
| March–June fit | 641 | 246 | 256 | 385 | 134 |
| July–November holdout | 512 | 190 | 181 | 331 | 89 |

The latest candidate game in the export was September 20. The holdout window extended to November 30 as registered. Thus the realized sample covers only part of that window. The export gives timestamps without a timezone, so grouping and cutoffs use its reported calendar dates. The series proxy groups the same league and unordered opponents on the same or adjacent dates, then validates game numbers. The history model freezes each club's information at the start of the series, or at July 1 for the holdout, with the specified day buffer. Its blue-minus-red feature reverses sign when the teams switch sides. Exact team labels provide the club history, including across possible roster changes.

## Comparisons

| Model | Log loss in nats/game | Brier loss |
|---|---:|---:|
| 50% reference | 0.693147 | 0.250000 |
| Side only | 0.654104 | 0.230674 |
| Team history and side | 0.653893 | 0.230577 |
| Five checks, team history and side | 0.653814 | 0.230539 |

The recorded first dragon went to red in 331 of 512 held-out games. The side estimate came entirely from the fit period. The paired gain remained small with equal series weights (+0.000078 across 190 series) and among games with a score difference (+0.000096 across 423 games in 185 series). LPL went in the other direction.

| Holdout league | Games | Inferred series | Paired log-loss gain |
|---|---:|---:|---:|
| LCK | 152 | 52 | +0.000174 |
| LEC | 137 | 53 | +0.000206 |
| LPL | 223 | 85 | −0.000063 |

Resampling 25 league/week blocks gave a 95% interval of −0.000066 to +0.000238. The intervals condition on the fitted models. Inferred series boundaries and repeated participation by teams across weeks limit how broadly the result generalizes. The kit tags are today’s fixed scouting assumptions applied retrospectively across the sampled patches. The comparison concerns a linear signal for first dragon given the finished drafts. River setup, execution, the value of delaying a draft commitment and game wins require separate measurements.

## Post-run check of side and objective coding

The benchmark reads the map-side labels from `side` and the target from that team's `firstdragon` flag. Riot's 2026 First Selection rules let teams separate map side from draft order. In this export, the team labeled red drafted first in 1,030 of 1,571 candidate games. These are descriptive counts, and the side association can reflect selection, scheduling or play. [Riot's 2026 First Selection announcement](https://lolesports.com/en-GB/news/season-start-2026-lol-esports)

An additional check matched each row's opponent dragon total to the opposite team's own dragon total in all 3,142 rows. Of the 1,571 paired candidate games, 978 flagged red, 583 flagged blue, and 10 had both flags false and both dragon totals zero. The frozen protocol excluded those 10 games. Among eligible games, red took first dragon in 63/83 in July (75.9%), 198/322 in August (61.5%), and 70/107 in September (65.4%), compared with 385/641 (60.1%) during the fit period. July's small sample includes 49 games from LPL, so the monthly change mixes time with league coverage.

Three manually inspected Game 1 timelines agreed with the export on who took first dragon and which map side they played. Movistar KOI took it from blue at 7:03 on July 24, SK Gaming took it from red at 5:38 on August 1, and KT Rolster took it from red at 6:09 on September 1. These spot checks cover both sides in two leagues. They are a cross-check of three flags and cannot establish the accuracy of the full export or how independent the providers' underlying feeds are. [Movistar KOI–G2 timeline](https://gol.gg/game/stats/80337/page-timeline/) · [GIANTX–SK timeline](https://gol.gg/game/stats/80520/page-timeline/) · [Gen.G–KT timeline](https://gol.gg/game/stats/82414/page-timeline/)

## Reproduce on the frozen snapshot

Requires Python 3.10+ and the ChainCC team file, kept outside the repository. ChainCC updates the download, so a current file may have a different digest. The pinned digest guards the exact reproduction command. Running without the digest guard evaluates the current snapshot with the same protocol. Re-evaluation took under a second on the development machine. [Official data download](https://chaincc.lol/free/data)

```sh
mkdir -p /tmp/metis-tactics
curl -fL https://chaincc.lol/data/chaincc-teams-2026.csv.gz \
  -o /tmp/metis-tactics/chaincc-teams-2026.csv.gz
python3 -m metis.tactics /tmp/metis-tactics/chaincc-teams-2026.csv.gz \
  --expected-sha256 8890fff677c1e7d657d137906bc156da407bb192059b770af4ddf168ff2f3823 \
  --output /tmp/metis-tactics/aggregate.json
cmp /tmp/metis-tactics/aggregate.json metis/public/tactics.json
python3 -m unittest discover -s tests -p test_tactics.py -v
```

The input attribution is **ChainCC. League of Legends esports match dataset (accessed 17 December 2026)**. ChainCC describes Oracle’s Elixir as its source for historical drafts and scoreboards. MĒTIS paired the team rows, applied the chronological cohort and coverage filters, and published only scoring aggregates. [Dataset](https://chaincc.lol/free/data) · [Source methodology](https://chaincc.lol/about/methodology) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
