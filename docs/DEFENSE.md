# Second-selection defense

After 16 public actions, Cloud9 chooses S4. The opponent sees S4 and chooses F4 and F5. Cloud9 sees both champions before choosing S5. The opponent's intended use of the lineup can still be unclear. Compare how many of the opponent's five checks pass against an S5 hedge and against an S5 chosen with advance knowledge of the opponent's plan. Fewer passing checks favor Cloud9 in this model.

## Exact draft search

The search starts with every role-complete two-pick finish for each side. It preserves flex assignments until a lineup is complete and removes every current-game pick and ban plus both teams' earlier picks under the modeled Fearless locks. For each Cloud9 fourth pick, it tries every role-complete opponent pair that avoids that champion. It then tries every role-complete Cloud9 last pick that avoids both opposing champions.

For fourth pick (f), let (P(f)) be the remaining opponent pairs, (A(f,p)) the role-valid last picks against pair (p), (M(p)) the tagged opponent plans, and (u(f,p,a,m)) the number of checks opponent plan (m) passes against last pick (a).

| What Cloud9 knows at S5 | Worst supported pair after S4 |
| --- | --- |
| Champions only | (max_{p}min_{a}max_{m}u(f,p,a,m)) |
| Champions and intended plan | (max_{p}max_{m}min_{a}u(f,p,a,m)) |

The oracle changes what Cloud9 sees when answering the same pair. It keeps the preceding S4, opponent pair choices and last-pick pool fixed. Its score can only improve or tie. The S4 recommendation minimizes the champions-only worst score among fourth picks with complete role coverage and at least one scored pair. Score ties prefer fewer unscored pairs, then lower oracle worst, then more prior Cloud9 uses of the champion, then ascending champion name. When worst pairs tie, the replay prefers a pair with both plans and then ascending pair order. When several last picks tie, the replay prefers the one with the most prior Cloud9 picks, then ascending name.

A reply can be role-complete with zero legal Cloud9 answers. That fourth pick fails the role coverage requirement even when the pair has no tagged plan. The tool retains a 19-action witness, a role assignment for the opponent, and the last-pick candidates removed by the two picks. A reply with legal answers but no tagged plan is counted as unscored. Its model values remain empty. Worst scores apply only to scored pairs. When all options fail the requirements, the solver can still display a case to inspect and leaves the recommendation empty.

The river and side plans use the forward solver's tags and job timing assumptions from [the draft search](../metis/search.py). River needs a start and a zone tag. Side needs a tagged top or mid solo laner. Enabling sequential jobs lets one player rotate and then hold the wave. Rejoin can count a reset from the solo laner. The two tactics may share an identical opponent pair and lineup. Each replay shows a role assignment for every possible last pick and an opponent assignment and checks for each applicable tactic. F4 and F5 are explored as an unordered pair since the same two champions are committed by the time Cloud9 answers. A hypothetical replay displays the pair in ascending name order.

## Example

In the archived June 7 LYON game three, the prior player pools and default checks recommend Gnar in the modeled fourth-pick exercise. The opponent can show Aatrox and K'Sante and still have both tagged plans. With only the pair visible, any of six role-valid last picks leaves at least three opponent checks passing. Knowing the opponent is playing for river allows Xin Zhao to hold river to two. Knowing the opponent is playing for side allows Ambessa to hold side to two. The hedge is therefore one check worse against this pair.

Against the worst pair for Gnar, Aatrox and Malphite, the hidden and informed scores are both four. This local information penalty survives neither the worst-pair comparison nor the observed-finish replay. The archived game actually shows Cloud9's Xin Zhao, LYON's Jayce and Sejuani, then Cloud9's Malphite. Default prior pools cover the first three actions of that finish and exclude Malphite as the S5 answer. The modeled Gnar line and its assignments are hypothetical. The real last pick exposes a pool limitation.

## Retrospective audit

Run offline from the repository root.

