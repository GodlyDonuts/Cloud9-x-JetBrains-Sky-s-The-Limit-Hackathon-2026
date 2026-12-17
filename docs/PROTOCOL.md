# Regional draft-pattern transfer protocol

Design fixed on 17 December 2026 using the LoL-Draft schema and tournament/date/patch coverage metadata, before inspecting champion-pair frequencies or running the holdout. This is a retrospective replay of public records from a later snapshot. It has no external registration timestamp and makes no claim about when each individual draft became available on Leaguepedia.

## Cohorts and dates

Use LoL-Draft release `v2026.08`, season year 2026, primary tier only. Exact tournament slugs are:

| League | Included events |
| --- | --- |
| LCS | `LCS/2026_Season/Lock-In`, `LCS/2026_Season/Spring_Season`, `LCS/2026_Season/Summer_Season` |
| LCK | `LCK/2026_Season/Cup`, `LCK/2026_Season/Rounds_1-2`, `LCK/2026_Season/Rounds_3-4` |
| LPL | `LPL/2026_Season/Split_1`, `LPL/2026_Season/Split_2`, `LPL/2026_Season/Split_3` |

The cutoff is **1 August 2026 at 00:00 UTC** and the 31-day horizon ends **1 September 2026 at 00:00 UTC**. A pre-cutoff series starts on or after 1 January 2026 and its last listed game starts at least six hours before the cutoff. A holdout series starts at or after cutoff and its last listed game starts at least six hours before the horizon ends. The conservative buffer covers game duration and boundary ambiguity without inventing an actual finish timestamp. Include only series with a single tournament, patch and pair of teams, nonblank IDs and timestamps, and continuous game numbering starting at one. The source may omit games with incomplete drafts, including a trailing game, so contiguity cannot certify that all played games are present. Reject a series when its listed first game lacks a valid complete action sequence. Outcomes, draft actions and wins from subsequent maps play no role.

Use only the LCS holdout to score adoption. LCK and LPL are pooled as the source; count each qualifying series once. The source signal uses series starting on or after 22 July, the start of the source summer window. The LCS history comparison uses series starting on or after 1 April, the start of the spring window. January through cutoff game-one picks provide prior club-use evidence. Preserve official patch labels and report source and target patch mix and holdout counts per patch. The primary analysis spans successive patches. Same-patch target evidence, where available, can show whether an aggregate travels with the patch; it cannot compensate for patches with zero overlap. There is no model adjustment from a holdout patch or roster.

## Opportunity and outcome

The pattern is an **unordered pair of distinct champions locked in the second-drafting side's first two pick slots**, immediately after six opening bans and the opposing first pick. Use the recorded first side, which can be blue or red. Verify the 20-slot (\texttt{td20\_10.1}\) sequence, actor, action, candidate identity and legality. A pass on a ban slot is allowed with champion ID zero. Keep game one only so previous-game Fearless restrictions cannot enter the at-risk set. Validate the full sequence for feed quality. Use only the first seven actions to determine availability at the decision and the next two to read adoption.

A **legal draft opportunity** requires both champions to remain after the public bans and first pick. The primary **playability proxy** additionally requires earlier observed game-one picks of each champion by the same organization, on either draft side and in any slot. For pre-cutoff series use only prior valid series whose latest start plus the six-hour buffer is at or before the current start. For holdout opportunities the club pools are frozen at cutoff. This proxy demonstrates individual club experience and simultaneous draft availability. Player, roster, role, champion proficiency, joint composition quality and actual macro play cannot be resolved from this release. Report legality-only holdout scoring as a sensitivity analysis. Show observed pairs outside the registered universe and observed in-universe picks outside the primary opportunity rubric separately.

At cutoff, take every unordered pair among champions previously picked in at least two distinct LCS organizations. Use all pairs including those absent in source or prior target draft results. Do not expand the universe in the holdout. No manual candidate selection or patch-specific champion exclusions.

## Forecast and scoring

For each candidate, compute the distinct-series adoption count divided by qualified opportunities. The **regional transfer** rule raises an alert if the recent source has at least 8 qualified opportunities, at least 2 adoptions and a rate of at least 10%, and LCS history has at least 5 qualified opportunities with a rate at or below 10%. An unsupported signal yields no alert and remains visible in the counts. Freeze all alert labels and champion pools before reading holdout actions. Compare with **target history** using at least 5 historical opportunities, 2 adoptions and a rate of at least 10%; **source only** uses the source condition without the LCS history condition; **never adopts** sends no alerts. The same frozen predictions are compared on both holdout opportunity definitions.

A candidate is evaluable on the holdout with at least 6 qualified opportunities. Adoption requires at least 2 distinct holdout series and a rate of at least 10%. Too little opportunity is unresolved. Report confusion counts and exact numerators and denominators alongside 95% Wilson rate intervals. An auxiliary one-sided binomial test against the 10% rate adjusts for the entire candidate universe with Holm's procedure at 5%; unresolved hypotheses enter with p = 1. Dependence across series, teams, patches and candidates constrains binomial interpretation. The outcome concerns adoption by a cohort. The design cannot establish causal transfer, playability in a specific roster or improved match performance.

Show all candidate counts in the evaluation. For an aggregate fixture show at most three candidates each for `hit`, `false_alarm`, `miss`, `correct_rejection`, and `unresolved`. Within each class prioritize alerted candidates, then descending source adoptions, descending holdout adoptions and finally ascending numeric champion IDs. Publish summary counts and rate intervals only, excluding game identifiers and raw draft actions.
