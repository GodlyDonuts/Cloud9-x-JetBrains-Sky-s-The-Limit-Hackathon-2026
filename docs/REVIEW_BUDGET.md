# What three pool reviews buy at turn 12

The role-availability shortlist failed the frozen branch-cost criterion in both cohorts. It recovered 20 of the 30 finishes recoverable by full expansion in the main cohort and 15 of 26 in the external cohort. It incurred 46.1% and 47.6% of the corresponding branch cost, above the 25% ceiling. Domestic meta found more observed finishes and added fewer legal pairs in both cohorts. The evidence supports keeping automatic expansion out of the playbook.

## Observed finishes and simulated coverage

The observed label is the unordered last two picks in a historical seat. Coverage and branch cost are model-derived. A branch is a pair that can form a complete lineup with the three public picks after Fearless locks and first-phase bans. The model freezes each series on earlier completed series, infers the most recent lineup, and gives all shortlists the same budget of up to three approvals per evaluated seat and map. It treats each approval as granted. The full expansion admits every otherwise eligible player-role entry with a single team start. [Frozen protocol](REVIEW_PROTOCOL.md)

| Cohort | Pool | Observed finishes covered | Baseline misses recovered | Newly legal pairs | Mean added per eligible seat |
|---|---|---:|---:|---:|---:|
| Main | Baseline | 171 / 326 | — | — | — |
| Main | Role availability | 191 / 326 | 20 / 155 | 9,897 | 30.4 |
| Main | Domestic meta | 193 / 326 | 22 / 155 | 9,104 | 27.9 |
| Main | Recent start | 186 / 326 | 15 / 155 | 8,933 | 27.4 |
| Main | Full expansion | 201 / 326 | 30 / 155 | 21,470 | 65.9 |
| External | Baseline | 105 / 372 | — | — | — |
| External | Role availability | 120 / 372 | 15 / 267 | 7,128 | 19.2 |
| External | Domestic meta | 121 / 372 | 16 / 267 | 6,550 | 17.6 |
| External | Recent start | 121 / 372 | 16 / 267 | 6,527 | 17.5 |
| External | Full expansion | 131 / 372 | 26 / 267 | 14,986 | 40.3 |

The role-availability shortlist's share of full expansion's rescues was 66.7% in the main cohort and 57.7% in the external cohort. Whole-series bootstrap 95% intervals were 50.0–82.8% and 38.1–76.7%. Branch-cost share intervals were 44.1–48.5% and 44.3–51.2%. All 2,000 replicates were defined for both measures in both cohorts. Recent start also dominated role availability on the external cohort. Every tested shortlist exceeded the branch-cost ceiling there and in the main cohort.

| League | Series | Eligible / total seats | No opener assignment | Baseline misses | Full expansion rescues | Role availability rescues |
|---|---:|---:|---:|---:|---:|---:|
| LCK | 8 | 66 / 66 | 10 | 30 | 6 | 3 |
| LCS | 14 | 94 / 94 | 17 | 53 | 15 | 8 |
| LEC | 8 | 62 / 62 | 8 | 31 | 5 | 5 |
| LPL | 13 | 104 / 104 | 18 | 41 | 4 | 4 |
| CBLOL | 39 | 196 / 212 | 74 | 148 | 13 | 8 |
| LCP | 28 | 176 / 184 | 55 | 119 | 13 | 7 |

## What expansion misses

Twenty-four external seats lacked a recent inferred lineup. The inferred lineup differed from the observed lineup in seven main and 28 external eligible seats. The baseline returned zero pairs in 53 main and 134 external seats, falling to 53 and 131 with full expansion. An unassignable own opener accounted for 53 main and 129 external seats and blocks all shortlists.

Of the 125 main and 241 external misses still present after full expansion, 57 and 138 included a final champion with no start in any role for the inferred roster. Another diagnostic found 32 and 30 seats where a final champion had historical starts in another role, with none in its observed role. Diagnostic counts can overlap. On September 1 in the LCK, the blue opener Camille, Lee Sin and Ryze left legal role assignments, and Lulu and Yunara each had player-role history somewhere in the inferred roster. The five champions still could not occupy five distinct roles under that history. This is a concrete limitation of the gate.

The earlier LCS archive joined on all 210 game references and identities. Twenty start times disagreed at minute resolution. Five of 420 seat records disagreed on pick order, one of which changed the first-phase pick set. Earlier picks and drafts provide direct evidence of Fearless locks, subject to feed completeness. Scored maps lack an independent lock-order witness. Across the indexed history, one LCK map failed fixture grouping, two LPL maps failed the shared lock check, and three LCP maps failed draft joins. These exclusions preceded each league's evaluation start. The audit can only see the series reconstructed from the feed. Intervals account for series clustering and cannot address repeated teams, patch drift or source quality.

## Reproduce

Use Python 3.10+ and the two local pinned ChainCC snapshots listed in `metis.reserve_forecast.FILES`. The analyst command validates their hashes before scoring. The bundled JSON contains aggregates and compact examples with no snapshot extracts. A local rebuild took 1.53 seconds, and repeated runs produced identical JSON.

```sh
python3 -m unittest discover -s tests -p test_review_budget.py -v
python3 -m metis.review_budget /absolute/path/to/chaincc-snapshots > /tmp/review-budget.json
cmp /tmp/review-budget.json metis/public/review-budget.json
```

ChainCC League of Legends esports match dataset, accessed December 17, 2026. MĒTIS reconstructed series, joined observed draft and role records, and produced a model-derived audit. [Source](https://chaincc.lol/free/data) · [Methodology](https://chaincc.lol/about/methodology) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
