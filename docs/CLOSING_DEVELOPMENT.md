# Last-pick development register

The [primary study](CLOSING_PROTOCOL.md) predates these fits. All model selection here uses development leagues. No 2025 LCP or LTA South champion fields enter training, development comparison or the choice of model.

## Fit 1 · public picks and prior roles

The model is a conditional logit over the legal candidate set. It marginalizes over assignments of the four visible opponents to four different jobs, including the order in which roles have previously been saved. It can use earlier player-role starts for the last observed player in each position on that team, earlier pairings in either order, previous opponent matchups, frequent picks and expired bans. Team histories use team IDs. Player counts use case-folded source handles within role. A transfer, substitute or duplicate name can weaken these associations.

Sixty inputs. Train with an L2 penalty of 12, 2024 observations at 0.4 weight and 2025 at unit weight. Skip an unknown choice for fitting only and keep it as a miss in validation. Train on January, March, May, July and September 1 at midnight UTC, with all eligible series available by those dates. Use the most recent earlier model for each development opening. On the 1,835 admitted development games, 700 hits versus 215 from field, 165 from team, 551 from role and 490 from role with team. No 2024 map appears in these scores. The training design includes 2,658 2024 maps. The original coefficient object digest is `af6950c404546aaef86382e1e7c0852738f6f12ad1b8507b0db7c2214ea0516c`.

| 2025 | Games | Model | Field | Team | Role | Role and team |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| LCK | 553 | 209 | 62 | 43 | 156 | 143 |
| LEC | 300 | 89 | 39 | 23 | 76 | 64 |
| LPL | 796 | 334 | 90 | 83 | 263 | 239 |
| LTA North | 186 | 68 | 24 | 16 | 56 | 44 |

## One challenger

Hypothesis chosen after the above development totals. The four second-phase bans, opposing lane matchup and popularity relative to availability may contain information beyond earlier pick counts. Test a single enriched conditional logit at the same checkpoints and regularization. Require at least 19 additional pooled hits, a strict improvement in at least three of four development leagues and no loss exceeding two percentage points in any league. Otherwise keep the initial model. No further model selection on these forecasts. This comparison is for engineering selection only.