```sh
python3 -m metis.defense --full
python3 -m metis.defense --player-minimum 0 --full
python3 -m unittest discover -s tests -p 'test_defense.py' -v
```

All 24 archived Cloud9 second-selection games across 18 series are included. Each case freezes scouting at the UTC date of its series' first listed start. The shared history filter uses a six-hour buffer and excludes a whole series if one of its games crosses the boundary. Earlier games of the evaluated series contribute public Fearless locks. The current game supplies its first 16 actions. Only after solving does the audit open the remaining actions to check observed menu coverage. See the [open data notice](../metis/open/NOTICE.md).

The primary run requires at least two prior club picks for an unshown champion and one prior appearance for the active player in the modeled role. The sensitivity run uses the lane catalog with the same club threshold. The same roles, tags and scoring rules apply to every replay within each run.

| Measure | Prior player-backed pools | Lane catalog sensitivity |
| --- | ---: | ---: |
| Both teams have role-complete finishes, of 24 games | 7 | 19 |
| Cloud9 has no role-complete finish, of 24 | 13 | 5 |
| Opponent has no role-complete finish, of 24 | 12 | 2 |
| Viable recommendation, of 24 | 7 | 19 |
| Recommended S4 exposes an unscored pair | 2 of 7 | 5 of 19 |
| Recommended S4 exposes two plans on at least one pair | 3 of 7 | 15 of 19 |
| At least one pair exacts an information penalty | 1 of 7 | 1 of 19 |
| Worst supported pair exacts an information penalty | 0 of 7 | 0 of 19 |
| Observed S4 is in the Cloud9 menu, of 24 | 8 | 11 |
| Observed S4 and opponent pair are covered, of 24 | 3 | 3 |
| Entire observed finish is covered, of 24 | 2 | 3 |

Missing team-menu counts overlap. The viable default recommendations span six series. The catalog recommendations span 14. Neither audit found an S4 with a role coverage gap to an opponent pair. The synthetic regression supplies that counterexample and tests that it remains a failure with all tags removed. Team Liquid's observed game two finish is fully covered in the default model. At that visible pair, the actual S5 leaves four opponent checks passing against the tagged plan and the best legal response leaves three.

The table reports exact counts for this retrospective snapshot. The high sensitivity of role coverage and the low number of covered finishes limit generalization. The two plan labels come from editable champion tags. No trajectory observations verify an intended plan, and none of the checks measure draft wins, matchup performance or the causal effect of choosing another S5.

## What fits in the practice block

For the selected fourth pick, keep **every** tied best blind answer for each scored opponent pair. Give each candidate last pick a bit set marking the pairs it answers optimally. Process the champions once in alphabetical order. The state after each step maps a union of covered pairs to its smallest menu. Equal sizes prefer greater summed prior team use and then alphabetical order. Menus with identical unions can only see the same remaining candidates, so keeping the cheapest preserves the optimum for every later budget. Enumerate up to six 15-minute slots and take maximum coverage for each budget. Estimated time is a planning assumption. Giving every pair equal weight measures coverage, not frequency or expected game value.

Each drill includes a witness pair that needs that champion **within the chosen menu**. A champion with no such pair would contradict the minimum-size tie breaker. An unscored reply contributes neither a hit nor a miss. If an extreme custom pool exceeds 60,000 distinct coverage states, the tool declines to certify a block. A role gap prevents handing off the defense.

On the June 7 LYON Game 3 exercise with Gnar, Ambessa alone covers 41 of 46 scored pairs. Adding Xin Zhao covers 45. Malphite and Vi are the exception. Sejuani brings the count to 46, at 45 minutes. Changing the fourth pick changes both the available answers and the opponent pairs. The example was found in a retrospective search and the actual last pick fell outside the default pools. The experiment does not measure execution.

Run `python3 -m unittest discover -s tests -p 'test_preparation.py' -v` to compare this optimizer with exhaustive enumeration on 120 seeded instances and to check the historical and prospective time boundaries.
