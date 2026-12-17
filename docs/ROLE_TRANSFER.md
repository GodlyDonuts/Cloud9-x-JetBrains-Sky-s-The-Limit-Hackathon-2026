# Role transfer across regions

In the 2025 historical replay, the recent Korea and China rule found **one recurring new role in an 18-check budget**, tying both active baselines. It queued four checks. Season-wide regional evidence and local draft priority each queued 17 checks and caught the same case. The recent rule failed its frozen promotion criterion. It generated a shorter list in this replay, with too few positive outcomes to establish an advantage.

| Forecast | Queued | Hits | False alarms | Queued unresolved | Blank slots |
| --- | ---: | ---: | ---: | ---: | ---: |
| Recent regional role | 4 | 1 | 2 | 1 | 14 |
| Season regional role | 17 | 1 | 9 | 7 | 1 |
| Local draft priority | 17 | 1 | 9 | 7 | 1 |
| No checks | 0 | 0 | 0 | 0 | 18 |

The recent rule led the best baseline by zero hits across all six league and calendar decisions. Dropping one calendar block at a time still yields a zero-hit difference. The promotion rule required a lead of two hits overall and ahead-of-both performance in two calendar blocks. There were 904 registered champion-role decisions, of which 627 were evaluable. Twenty-four had enough prior unbanned opportunities plus any first-map source use, and four had the two recent source uses that the recent rule required. The registered universe yielded one recurring adoption, and all active methods caught it. Two other previously played champions recurred in a locally unseen role outside the registered universe. No checks therefore missed one registered adoption. The 277 unresolved decisions fell below the minimum of six unbanned holdout series.

## Before and after the April cutoff

**Corki, LTA North, bot to mid.** Seven local organizations had used Corki bot in 11 first-map series. Before 15 April, Corki mid appeared in 12 recent LCK and LPL series across 10 organizations, with three series in Korea and nine in China. All three active methods queued it. It appeared mid in **2 of 25** unbanned LTA North holdout series, first on 21 April. Both picks came from one organization with the same role-assigned lineup already observed before cutoff. The descriptive 95% Wilson interval was 2% to 25%. Both target picks came on 15.08, while the recent source evidence came on 15.04, 15.06 and 15.07. This confirms a recorded role change for the league during the holdout. The role could be worth a player and draft review. The replay cannot tell whether both roles were credible at the same turn for that lineup.

**Jax, LEC, top to jungle.** Eight prior LEC first maps across six local organizations supported the top anchor. Two LPL organizations used Jax jungle in two recent first maps on 15.07. It appeared jungle in **0 of 23** unbanned LEC spring holdout series. The descriptive 95% Wilson interval was 0% to 14%. The recent rule queued it again at the May cutoff, when the LEC provided just three unbanned opportunities and the result was unresolved. Pantheon mid also received a spring LEC alert and appeared in **0 of 23** unbanned opportunities.

## Coverage and limits

| Holdout starts | LTA North series | LEC series | Recent rule checks | Recent rule hits |
| --- | ---: | ---: | ---: | ---: |
| 15 April | 30 | 28 | 3 | 1 |
| 30 May | 6 | 5 | 1 | 0 |
| 25 July | 21 | 23 | 0 | 0 |

The two domestic targets contributed 113 holdout series. Early summer offered too few LEC series to score any candidate. Two LPL groups failed game-number validation. All other scoped history and holdout drafts passed the join checks. Across the four recent nominations, zero holdout opportunities shared a patch with that candidate's recent source use. Whole-series splits and game-one scoring control for carryover within a Fearless series. The calendar opportunity proxy still counts every series where neither side banned the champion, even when the intended role would have been unsuitable. Repeated organizations and patches limit Wilson interval interpretation, and the later snapshot cannot certify when each original match record appeared. The cohort tracks domestic competition, so player imports, roster moves, excluded events and private practice could explain later adoption. The role label does not measure a different macro plan or its effectiveness.

## Reproduce locally

Use Python 3.10+ and the pinned public files. This example downloads both inputs to a scratch directory outside the repository. After download, the two commands run offline without credentials. The first command writes a forecast manifest from prior windows. The second verifies that manifest before computing the held-out scores. A single invocation without either flag also reproduces the aggregate.

```sh
mkdir -p /tmp/metis-roletransfer
curl -fLsS https://chaincc.lol/data/chaincc-players-2025.csv.gz \
  -o /tmp/metis-roletransfer/chaincc-players-2025.csv.gz
curl -fLsS https://chaincc.lol/data/chaincc-teams-2025.csv.gz \
  -o /tmp/metis-roletransfer/chaincc-teams-2025.csv.gz
python3 -m metis.role_transfer /tmp/metis-roletransfer --freeze \
  > /tmp/metis-roletransfer/frozen.json
python3 -m metis.role_transfer /tmp/metis-roletransfer --manifest /tmp/metis-roletransfer/frozen.json \
  --timing > /tmp/metis-roletransfer/flex.json
cmp /tmp/metis-roletransfer/flex.json metis/public/flex.json
python3 -m unittest discover -s tests -p test_role_transfer.py -v
```

The checked-in fixture is 24,679 bytes. The local verified evaluation took approximately 4.5 seconds. The [frozen protocol](FLEX_PROTOCOL.md) records the universe, thresholds and case selection. Its SHA-256 is `15f6a14c8ce49215713a995235c8d061c2d7df9752e69836e5a516306512ae96`. The [aggregate](../metis/public/flex.json) records hashes for both compressed inputs and the forecast manifest. The manifest is a reproducibility aid with no external timestamp.

ChainCC, *League of Legends esports match dataset*, 2025 player and team snapshots, accessed 17 December 2026. ChainCC authorizes adaptation and redistribution under CC BY 4.0 with attribution. MĒTIS filtered the source into series, joined player roles to draft records and computed the published aggregates. The derived fixture is available under CC BY 4.0. [ChainCC open data](https://chaincc.lol/free/data) · [ChainCC data methods](https://chaincc.lol/about/methodology) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
