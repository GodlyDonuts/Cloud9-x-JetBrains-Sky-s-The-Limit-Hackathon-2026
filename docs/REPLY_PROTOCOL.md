# Fourth-pick ranking replay protocol

Design fixed on 17 December 2026 from the checked-in LCS schema, series/date coverage metadata, and the application's existing catalog and two-pick completion rule. This retrospective protocol has no external registration timestamp. It is fixed before aggregate holdout results are computed. Use the checked-in public LoL-Draft adaptation under [its separate data notice](../metis/open/NOTICE.md).

## Cohort and cutoff

The prediction is the second selection seat's fourth champion, action 17, immediately after 16 public actions. Include every valid LCS series beginning from 1 June 2026 UTC through the end of the checked-in snapshot. Do not select teams, patches, series depths, rankable examples or the demo opener after seeing outcomes. Cloud9-first is a descriptive subgroup with the same rules.

Replay one series at a time. Fit on older series whose last listed game starts on a strictly earlier UTC day and at least six hours before the evaluated series starts. Update between eligible series, never within an evaluated series. In each evaluated game, the entire earlier games of that series are visible for Fearless locks and the current game contributes only its first 16 actions. Earlier in-series picks do not update preference counts. Earlier listed starts provide conservative information cutoffs rather than verified finish or publication times.

Require a stable pair of distinct clubs, a single patch, contiguous game numbers from one to at most five, strictly increasing UTC starts, and complete nonempty distinct champion labels conforming to shared Fearless locks. The archived action order has already been verified at ingestion. These checks cannot detect a missing trailing game or a real-world rule absent from the snapshot. An out-of-catalog champion is a coverage issue and does not invalidate a series.

## Supports

Report the denominator of all evaluated S4 actions. The draft-check denominator includes every eligible S4 action for which the selected champion passes the visible exclusions. Also record the fraction of observed picks inside the static catalog and still legal on this prefix. Catalog coverage is not the full league champion universe.

For the primary modeled support, use the catalog roles, at least two prior picks by the drafting club for each unshown champion, and the three visible picks on each seat. Compute every possible two-pick completion by injective role assignment. Include a candidate S4 if there exists a disjoint pair of completions for the two teams with that champion in the second seat's pair. This guarantees a legal F4/F5 and S5 witness under these role and club-experience assumptions. No macro tags, fork score or human role edits enter the comparison. Report empty menus, menu sizes and the fraction of all evaluated picks inside this support. Use the same support for every ranking method.

## Frozen ranking rules

All ties resolve by ascending champion name after the specified score tuple. All counts draw exclusively on eligible historical series. A candidate is legally eligible in a historical S4 window when absent from the prefix and absent from picks in all earlier games of that series. Do not infer and exclude availability from unobserved real rules. A club pick in any seat or slot counts once per game.

- **League S4** sorts by historical pooled S4 selections, then pooled any-slot picks.
- **Club use** sorts by historical club any-slot picks, then historical pooled S4 selections.
- **Recent league S4** sorts by recency-weighted pooled S4 selections, then pooled any-slot picks. Weights halve per 60 days, measured back from the latest available historical start.
- **Conditional S4** uses the decayed eligible S4 windows and the prior described below. It uses no wins and no hidden draft actions from the evaluated game.
- **Context-free S4** removes the prefix weighting below and otherwise uses the same formula. This is an ablation.

For Conditional S4, each historical legal window receives the 60-day recency weight, multiplied by a prefix weight. Prefix weight is 1 plus the number of exact shared picks with the current second seat divided by three, plus the number of exact shared picks with the current first seat divided by three, plus 0.25 if both games are game one or both later games, plus 0.5 if the candidate can occupy a shared second-seat role under catalog assignments of the three visible second-seat picks and candidate in both drafts. The final term is zero if the assignments have no common candidate role. Current coach-edited pools only determine which candidates are sent to the ranking model and do not alter this catalog evidence factor.

The league S4 rate is (0.25 + weighted S4 selections by other teams) divided by (25 + weighted legal opportunities by other teams). The club experience multiplier is the square root of (2 + club decayed any-slot picks) divided by (2 + club decayed games × expected other-team use). Other-team use is (1 + other teams' decayed any-slot picks) divided by (20 + other teams' decayed games). The conditional score is (club weighted S4 selections + 24 × league S4 rate × club experience multiplier) divided by (club weighted legal opportunities + 24). Treat the score as a ranking index, not a probability. Show raw legal-opportunity and selection counts alongside it. Rank each candidate's positive and negative examples by exact shared picks, then game-depth match, then recency. An alternative legally available historical champion selection is a counterexample to the candidate being automatic. The window may lack playable roles, roster or matchup evidence important to the coach.

## Scoring and success

The primary metric is game-weighted mean reciprocal rank within the common modeled support, with top-one and top-three counts as secondary metrics. Count out-of-support picks as zero for a separate end-to-end summary. Report all groups, point estimates, sample sizes, and series-clustered intervals for coverage and paired MRR gaps vs baselines. Use 4,000 percentile bootstrap samples, sampling whole holdout series with replacement, fixed random seed 20261217. Retain every game in each sampled series, with its original prior-only ranking. These are conditional replay intervals across the observed series and omit uncertainty due to patch, team and archive evolution.

For the ranking to earn a predictive claim, the modeled menu must cover at least 70% of all picks, at least 20 independent series must contain a supported game, and the paired 95% bootstrap lower bound for within-support MRR must exceed zero against all three simple baselines. If any gate fails, present the ranking as a coaching cue for exploring candidate replies with observed examples. Compare the context-free ablation descriptively to diagnose whether the visible-prefix terms help. Do not replace the method or cutoff based on holdout scores.
