# Historical role-transfer protocol

Frozen on 17 December 2026 before inspecting 2025 champion picks, bans, role combinations or outcomes. Design used the ChainCC licence, CSV headers and non-champion metadata for the calendar and series structure. No external custodian certified the freeze time. This is a historical replay of a later public snapshot.

## Decision and cohort

A regional scouting analyst can queue at most three champion-role checks per league before the next block of domestic series. Check an alternate role for a champion already familiar in the target league. A hit means the alternate role later recurred in domestic game-one drafts. The coach still needs to establish assignment, legal draft timing, player readiness and a different map plan before investing a scrim. A new role pick alone does not establish deception, efficacy or causation.

Use only the 2025 player and team files from [ChainCC's open dataset](https://chaincc.lol/free/data), released under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Source leagues are Korea's LCK and China's LPL, pooled. Score North America's LTA N and Europe's LEC separately. Exclude LTA cross-conference play, promotion, international play, academy and other competitions. League eligibility is the exact source label, without reassigning players by nationality or inferring transfers.

Dates are interpreted as UTC. Use three disjoint 45-day holdouts. Starts are inclusive and ends exclusive.

| Block | Cutoff | Holdout ends |
| --- | --- | --- |
| Spring | 15 April 2025 | 30 May 2025 |
| Early summer | 30 May 2025 | 14 July 2025 |
| Late summer | 25 July 2025 | 8 September 2025 |

The eligible history for each cutoff begins 1 January 2025. Recency features use the 56 days immediately before each cutoff. Require the entire observed series to fit inside the corresponding interval, with six hours from the last recorded start to its end boundary. The six-hour allowance avoids plausible game-completion ambiguity. It does not establish the actual date each public record became available. Earlier holdout records can enter later blocks' history. Nothing is tuned on them.

## Series, novelty and availability

Team rows supply game number, match context, two teams, picks and bans. Join player rows on game ID and side. Validate ten unique champion picks, five assigned player roles per side, nonempty player names and consistent team names, date, patch and league. Team picks must match player champion sets. Reject malformed drafts, including a recorded ban on a picked champion or a duplicate nonblank ban. Blank ban slots are permitted and mean no recorded champion. Result and performance columns are unused.

The export's match-group fields are empty in these leagues. Cluster whole series using league and unordered team names and a maximum six-hour gap between consecutive game starts. Keep groups with a single split, patch and stable team IDs, a strict sequence of game numbers from 1 through the last listed game, and no more than eight hours between first and last starts. A malformed game invalidates its entire identifiable group. Unidentifiable fixture metadata prevents trustworthy grouping and should fail the run. No reported game number can prove the last map was captured. Game one serves as the unit of exposure and readout so series Fearless locks cannot affect eligibility. Later maps help rule out prior experience, but never score a hit.

At cutoff, enumerate every champion with a dominant role in the target league's valid game-one drafts. The anchor role must have game-one picks in at least five distinct series, cover at least two organizations, and account for at least 80% of the champion's target game-one appearances. For each anchor, register the other roles with zero target occurrences in any recorded map of any eligible prior series. Keep this universe fixed through the holdout. Novelty means new to the recorded domestic history within this season. It cannot exclude prior scrims, international play or picks in earlier years.

A calendar opportunity is a valid game-one draft where neither side recorded a ban on the champion. The denominator is the number of such series in the league, not the number of teams or pick slots. Require six prior target opportunities before any method can nominate a champion-role. Presence in a later pick by either side counts once. This coarse proxy uses full-game ban records, without conditioning on actual turn, side, lineup, permission to blind pick or how many later Fearless games remained. The pool is regional. Preserve series and organization counts and report how many later appearances used a same-organization, role-assigned five-player lineup seen in that league before cutoff.

## Frozen forecasts

Every method can use two facts about a candidate before ranking. It must have the required target calendar opportunities and at least one observed first-map source use in the exact alternate role during eligible 2025 history. Report the full universe, the size of this historically supported subset and the method that adds the recency gate. Every method nominates at most three candidates, at most one role per champion per block and target league. Ties ultimately sort by ascending case-folded champion and alternate role names.

- **Recent regional role** requires at least two source game-one series in the exact alternate role during the trailing 56 days. Rank by decreasing recent exact-role series, decreasing recent exact-role organizations, then decreasing season exact-role series.
- **Season regional role** uses cumulative season exact-role series, decreasing, then cumulative season exact-role organizations, decreasing. It can queue older source evidence.
- **Local draft priority** ranks by decreasing target game-one champion presence, either picked or banned, within the trailing 56 days. Break ties by decreasing season source series in the exact alternate role, then decreasing season source organizations in that role. It queues familiar and contested champions that have been shown in the alternate role at least once outside the target league.
- **No checks** leaves all slots open. Report it as a workload reference.

Freeze candidate sets, scores, patch counts and ranked lists from prior rows before loading holdout champion columns for scoring that cutoff. The offline reproducer also records per-cutoff manifest checksums. No future patch names, teams or rosters influence the nomination.

## Readout and evidence rubric

The single primary measure is the number of qualifying hits within the three-check budget, summed across both leagues and all three holdouts. A candidate is evaluable after at least six unbanned target game-one series. A hit requires two or more distinct holdout series adopting the same new role. One appearance remains visible as a non-hit. Empty slots and unresolved nominations earn zero hits. Compare recent regional role against the larger total from the two active baselines. A signal earns a follow-up study only if it leads the best baseline by at least two hits overall and outscores both active baselines in at least two of the three calendar blocks. This intentionally avoids claiming an advantage from one overlapping meta moment. All other outcomes fail the promotion rule.

Report selected, unresolved, hits, false alarms, misses and correct rejections, plus reachable and out-of-universe adoption counts. A miss is an evaluable recurring adoption within the registered universe that the method did not queue. Out-of-universe recurring-role coverage is defined separately as a role absent from observed local history and seen at least twice in the holdout, for a champion with any prior local play. It includes champions without a qualifying anchor. Report evaluation by block and league, unbanned denominators, and source and target first-map patch distributions. For nominations and displayed cases distinguish patch matching to any candidate-specific recent source occurrence, including how many target opportunities and picks shared that patch. The primary score spans patches. Exact-patch matches are descriptive and never retune nominations or promotion. Report Wilson 95% intervals for individual descriptive pick rates and a paired leave-one-calendar-block-out range of primary hit deltas versus the best remaining baseline. Three blocks, repeated teams and correlated patches or champions do not justify an independent-trials test. There is no claim about unseen games.

For the compact fixture, retain all queued candidates with prediction ranks, aggregate evidence and readouts. Add up to two other examples in each recent regional status, namely hit, false alarm, miss, correct rejection and unresolved. Within status rank by decreasing recent exact-role source series, decreasing holdout exact-role series, then by cutoff, target, case-folded champion and alternate role. The omission of other cases is only a display choice. Report all counts. In prose lead with the highest ranked recent regional hit, or the highest ranked miss if no hit. Pair it with the highest ranked false alarm when available. If a category is empty, say so. In the exhibit use aggregate counts and dates without any match identifiers or raw drafts.
