# Opponent reserves for a four-check review

On 1 September 2026, the regional-plus-player forecast would have queued **isles on Renata Glasc support** third among LYON's four checks. Isles had played it once for LYON, below the default two-game team gate. In the preceding 56 days, 18 LCK, LPL and LEC organizations used it in the same role across 23 series. The frozen card lets a coach flag that role for VOD review before revealing the later drafts. LYON used the pick in **three of five eligible series**, including game two on 19 September and game three on 3 October against Cloud9. There were 10 eligible maps and eight maps excluded by earlier Fearless picks. The same role appeared in the same-patch foreign sample.

Ask the coach to review how early LYON showed the pick and which response remains available with Renata Glasc still in the draft. Keep the candidate in the review queue while the coach verifies current player, patch and turn-level availability. The study measures recorded stage appearances. A recorded pick gives no estimate of win probability, practice benefit, draft-turn surprise or whether foreign play caused local adoption.

## Forecast performance

| Queue | Checks | Hits | False alarms | Queued unresolved | Misses | Hits in 2+ series |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Regional plus player | 32 | 13 | 11 | 8 | 74 | 4 |
| Domestic priority | 32 | 10 | 14 | 8 | 77 | 2 |
| One-off recency | 32 | 10 | 16 | 6 | 77 | 1 |
| No checks | 0 | 0 | 0 | 0 | 87 | 0 |

The regional rule met the predeclared promotion threshold for allocating review slots. It gained three hits over each baseline and led both on LYON, Sentinels and Team Liquid. Its lead ranged from one to four hits over each baseline when dropping one team at a time. Four of the 13 regional hits overlapped domestic priority, and six overlapped one-off recency. Regional hits spanned 10 distinct series, with multiple hits in six. The check budget is small relative to the registered universe. Seventy-four of 87 possible hits went unqueued, and one further pick, **Dhokla's Garen top for LYON**, was outside the prior champion-role universe and therefore unrankable.

| Organization | Regional plus player | Domestic priority | One-off recency | Later series |
| --- | ---: | ---: | ---: | ---: |
| Cloud9 | 2 | 3 | 1 | 5 |
| Dignitas | 0 | 0 | 1 | 1 |
| Disguised | 1 | 1 | 1 | 1 |
| FlyQuest | 0 | 0 | 1 | 4 |
| LYON | 4 | 2 | 2 | 5 |
| Sentinels | 2 | 1 | 0 | 3 |
| Shopify Rebellion | 2 | 2 | 3 | 5 |
| Team Liquid | 2 | 1 | 1 | 4 |

**Highest-ranked hit.** Cloud9's Thanatos had one prior Jayce top game for Cloud9. The recent regional evidence was 72 series across 29 organizations. Jayce top appeared in **one of five** eligible Cloud9 series, in game three against LYON on 3 October. Blaber's Naafiri jungle was the other Cloud9 hit, with picks in **two of five** eligible series. Cloud9's domestic queue still found three hits. Milio support and Ahri mid in the regional queue returned zero picks in five eligible series each.

**Highest-ranked false alarm.** FlyQuest's Gryffinn had one Skarner jungle game for FlyQuest and the recent regional signal covered 47 series and 27 organizations. Skarner jungle appeared in **zero of four** eligible series across 13 available maps. Those opportunities all shared a patch with prior foreign evidence.

**Highest-ranked miss.** LYON's Berserker had one prior Xayah bot game with the team. It ranked fifth with 31 recent foreign series and 19 organizations. Xayah bot appeared in **one of five** eligible series, in game four against Team Liquid on 4 October. It sits immediately outside the budget.

## What the historical replay covers

At cutoff, 213 valid LCS maps across 81 series and 1,454 foreign maps across 593 series supplied the prior evidence. One LCK game belonged to an invalid series group. The eight LCS queues registered 1,479 champion-role-player combinations outside the default unopened-draft gate. Of those, 1,082 were evaluable and 397 unresolved. The later window contains 47 valid maps across 14 LCS series, all on patch 16.17. No champion repeated after an earlier pick in the same holdout series. Of 103 queued regional candidate-series opportunities, 99 shared a patch with prior foreign use. Dignitas and Disguised each supplied just one later series.

The game-one sensitivity found six regional hits, five for one-off recency and three for domestic priority. The lead over the stronger baseline shrank from three hits to one, below the frozen pooled promotion requirement. Results were identical under exact five-role lineup continuity. The evaluation counts a series when at least one map offers the recorded player-role an unbanned champion free from a prior-map lock. A rival's same-map pick can count as available under this proxy. Actual draft timing, role fit, private preparation and role eligibility require review. The winning rule combines prior player evidence, foreign breadth, patch overlap and domestic priority. The comparisons evaluate those queues as rules and leave the independent contribution of each signal unmeasured.

This is a single retrospective cutoff. Shared matches, repeated organizations and one later patch restrict generalization. Earlier work used portions of the snapshot, and the 47-game holdout size was known. The protocol and candidate ranks were fixed at private checkpoints before opening later draft labels for scoring. The December data snapshot allows records and corrections that may have appeared after the nominal cutoff. Use the result as a bounded reason to screen later-map reserves and retest on another independent cutoff before establishing a standing scouting practice. [Protocol](RESERVE_PROTOCOL.md) · [Forecast lock](RESERVE_LOCK.md)

## Reproduce locally

Use Python 3.10+ from the repository root. Download the pinned public files to a scratch directory outside the repository. The forecast, verification and scoring commands then run offline without credentials.

```sh
mkdir -p /tmp/metis-reserves
curl -fLsS https://chaincc.lol/data/chaincc-players-2026.csv.gz \
  -o /tmp/metis-reserves/chaincc-players-2026.csv.gz
curl -fLsS https://chaincc.lol/data/chaincc-teams-2026.csv.gz \
  -o /tmp/metis-reserves/chaincc-teams-2026.csv.gz
python3 -m metis.reserve_forecast /tmp/metis-reserves --freeze \
  > /tmp/metis-reserves/frozen.json
python3 -m metis.reserve_forecast /tmp/metis-reserves \
  --manifest /tmp/metis-reserves/frozen.json --timing > /tmp/metis-reserves/reserves.json
cmp /tmp/metis-reserves/reserves.json metis/public/reserves.json
METIS_RESERVE_SNAPSHOTS=/tmp/metis-reserves \
  python3 -m unittest discover -s tests -p test_reserve_forecast.py -v
```

The current URLs are rolling exports. The runner requires the exact compressed-payload hashes listed in the aggregate and fails if either export changes. Future reproduction then requires a local copy of the pinned releases. The canonical forecast hash is `b88179d554add90c96d419186151cfe5cd7112b99f3f506ffeb6f717b2ac2f15`. The frozen protocol SHA-256 is `1997c2188cb15c7158a9d9cbed0a8310a41749525b0431ce2c8d43454872074c`. The local verified scoring run took 2.40 seconds and produced an 81,776-byte [aggregate fixture](../metis/public/reserves.json). Its coaching cards carry separate prior and revealed observations.

ChainCC, *League of Legends esports match dataset*, 2026 player and team exports, accessed 17 December 2026. MĒTIS filters and reconstructs series, joins role labels to drafts, computes rankings and publishes derived aggregates under CC BY 4.0. [ChainCC data](https://chaincc.lol/free/data) · [Collection methods](https://chaincc.lol/about/methodology) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
