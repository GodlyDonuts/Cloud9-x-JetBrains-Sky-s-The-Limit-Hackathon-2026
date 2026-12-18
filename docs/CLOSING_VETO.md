# Would the bench have caught Shen?

**Yes, at the price of seven other reads.** In [June game three](http://127.0.0.1:8765/#read/c153), choose **Test a roster veto**. Liquid had one earlier K’Sante pick. Applying the default two-pick minimum moves Ambessa and Shen into the two slots before Cloud9 takes Ambessa. The original model missed. The filtered pair catches Shen.

Reveal both steps, reopen the check and follow **TL · July 26 · G2** in the losses. In [that draft](http://127.0.0.1:8765/#read/c163), both suggested names have four team picks each. Earlier **Syndra** evidence is missing, even though Liquid has already picked Syndra. A hard rule requiring five supported roles eliminates every candidate. The unfiltered first name, Gnar, is the recorded ending.

**Staff call.** Use the warning to ask the analyst which player or assumption needs checking. Preserve plausible replies. A record of earlier play is useful when allocating Cloud9 practice time. Treating it as a limit on the other team is costly here.

## How the comparison works

This is a post-result exploration of the [78 Cloud9 replays](CLOSING_LCS.md). It has no effect on the forecast, the [original trial](CLOSING.md) or the [repeat](CHALLENGE.md). The opening ends at action 17. Players are projected from earlier lineups. The baseline role pool is the one the series room had after action 16. Its first three visible champions skip the two-team-pick minimum. The fourth and fifth must meet it. Every eligible role requires a prior start there for the projected player on this team.

Read the frozen ranked list from the top. **Keep both** takes the first two. **Check all five** takes the first two names that each admit a separate, complete assignment with the visible four. **Check fifth only** checks the candidate in isolation and can suggest a role already occupied. Each rule has at most two names. No replacing a name taken on 18 or 19. An empty list scores a miss.

| Whose fifth? | Games | Keep both | All five | Added / lost | Fifth only | Added / lost |
|---|---:|---:|---:|---:|---:|---:|
| Opponent | 43 | 10 | 4 | 1 / 7 | 11 | 4 / 3 |
| Cloud9 | 35 | 10 | 3 | 1 / 8 | 9 | 2 / 3 |
| Both groups | 78 | 20 | 7 | 2 / 15 | 20 | 6 / 6 |

- In 43 opponent drafts the complete check returned at least one name in 13 and both in 12. Checking only the fifth returned one or more in 40 and both in 36. The apparent gain of one disappears when the other seat is included.
- Of 156 original slots, 35 fit and 104 inherit a gap from the visible four. In the remaining 17 the candidate lacks an eligible role. These are mutually exclusive first failures. A visible gap can hide a second one. A separate check can exhibit the smallest group of champions competing for too few roles. No such collision was the first failure in this sample.
- **Was freezing before the fourth too strict?** Waive its team threshold once shown and keep the player requirement. The complete check covers 15 of 43 boards and scores 6 hits. Drop the minimum to one team pick for every candidate and it covers 20, scoring 4. More candidates can also push a correct name down to third.
- The archive is small, the same series can contribute several cases and the alternatives were designed after seeing these results. No prospective claim follows.

## A control a coach can do by hand

Take the most popular name for the inferred role in the recent window, then the first distinct name in the team-in-role list. Fall back to the second role name if necessary. The hedge ties MĒTIS at **10/43** against Cloud9 opponents, with four hits unique to each. It catches 8/35 Cloud9 last picks. In the other retrospective samples it gets 134/435 and 166/745, against 167 and 253 respectively. The originally excluded boards still count as misses. This comparison is exploratory too.

Run `python3 -m metis.closing_veto` for each tally and all changed full-rule cases. The archive reconstruction checks every original pair and earlier role flag. Run `python3 -m unittest discover -s tests -p test_closing_veto.py` for hidden endings, slot collisions, both selection orders, and the blind-call boundary.
