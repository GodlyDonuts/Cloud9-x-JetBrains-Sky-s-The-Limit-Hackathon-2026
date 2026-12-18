# Two clocks for one scouting decision

Registered December 17, 2026 Eastern. The LCS example and [earlier two-league comparison](CLOSING.md) have been scored. They motivate this test. The 2026 NACL and LCK Challengers League inventories were chosen from schedule metadata, competition rules, coverage, usable team IDs and separation from previous fitting and assessment cohorts. The draft labels have not been used to design these comparisons. All matches are historical. This is an internal registration recorded in Git.

## Decisions and population

**Before the series.** Can a scout identify a new pairing of familiar champions before either team bans anything? For each of the two clubs, name up to two unordered champion pairs that the club has yet to show together in its tracked domestic season. Each constituent must have at least two prior picks by that club in the same calendar-year competition. Score one hit if the club fields either exact pair on the same team in any one game of this fixture. Position, order, winner, side and opponent response do not matter to this endpoint. Two distinct champions somewhere in the same series do not count unless they appeared together on the same five in one game.

**During the draft.** Independently replicate the [turn-17 comparison](CLOSING_PROTOCOL.md). Predict either of two names at turn 20 from the first 17 actions. A name taken at 18 or 19 goes to waste. No replacement. Do not use the pair model in this exercise or the closing model to choose pairs.

Every playable map at the main 2026 Spring and Summer NACL stages, including playoffs and last chance qualifiers, and all five 2026 LCK CL phases enter the inventory. Exclude NACL promotion as a separate competition. Use the [schedule cross-check](CHALLENGE_CALENDAR.md) with inventory object SHA-256 `3741758cb473930578dc2c4edbd303beb29e3da9b6db4e151cc1087075d5caec`. Halt on a mismatch. We expect all 279 series, 558 club forecasts and 745 draft forecasts. Game two onward contributes 466 drafts. Both teams used for the first question count once per series even if neither can form an eligible pair.

| League | Series | Club forecasts | Drafts | Later drafts | Red drafted first |
|---|---:|---:|---:|---:|---:|
| LCK CL | 183 | 366 | 491 | 308 | 293 |
| NACL | 96 | 192 | 254 | 158 | 121 |

The first question measures first observed domestic use this year in this competition under the public team identifier. It cannot establish a new invention, prior scrim use, learning from another region, a stable roster or novelty across previous seasons. Record exact source evidence for any illustration. No claims about draft quality or match outcomes.

## Cutoffs

- A series uses the earlier of its scheduled UTC start and first map timestamp. Use only whole earlier series whose final source map timestamp plus six hours clears that boundary. Reconcile the full inventory first. Team IDs, league, scheduled opponents and listed format may be known in advance. Do not give the pair model either side’s first selection, current patch from a game row, actual series length, player names from the target, bans, picks, winner, target game identifiers or any other target action. No future roster joins.
- Use the same 2024–25 primary **development** records as the previous closing study. The observed 2026 external history is the [fixed six-league projection](CLOSING_LCS.md) through August 31, 2026, with its existing filters. Use the uncompressed public records so that team IDs and player identities match. The two held-out leagues can contribute eligible earlier 2026 series as history within the evaluation. Never update fitted weights on either. Keep the same short windows if the external projection stops before the end of the test. A stale observation becomes ineligible for the short window as usual.
- The pair history tracks public picks by league and club independently of role joins. Validate every team assignment and all ten picks. A missing team ID or unmatched schedule halts the run. If picks are missing, duplicated or inconsistent with earlier series locks, score that fixture’s two pair calls as misses regardless of the submitted lists. Suppress later pair forecasts for affected teams if an incomplete earlier fixture prevents certifying non-use. Do not discard a club or series from the denominator. A missing ban alone does not erase evidence of a pair actually played.
- For the turn-17 question use `first_pick` at each map, regardless of color. Carry forward all earlier shared pick exclusions and track expired bans by team. Invalid selection order, any omitted, duplicated or contradictory action or a ban or pick using a Fearless-locked name quarantines the full series for the closing comparison. Exclude quarantined fixtures from detailed draft-model history. Every quarantined map costs every rule a miss. Incomplete player assignments remove those role observations only. Report counts. Do not give the closing ranker any target roles or labels.
- Preserve the three-step order of analysis. Select and fit on development data only. Issue all suggestions, save the normalized digest and commit before invoking a separate outcome join. Publish all failures alongside successes. Any amendment after looking at the test results must be identified as exploratory.

