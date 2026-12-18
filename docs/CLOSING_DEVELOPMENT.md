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

## Challenger result and lock

The additional 24 inputs improved the penalized training objective at every checkpoint but **lost nine development hits**. They reached 204 LCK, 83 LEC, 337 LPL and 67 LTA North, 691 in total. Only the LPL improved. No survivor analysis or choice of features after this run. Retain fit 1. Challenger coefficient object digest `4c19e25c7e17b22f35879045a01e0455d1423b3aae6380b89d529323731fe2d5`.

The production path in standard Python matched all 1,835 sets of suggestions from the training stack. The independent auditor rederived each turn-17 record and checked candidate legality, six-hour cutoffs and every comparator. All four comparators matched at every opening. The model remains an ordinal ranking. No output is an estimated probability of winning a game.

### Reproduce on a development machine

Use the [five pinned input files](CLOSING_CALENDAR.md) in a separate working directory. Only fitting needs NumPy 2.3.5 and SciPy 1.17.0, as tested on Python 3.11. Floating point optimizers and BLAS libraries can produce small differences. All historical forecasts use [the frozen six-decimal coefficients](../metis/open/closing-weights.json) directly. The control calculation uses exact integer comparisons.

```sh
python3 -m tools.fit_closing /tmp/metis-calendar /tmp/metis-development
python3 -m tools.fit_closing /tmp/metis-calendar /tmp/metis-challenger --challenger
python3 -m tools.audit_closing /tmp/metis-calendar --cohort development --predictions /tmp/metis-development/dev.json --stride 1
METIS_CLOSING_SNAPSHOTS=/tmp/metis-calendar python3 -m unittest discover -s tests -p 'test*closing*.py'
```

Protocol file SHA-256 · `2bd9d546afcbdd5060e8de492a1294729fce1587482df4d4a638404df02fc849`. Actual weight file SHA-256 · `deb4c57e0a610e00a1c949c68835bd9f2ae14e707956ab07a9367c95a05af647`. For JSON objects the separate object hashes use the UTF-8 encoding with sorted keys, Unicode characters preserved, no spaces or trailing newline.

### Scoring boundary

This log and the selected model are frozen before any [primary league](CLOSING_PROTOCOL.md) ranking invocation. Use `python3 -m metis.closing_trial /tmp/metis-calendar /tmp/proposals.json --forecast` to generate a private forecast ledger. Check the open predictions first. Record the forecast object digest separately before passing it with `--expected` to the reveal command. The two leagues are scored as a single registered analysis. Git timestamps and this separation document a retrospective process. They cannot establish a prospective blind test independently of the analyst.
