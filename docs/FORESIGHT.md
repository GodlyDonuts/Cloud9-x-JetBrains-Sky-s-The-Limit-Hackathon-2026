# Historical draft-pattern adoption

## Observed replay

The frozen regional rule raised **zero alerts and missed one qualifying adoption** in the August 2026 LCS holdout. It matched the never-alert baseline. The LCK and LPL source contributed 26 first-game drafts. No registered pair appeared twice on qualified source opportunities. The LCS holdout contributed 19 first-game drafts and the LCS historical comparison 32. The history and holdout each excluded one series with unusable metadata. The rule cannot distinguish a shortage of repeat exposure from a lack of regional transfer.

**Lucian + Milio** was the miss. The pair went unpicked in 19 qualified recent LCK/LPL opportunities and four qualified prior LCS opportunities. It appeared in **3 of 12** qualified LCS holdout opportunities, a rate of 25% with a descriptive 95% Wilson interval of 9% to 53%. By holdout patch it appeared in 0 of 4, 1 of 4 and 2 of 4 eligible series. Prior LCS opportunity was below the forecast rule's minimum. The result describes a later draft choice under the registered threshold. The study had **no same-patch source and holdout series**. All of the source was on 26.14, while the target played 26.15 through 26.17.

| Method | Hits | False alarms | Misses | Correct rejections | Unresolved |
| --- | ---: | ---: | ---: | ---: | ---: |
| Regional transfer | 0 | 0 | 1 | 745 | 1,084 |
| LCS history | 0 | 3 | 1 | 742 | 1,084 |
| Source only | 0 | 0 | 1 | 745 | 1,084 |
| Never alerts | 0 | 0 | 1 | 745 | 1,084 |

The LCS-history alerts that failed were Ashe + Jarvan IV, Ashe + Seraphine and Jarvan IV + Rumble. They had eight, sixteen and eight qualified holdout opportunities respectively, with zero appearances each. On the 686-pair low-prior-uptake subset, 467 pairs were evaluable and none met the adoption criterion. The auxiliary family of 1,830 adoption-rate tests had zero Holm-adjusted rejections. The 1,084 unresolved pairs fell below the six-opportunity holdout floor. Reporting accuracy across the remaining negative-heavy set would obscure the missed adoption.

With legality alone as the opportunity definition, 1,596 pairs were evaluable and the frozen rule missed two. It also missed Ziggs + Camille, which appeared in 2 of 17 legal opportunities and had zero opportunities under the prior club-use proxy. Across all 19 drafts, four selected pairs were outside the frozen universe and six in-universe selections were excluded by the club-use proxy. Recorded club experience can miss combinations teams will actually draft. The evidence covers draft choices, so there is no estimate of role feasibility, macro execution or match performance. Correlated teams and patch shifts limit interpretation of the intervals and tests.

## Reproduce the observed study

[The protocol](PROTOCOL.md) defines the universe, dates, filtering, thresholds, baselines and illustrative case selection. Its checksum and the source file checksums are embedded in the aggregate. The retrospective cutoff is 1 August 2026 at 00:00 UTC. The holdout ends 1 September at 00:00 UTC. The public snapshot was produced later and cannot establish when every individual record became available.

Place the release's `2026/games.csv` and `2026/all_patches/all_patches.inter` outside the repository as `games.csv` and `all.inter`. Add Riot Data Dragon's `champion.json` as `champions.json` to reproduce the display labels. The study can score numeric IDs when the labels file is absent. No account, network connection or GRID access is required once the files are local.

```sh
python3 -m metis.transfer /path/to/local/lol-draft --freeze > /tmp/metis-transfer-lock.json
python3 -m metis.transfer /path/to/local/lol-draft --manifest /tmp/metis-transfer-lock.json --timing > /tmp/metis-transfer.json
```

One command runs the same sequential passes by omitting `--freeze` and `--manifest`. Use `--full` locally to see all 1,830 candidates. The checked-in aggregate shows up to three cases per status under the predeclared ranking. The freeze file contains local cohort identifiers and pools. Keep it, raw inputs and full results outside Git. On the development machine both passes took about one second together. JSON output is deterministic and timing goes to stderr.

The aggregate adapts **LoL-Draft v2026.08** by DeusExMachina1993 under **CC BY-SA 4.0**, based on **Leaguepedia contributors** under **CC BY-SA 3.0**. MĒTIS filters the source into chronological series and computes aggregate counts and estimates. The aggregate is licensed **CC BY-SA 4.0**. [Aggregate](../metis/public/transfer.json) · [LoL-Draft release](https://github.com/DeusExMachina1993/LoL-Draft/tree/v2026.08) · [Leaguepedia](https://lol.fandom.com/wiki/League_of_Legends_Esports_Wiki) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) · [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/)

## Run a synthetic or locally annotated study

```sh
python3 -m metis.foresight --timing
```

The synthetic replay includes a caught adoption, a false alarm, a missed novel adoption, an established local pattern and a case with too few playable opportunities. Six candidate definitions, their thresholds and all synthetic inputs are generated offline by `metis.foresight.demo_inputs()`. The CLI and Python API report the same evidence categories, separate predictions from adoption observations, and expose example opportunities and counterexamples.

For a local replay, prepare three JSON files. You can start with the runnable synthetic format by replacing `/tmp` with a local scratch directory when needed.

```sh
python3 - <<'PY'
import json
from pathlib import Path
from metis.foresight import demo_inputs

for name, payload in zip(("protocol", "history", "holdout"), demo_inputs()):
    path = Path("/tmp") / f"metis-{name}.json"
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
PY
python3 -m metis.foresight freeze /tmp/metis-protocol.json /tmp/metis-history.json > /tmp/metis-frozen.json
python3 -m metis.foresight evaluate /tmp/metis-frozen.json /tmp/metis-holdout.json
```

- **Protocol** defines the UTC training start, cutoff, horizon and readout, the thresholds and the exact candidate universe. Each candidate binds a pattern, patch, roles, source region, target region, team and roster. Write an opportunity rubric before opening the holdout. Specify which information was public before the decisive commitment and how you establish pool fit, current bans, prior Fearless locks and observed execution. Use `observed` only for actual locally annotated data.
- **Historical and holdout records** are separate arrays using one predeclared focal team per series. Every series has a unique ID, source kind, UTC `started_at`, `ended_at` and `available_at`, exact patch, region, team and roster, and a `valid` flag. `available_at` must denote when every used annotation and feature was known. Any row spanning the window or unavailable at the snapshot is excluded. IDs may not overlap between files.
- **Opportunities** are keyed by registered candidate ID and contain `state`, `adopted` and a local `reference`. States are `playable`, `blocked` and `unknown`. `adopted` is true or false only when a playable choice was observed. Use `null` when playability or outcome is unknown. Missing annotations contribute to the unknown-observation count. Only playable series with observed outcomes enter the rate denominator.
- **Manifest and report** contain the locked protocol, history and forecast checksums, support and coverage diagnostics, and evaluated or unresolved outcomes. The checksums verify repeatability and detect accidental changes. A trusted external timestamp or independent custodian would be needed to certify when a specification was frozen. Preview and retain the manifest before scoring, and keep private local evidence and reports off shared storage when the data terms require it.
