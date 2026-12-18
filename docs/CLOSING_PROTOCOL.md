# Two names before the last three picks

Retrospective test registered December 17, 2026 Eastern. The June Cloud9 example motivated the question. Its observed finish, Morgan’s prior teams, the 2026 LCS, 2025 LCK and LPL examples and prior work on Worlds are development material. The [target fixture audit](CLOSING_CALENDAR.md) used calendar and team metadata only. No 2025 LCP or LTA South draft labels were examined to choose these criteria. The cohorts were selected for accessible ordered drafts, multi-game coverage and separation from prior studies. A separate lock will pin the fitted code, features and development results before any target forecast run.

## Decision

The opponent has just locked its fourth champion. Before we select our final two, name up to two different opponents' last picks worth rehearsing. Hit if either name equals the actual champion selected on turn 20. Each draft contributes at most one hit. Leave an unavailable slot blank. Suggestions taken by our side at 18 or 19 are misses for those names. Never refill after observing those picks. Evaluate the observed path only. Choice quality, novelty to the coach, safety against other replies and match results are separate questions.

## Windows

- Use only the pinned ChainCC tables and the separately checked public schedule. No current game results, events, final roster, player-to-role mapping, match end times or future series length enter an opening. Neither elapsed time to the next recorded game nor its existence enters it.
- The primary test includes **all 435 maps** of the 161 complete multi-game LCP and LTA South fixtures in the 2025 inventory. Report the **274** game-two-or-later subset and each league separately. Thirty single games can inform later history. One LCP fixture with a missing first map is outside the population. Report effective counts and a second conservative rate over all 438 scheduled multi-game maps with missing forecasts counted as zero.
- Group by the verified fixture. Only on the data-quality path, quarantine the full fixture on any empty, repeated or conflicting draft action, previous Fearless lock conflict, seat disagreement or broken game sequence. Report quarantines and charge every affected test map a miss for all methods. Never select maps where the true champion was in the candidate set. Missing player joins cannot remove a prediction target. Withhold incomplete role observations from history.
- History for every game in the same series freezes at the earlier of the scheduled start and first source map timestamp. Source timestamps determine the cutoff in development. A previous series enters only six hours after its final map timestamp. Earlier games in the current series may contribute both sides' expiring bans and the shared unavailable picks. No same-series player-role labels. All controls use the same information boundary.
- In 2024, start with LCK, LPL, LEC, LCS, PCS, VCS, CBLOL, MSI and Worlds. Reconstruct these as ordinary drafts with no previous-pick locks. Use LCK, LPL, LEC and LTA North in 2025 for development. Treat only those leagues and 2024 as fitting data. Fit at prespecified calendar checkpoints with the six-hour embargo. During target evaluation, feature counts can update from earlier eligible target series. Do not use target labels to tune or refit weights. Use the same fitted model in both test leagues.
- Candidate set is every champion from a previously eligible pick, excluding this series' locked picks and the 17 current draft actions. With no previous pick for an eventual choice, still score that draft. This is an observable-pool approximation. Tournament disables and availability of a new champion before first appearance may differ. Resolve all ranking ties by ascending source champion name. Preserve the actual four selections in each exported audit only after ranking.

## Baselines

All baselines return the top two under their score, from exactly the same candidates. Fallback comparisons use season history and earlier seasons only. No baseline gets the true missing role.

1. **Field.** Count all picks in the preceding 42 days. Break ties by total eligible picks across history, then by name.
2. **Team.** Count this team's earlier picks in the current year, then its picks in the past 42 days, then use the field rule.
3. **Role.** For each of the opponent’s four champions estimate role probabilities from earlier picks. Use the last 42 days plus one tenth of the older counts with a half-count in each role. Sum products over the 120 injective assignments. Take the role with the greatest unassigned mass, breaking ties by alphabetical source role. Rank by field picks in that role over 42 days, then the field rule.
4. **Role and team.** Infer the missing role as above. Rank by this team's earlier picks in that role in the current year, then the role rule. This is the most informed hand rule. Report all four, including whichever finishes strongest.

## Primary test and decisions

Use the top-two hit-rate difference on the paired maps. The learned shortlist qualifies for further prospective testing **only if all of the following hold**.

- It gains at least five absolute percentage points on each comparator across the primary maps.
- Its improvement over each comparator is positive separately in each test league and on the pooled later-map subset.
- Each of four one-sided simultaneous lower bounds is strictly positive. Resample complete series with replacement within league, preserving their sizes and the original number of sampled series per league. Use 20,000 draws with Python `random.Random(17702025)`. Sort series by opening UTC and first map ID in LCP then LTA South. Each replicate recomputes the pooled map-weighted difference. Use sorted value 250 of 20,000, counting from one, for a Bonferroni family level of 5%. The procedure addresses paired maps within series. Teams and patches recur across series. Report the least favorable leave-one-opponent-out difference as a dependence warning.

Report top-one, lost suggestions at turns 18–19, misses with no historical candidate and league-by-game counts descriptively. Also mark whether the eventual fourth and fifth champions had previous co-starts on this team that year, and whether at least two teams in other leagues had shown the combination in the last 56 days. Count hits on these opportunities and show false positives among such suggestions. These analyses test transfer clues. They cannot rescue a failed primary rule, establish intent or prove that a team learned from abroad.

## Reproducibility and stop rule

Store the version, hashes, trial order, draft identifiers, frozen suggestions and evaluation separately. Blind the ranking interface to held-out endings. Use deliberate perturbations of roles, players, picks 18–20 and later maps to test the boundary. Commit the development code and the protocol lock before inspecting the evaluations. Do not tune on these results or present a selected subgroup as a confirmation. Record any correction and rerun as a labeled amendment. A failed test leaves the exact adversarial set in charge of the decision.
