# Early resource comparisons for the Lab

**Compare Blaber's Wukong and Pantheon on early resource load.** Before the June 13 replay, Blaber had five Wukong series and three Pantheon series for Cloud9. His Wukong averaged 19.41% of team gold gained from 10 to 15 minutes. Pantheon averaged 18.60%. Across all six early measurements his observed mean shares differed by at most 0.91 percentage points. The reference sample covers 182 Wukong series and 265 Pantheon series from LCS, LCK, LPL and LEC. Its largest adjusted gap was 0.75 points, or 0.76 points with all Cloud9 observations removed from the reference fit. Both fits met the predeclared early-resource closeness threshold. Wukong and Pantheon share one of four combined job tags in the Lab's catalog. Keep them in the same early resource-load review and use the scrim to test whether each can execute the branch's intended job.

**Keep Malphite's resource needs open.** The reference has three Malphite top series and 229 K'Sante top series. It shows Malphite taking 5.24 percentage points less of his team's XP gained from 10 to 15 minutes. The adjusted gap is 1.98 points and remains 2.07 points with Cloud9 excluded. Thanatos had one prior Malphite series and seven K'Sante series. Their corresponding observed shares for Thanatos were 28.09% and 28.10%. The broad sample and the player comparison both fall short of the support gate for Malphite. In a scrim, log his five-minute CS and XP alongside the assigned lane and wave context before assuming he can use K'Sante's resource plan.

**Treat playoff Jax as a separate practice check.** The four-league profiles put Jax close to both Ambessa and Gwen at the September 1 cutoff, including after Cloud9 is excluded. The LCS-only view puts Jax 4.76 percentage points below Ambessa and 3.64 points below Gwen on share of team CS gained from 10 to 15 minutes, compared with 1.23 and 0.84 points in the broad profiles. Thanatos had four Ambessa series, two Gwen series and zero Jax series for Cloud9. Preserve that contradiction when choosing a scrim branch. A meaningful check is whether Jax can maintain the proposed branch's CS and XP targets from 10 to 15 minutes with the same lane and jungle plan.

| Additional registered card | Exact player and team series | Four-league series | What to review |
| --- | ---: | ---: | --- |
| Thanatos, Twisted Fate top | 1 | 14 | Early farm and XP from the top slot. The one-match player sample leaves the comparison open. |
| APA, Twisted Fate mid | 2 | 57 | Mid's own baseline. Comparing gold across roles directly also reflects different team roles and draft contexts. |
| Zven, Yunara bot | 7 | 278 | Zven averaged 29.20% of team gold gained from 10 to 15 minutes, compared with 27.44% in the reference. Inspect the wave and support context before budgeting around that difference. |
| Morgan, Camille top | 1 | 17 | Record the top role's own resource demand for the Team Liquid closing pair. |
| Quid, Galio mid | 2 | 116 | Keep the mid role's resource evidence separate. The two player samples leave the joint closing-pair resource plan open. |

## Holdout results

Each value is LCS series-weighted mean absolute error in percentage points for the six early coordinates. Lower is better. All baseline comparisons use the same supported rows in their panel.

| Prior cutoff | Series | Rows | League-role mean | Player baseline | Player plus champion | Series wins–losses vs player |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| June 13 | 26 | 565 of 620 | 1.759 | 1.770 | 1.719 | 23–3 |
| September 1 | 14 | 455 of 470 | 1.739 | 1.741 | 1.674 | 13–1 |

The champion adjustment improved on the stronger baseline by **2.33% in June** and **3.74% in September**. June fell short of the 3% error reduction and the registered 40-series coverage floor. Jungle error actually went up relative to both simple baselines in June. September cleared the numerical gate on its own. Excluding Cloud9 from the champion reference fit yielded 1.717 on 564 comparable June rows and 1.674 on 454 September rows. Keep the estimates descriptive because the preregistered joint gate requires both windows to pass.

| Prior cutoff | Series | Rows | Player baseline | Kit neighbor | Resource neighbor | Series wins–losses vs player |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| June 13 | 26 | 565 | 1.770 | 1.814 | 1.725 | 22–4 |
| September 1 | 14 | 455 | 1.741 | 1.765 | 1.711 | 13–1 |

The resource neighbors reduced error relative to the stronger baseline by **2.58% in June** and **1.76% in September**, below the 3% threshold in both. Their use in June jungle and September bot slightly increased mean error compared with the role-specific player baseline. In September one resource-neighbor prediction exceeded the player baseline's row error by at least one point, versus two for kit neighbors. The reference puts Pantheon closest to Trundle and Yunara closest to Jinx, both with zero shared Lab tags. These are descriptive similarities in early shares. The error results leave rank-based coaching recommendations unverified.

## Reading and reproducing the profiles

The fixture freezes an independent fit at June 13 and September 1 UTC midnight. For an input date between them, the latest prior snapshot can serve as a stale reference. An input predating June 13 has no supported snapshot. The full sample uses series validated by the reserve study's draft join and map order checks. June had 1,111 complete-resource prior maps of 1,183 and September had 1,547 of 1,667. LPL accounted for 71 of 72 excluded prior maps in June and 119 of 120 in September. LEC accounted for one in each history. An invalid LCK series was also rejected during draft and series validation. Both LCS holdouts had complete resource data. Feed coverage differs by league, and the four-league averages reflect the remaining series mix.

The six numbers are shares of own-team gold, XP and CS at minute 10 and gained during minutes 10–15. An increase in share can reflect teammates taking less. Gold includes passive and other non-farm income. CS has no coordinates. The resource profile cannot establish a lane swap, a teleport, a player giving up a wave or who caused the gap. Final earned gold is shown as context only, and the model uses neither wins nor final resources. The adjusted estimates use league-role centering plus shrinkage for player-organizations and champion-roles. Opponent, side, patch, team strategy, matchup and selection can still change the result. The loss unit is a later series and these are small, overlapping league environments. Avoid deriving statistical certainty from individual player-map counts.

Earlier MĒTIS work had used the same public archive, and the 14-series playoff holdout size was known before scoring. That size informed the September floor of 10. The June floor was frozen at 40 and its 26 eligible series could never meet that floor on this cutoff. No floor was reduced in response to the test. The cases were selected with hindsight about the draft. The temporal replay uses the December export, which can include later corrections. The procedure was privately checkpointed before resource labels were opened. [Frozen protocol](RESOURCE_PROTOCOL.md)

With Python 3.10+ from the repository root, supply the same pinned 2026 public files as the reserve study. The exporter validates both compressed-file checksums and runs offline without credentials.

```sh
python3 -m metis.resources /tmp/metis-overseas --timing > /tmp/resource-replay.json
cmp /tmp/resource-replay.json metis/public/resources.json
METIS_RESOURCE_SNAPSHOTS=/tmp/metis-overseas python3 -m unittest discover -s tests -p test_resources.py -v
```

The verified exporter took 4.61 seconds and produced a byte-identical 207,551-byte fixture. Its SHA-256 is `b8d1068edf9dc01d4e4cbacc5ba8f24e231f2d5d1e0e8b2b216fccabb4bc0cc1`. The file URLs roll forward. Reproduction requires cached copies with the hashes in the [aggregate fixture](../metis/public/resources.json). Download instructions and attribution are in the [reserve study](RESERVE_FORECAST.md).

ChainCC, *League of Legends esports match dataset*, 2026 player and team exports, accessed 17 December 2026. MĒTIS filters the data, reconstructs series and computes derived aggregates under CC BY 4.0. [ChainCC data](https://chaincc.lol/free/data) · [Collection methods](https://chaincc.lol/about/methodology) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
