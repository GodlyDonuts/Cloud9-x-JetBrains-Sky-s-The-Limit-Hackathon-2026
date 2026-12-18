# The reserve queue in Korea and China

The 2025 replication fell short of the frozen transport threshold. The regional-plus-player queue found **228 later picks in 400 checks**, tying foreign-only priority and gaining two hits over domestic priority. It exceeded all four comparators in two of four periods. Korea favored the combined queue. In China it trailed both domestic priority and foreign-only priority. Keep the September 2026 LCS advantage scoped to that replay. [LCS replay](RESERVE_FORECAST.md) · [Replication protocol](REPLICATION_PROTOCOL.md) · [Forecast lock](REPLICATION_LOCK.md)

| Queue | Checks | Hits | False alarms | Unresolved checks | Misses | Hits in 2+ series |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Regional plus player | 400 | 228 | 98 | 74 | 1,430 | 140 |
| Domestic priority | 400 | 226 | 99 | 75 | 1,432 | 151 |
| One-off recency | 400 | 180 | 145 | 75 | 1,478 | 108 |
| Domestic among one-offs | 400 | 222 | 107 | 71 | 1,436 | 137 |
| Foreign only | 400 | 228 | 92 | 80 | 1,430 | 150 |

Every method filled its four checks per team in every window. Domestic among one-offs restricted review to the named player's single prior organization appearance on the champion in the assigned role, then applied the domestic ordering. Foreign only kept the same candidate universe and gate, then ranked foreign breadth and patch overlap without the regional queue's player-priority or domestic fallback.

## Where the rule held and broke

| 45-day window starts UTC | Series | Checks per queue | Regional plus player | Domestic priority | One-off recency | Domestic among one-offs | Foreign only |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 15 February | 69 | 104 | 58 | 49 | 37 | 49 | 52 |
| 10 April | 160 | 104 | 89 | 89 | 76 | 92 | 86 |
| 25 July | 140 | 96 | 59 | 69 | 46 | 61 | 69 |
| 8 September | 25 | 96 | 22 | 19 | 21 | 20 | 21 |

The July window is the clearest counterexample. The regional-plus-player queue found ten fewer hits than either domestic or foreign-only priority. Both leagues contributed to that gap. In LCK, the combined queue led foreign-only priority 90 to 88 and domestic priority 90 to 85 across all periods. In LPL, domestic priority found 141 hits and foreign only found 140, compared with 138 for the combined queue.

| Comparator | Pooled hit difference | Dropping one period | Dropping one organization |
| --- | ---: | ---: | ---: |
| Domestic priority | +2 | −7 to +12 | −1 to +4 |
| One-off recency | +48 | +27 to +47 | +43 to +49 |
| Domestic among one-offs | +6 | −3 to +9 | +4 to +8 |
| Foreign only | 0 | −6 to +10 | −3 to +4 |

The differences use matched teams and windows. The threshold required at least two pooled hits over each comparator, strict leads in both leagues and in three of four dates, and a nonnegative lead after dropping any single date or organization. In the first-map sensitivity, the combined queue fell to 146 hits against 158 for domestic priority and 159 for foreign only. With the exact five-role lineup required, it found 202 against 207 and 211. Both sensitivities kept the original queues.

## Coverage and interpretation

The eight league-by-date blocks yielded 394 validated series and 984 maps. Two LPL series groups, covering four indexed games, failed grouping validation. No held-out pick repeated a champion taken in an earlier map of the same reconstructed series. Six of the ten LCK teams forecast in February had no games during its evaluation window. Across the eight blocks, 84 of 100 forecast team-windows supplied later series. There were 1,658 eligible positives among 14,838 registered decisions and 114 further eligible uses outside their prior champion-role universes. The combined queue had same-patch regional evidence for 710 of its 2,786 eligible candidate-series opportunities.

The observation records player, role and draft use. The opportunity proxy uses bans and earlier series picks. It counts a rival's same-map pick as available and can overstate availability at the decision turn. Shared matches, repeated organizations and patches make the totals descriptive. The 2025 export was previously used to study LEC and LTA North and included some LCK and LPL source-role observations. This test applied a different endpoint to those East Asian target leagues using a fixed retrospective export. Later corrections can enter that snapshot. The evidence measures stage use and leaves competitive value, practice benefit and causal transfer unmeasured.

## Reproduce locally

Use Python 3.10+ from the repository root. Keep the source files and forecast manifest in a scratch directory. The commands after download run offline with no credentials. The rolling export URLs may change content. The runner checks the original compressed file hashes before joining records and verifies the locked manifest before opening evaluation labels.

```sh
mkdir -p /tmp/metis-replication
curl -fLsS https://chaincc.lol/data/chaincc-players-2025.csv.gz \
  -o /tmp/metis-replication/chaincc-players-2025.csv.gz
curl -fLsS https://chaincc.lol/data/chaincc-teams-2025.csv.gz \
  -o /tmp/metis-replication/chaincc-teams-2025.csv.gz
python3 -m metis.replication /tmp/metis-replication --freeze \
  > /tmp/metis-replication/frozen.json
python3 -m metis.replication /tmp/metis-replication \
  --manifest /tmp/metis-replication/frozen.json --timing > /tmp/metis-replication/replication.json
cmp /tmp/metis-replication/replication.json metis/public/replication.json
METIS_REPLICATION_SNAPSHOTS=/tmp/metis-replication \
  python3 -m unittest discover -s tests -p test_replication.py -v
```

The local pinned replay took 9.56 seconds and reproduced a 58,300-byte aggregate. A direct parity check against the original 2026 ranker matched all three transferred ranks, lineup and prior-patch fields across all 14,838 registered candidates.

ChainCC, *League of Legends esports match dataset*, 2025 player and team exports, accessed 17 December 2026. The [derived aggregate](../metis/public/replication.json) is under CC BY 4.0. MĒTIS joins drafts to player roles, filters and reconstructs series, ranks prior evidence and scores held-out picks. Input checksums and the canonical manifest digest are recorded in the aggregate. [ChainCC open data](https://chaincc.lol/free/data) · [Collection methods](https://chaincc.lol/about/methodology) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
