# The fourth player

**Use this as a replay drill.** The formation model failed its test. A team leading near the pit was trailing a minute later in 31 of 104 fully observed Worlds situations with a strict initial lead. Of 81 initial ties, 59 ended with different headcounts, including 11 with only one side at four or more. A coach can pause before the reveal, name a cue that would justify moving the fourth player and put a time limit on the call. None of these counts establish what a player could see.

## What was measured

[Protocol frozen before fitting](MOVEMENT_PROTOCOL.md) · [Source and data card](https://github.com/ZhengGao-30/lol-setups/tree/b782a79e2f34342c0f1722f6bb7990790201aa69/data) · [Associated paper](https://arxiv.org/abs/2610.33626)

The target is **at least four positions within 3,000 straight-line units at the next minute tick**. First dragons are excluded. A circle includes approaches, crosses walls and says nothing about paths, what was in vision or whether a teammate could help. The exact target tick is tied to the estimated spawn schedule. It may fall just before spawn or after an objective was taken. For 64 of 321 complete Worlds cues the readout is at or after the recorded kill. Twenty lack a kill time. The source constructs later spawns from previous kills and censors spawns beyond game end. This is a retrospective observer test.

Of 45,778 V5 anchor rows, six were outside the two-second minute tolerance. Six otherwise aligned minutes repeated a coordinate across different participants and were excluded under the uniqueness rule. There were 4,814 usable minute frames including 3,643 with ten players. Only the released `pin` state is used for both predictors and targets. Source selection depends on broadcast alignment, coverage and estimated alive status. Three finite anchor points had a negative-infinite detector logit in the release. The protocol checks map position and frame consistency, and never uses the logit. Dropping the affected minutes in a separate implementation left the decision unchanged. Published role ordering could not be revalidated without the raw timeline. Detector identity error is a separate concern from the anchors.

| Event | Maps | Series with labels | Eligible spawns | Complete cue | Ten at both ticks | Resolved teams | Four or more | Unresolved |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| MSI, fit | 80 | 19 | 486 | 318 | 196 | 579 | 89 | 57 |
| Worlds, evaluation | 84 | 41 | 511 | 321 | 185 | 562 | 94 | 80 |

Both identifiers, teams, sides, non-overlapping series and chronology matched. One Worlds map had no usable cue. Its 511 eligible spawns included 314 dragons, 84 Heralds and 113 Barons. The complete-cue counts were 203, 57 and 61. Seventeen MSI and ten Worlds rows reuse a cue minute at another objective. A complete-cue team’s later label is known whenever every possible arrangement of its missing positions gives the same answer. Of 110 resolved Worlds labels with one or more own positions missing, 11 were positive. Of 452 with all five, 83 were positive. Some disparity follows mechanically from the rule. Estimated alive status, pauses and broadcast coverage also select the sample.

## Event holdout

Lower Brier loss is better. MSI supplies the parameters. Test-series means receive equal weight. The gain column subtracts formation loss from each comparator's loss. Intervals use 4,000 common draws of whole series sorted by MatchId. They do not account for club overlap.

| Model | Equal series | Pooled rows | Gain from formation | 95% bootstrap interval |
|---|---:|---:|---:|---:|
| Base | .141112 | .139437 | +.007019 | −.007245 to +.019429 |
| Clock | .131484 | .130148 | −.002608 | −.008097 to +.003012 |
| Count | .129793 | .128888 | −.004300 | −.009082 to +.000007 |
| Distance | .132602 | .130615 | −.001491 | −.004725 to +.001479 |
| Formation | .134093 | .131244 | — | — |

The minimum required gain over each of base, clock and count was .005 with a positive lower endpoint against count. All three robustness checks also needed a positive count gain. The gain against count at 2,500 units was −.005590, at 3,500 it was −.001161, and with ten anchors required at both ends it was +.000798. Assigning every unresolved test outcome zero and then one gave −.002797 and −.002384. Doing the same to both training and evaluation and refitting gave −.001853 and +.001311. A separate BFGS implementation agreed with all primary losses to eight decimals. This result can arise from event shift, noise, sample size or ineffective features. It does not demonstrate that formation is irrelevant.

| At cue | Later four / resolved | Later uncertain |
|---|---:|---:|
| 0 | 32 / 269 | 46 |
| 1 | 25 / 157 | 13 |
| 2 | 15 / 69 | 6 |
| 3 | 14 / 42 | 8 |
| 4–5 | 8 / 25 | 7 |

Calibration uses pooled team rows. Entries give mean model estimate, then observed positives / rows. Empty bins have no estimate.

| Model | [0,.25) | [.25,.50) | [.50,.75) | [.75,1] |
|---|---|---|---|---|
| Base | .155 · 94/562 | — | — | — |
| Clock | .122 · 69/464 | .306 · 25/98 | — | — |
| Count | .119 · 64/467 | .318 · 30/93 | .540 · 0/2 | — |
| Distance | .117 · 68/474 | .331 · 25/84 | .541 · 1/4 | — |
| Formation | .112 · 64/459 | .330 · 28/97 | .537 · 2/6 | — |

## Replay interpretation

The [new opening example](ORDER.md) and the **Start with a tie** case were selected after scoring. For the tie case, use the following rule. Select the earliest tied upper-pit cue with at least one body on either side, exactly a minute to spawn and a complete split outcome stable at all three radii. This selects [Fnatic vs Movistar KOI, game 2](https://www.youtube.com/watch?v=tUKZ1P5mt2E&t=1834s). At 24:00, one per side was within the circle. At 25:00 it was five to zero. This is a teaching contrast. The filter uses the answer. It carries no prospective credit.

At consecutive fifth dragons in games two and three of the Worlds play-in series between Invictus Gaming and T1 both sides had zero at the cue. With sides swapped, Invictus reached four at both readouts while T1 had zero and two. Both games come from the same series. The examples were found after inspecting the data. No causal claim or team fingerprint follows. Re-run with other examples, change the radius and look for the opposite outcome before teaching a cue.

The intermediate points come only from the release’s `det` state. Choose a shared frame nearest each two-second tick within 0.26 seconds, preferring the earlier frame in a tie. Leave held, interpolated, dead, absent or invalid points blank. There are 63,736 plotted estimates out of 93,090 possible slots. The authors report about 7% gross detection identity errors. Their tracker can incorporate later information. These estimates give replay context only and cannot establish traversability, deaths, ability use, exact paths or reactions. Broadcast links use the published segment offsets, five-second source pre-roll and a twelve-second lead. They may be early or affected by cut points and availability. Check the HUD clock. No video is bundled.

## Rebuild

A judge needs only Python to run the bundled data. Regeneration is optional. Use a scratch directory outside this checkout. Read [the data license](https://github.com/ZhengGao-30/lol-setups/blob/b782a79e2f34342c0f1722f6bb7990790201aa69/data/LICENSE) and [project notices](../metis/open/NOTICE.md) first.

```sh
python3 -m venv /tmp/metis-movement-env
. /tmp/metis-movement-env/bin/activate
python -m pip install pyarrow==23.0.0
python tools/movement.py /tmp/metis-movement --fetch --check
METIS_MOVEMENT_SNAPSHOTS=/tmp/metis-movement python -m unittest discover -s tests -p test_movement.py
```

Omit `--fetch` to stay offline after the download. Omit `--check` to regenerate after every source hash has passed. This downloads only the eight public files named in `metis/movement.py`, with no videos. The included adaptation is `metis/public/movement.json`. See the [field model build](ART.md) to render the terrain from navigation cells and building positions in a separate Python environment. Shading suggests relief over gaps in the base-terrain sample. The river and relief are illustrative. No rendering features enter the regressions.

The data and map adaptations are CC BY-SA 4.0. © 2026 Zheng Gao, Zhenyu Liu, Yifan Yang and Xiaoyu Li, with Leaguepedia contributors' manifests under CC BY-SA 3.0. Riot Games owns the underlying game data. No endorsement. Noncommercial use requested.