## Methods fixed now

Use the unmodified September 1, 2025 closing weights, candidate construction and the four original controls. Only the public prior-pick pool determines eligibility, minus visible unavailable names. Do not recalculate weights or refill the list after seeing the first team's pair. Report exact individual ranks at the reveal for diagnostics only.

For the series question, rank the full eligible set with a learned ranker fitted on earlier domestic seasons. Development may compare variants using 2025 LCK, LPL, LEC and LTA North, with the 2024 history available. No 2026 records for fitting or model choice. Record the architecture, selected feature list, regularization, validation results, code and coefficients in a second lock **before** generating any 2026 Challengers ranking. Fixed alphabetical tie break by sorted pair. All methods select the top two distinct eligible pairs, even if the two share a champion. All see the same pool and same evidence cutoff.

The four pair comparators are fixed before development. Let `H` be the product over the two champions of the club's number of picks this season plus four times its picks in the last 42 days this season. Let `F` be games with the pair on one five in the preceding 42 days across the whole loaded field. Let `L` count the subset in the target league. Let `A` count that field subset outside the target league, so `A = F − L`. Use inclusive lower bounds and the embargo above. Rank lexicographically by the following tuples from largest to smallest, then by ascending names.

1. Club frequency `(H, F, L)`.
2. Local pair `(L, F, H)`.
3. Other leagues `(A, H, L)`.
4. Combined `(H × (F + 1), L, H)`.

## Tests and stop

For each exercise calculate paired gains per eligible unit, counting blanks and quarantines in every denominator. Compare each fitted model against all four of its controls. Resample entire series independently within league, retaining both club opportunities and all maps from each sampled fixture. Preserve the observed number of series per league. Use 40,000 replicates from Python 3.11 `random.Random(172023)`, drawing single indices by `randrange`, LCK CL then NACL, series ordered by cutoff then schedule reference. Share each draw over both tasks and recompute each pooled map- or club-weighted difference. Use the 250th smallest value, counting from one, as the one-sided lower bound with a Bonferroni family level of 5% across eight comparisons.

- **Series call qualifies** only with a pooled lead of at least two percentage points over every comparator, positive leads in each league and strictly positive lower bounds against all four. Report how many club opportunities were uncallable, false suggestions per spot and the number of teams that supply an improvement.
- **Closing call replicates** only with a pooled lead of at least five percentage points against each comparator, positive gains in both leagues and on the pooled game-two-onward subset, and strictly positive lower bounds against all four. This repeats the decision rule with a stricter interval. A positive difference can still fail this test.
- Neither result can compensate for the other. Report leave-one-team-out differences and caution about shared organizations, patches and competition cycles. Never use the better league alone to claim success.

## Diagnostics with no power to rescue a failed result

1. For each series call report the number of proposed pairs also observed on at least two different teams in foreign leagues in the previous 56 days and how many materialized. For a positive illustration take the earliest held-out case by cutoff, schedule ID and team ID that only the fitted method caught. For a negative illustration choose the first case the best comparator caught and the learned method missed. Show blanks explicitly. Do not restrict the analysis based on what examples are available.
2. For the closing model, freeze three ordered names as a separate diagnostic. If either of the first two is taken at turns 18–19 and the third is still available, record how often it would cover the actual final pick. Give the strongest registered baseline the same extra slot. Count that third name as an extra preparation cost even when unused. This study is prompted by the known Liquid Shen miss. The diagnostic may add hits mechanically, uses an extra option and must stay separate from the main two-name grade.
3. Audit map-side dependence by reporting blue-first and red-first groups, along with the two league counts and the number of earlier series that entered historical observation. Check that reversing hidden actions cannot change the opening or the pre-series ranking inputs. No inferences on subgroups or role transfers from this exercise.
