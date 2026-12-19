# MĒTIS research log

**Working question.** Which response would a coach miss by looking only at the names on the draft board?

This register follows the decision through the studies. Results describe their own populations. Legal coverage, satisfying an invented tactical check, a later pick, and actually winning are different outcomes. All reported historical runs used [public sources](../metis/open/NOTICE.md). No licensed GRID sample or team scrim was used. Historical archives were obtained after the games and may contain corrections. The local commits record development order, without independent timestamping.

## 19 December UTC · Was the fifth pair too constrained?

The film reports 40 ways to keep four prepared pairs with ten distinct champions across the five rehearsals. A repeat in practice does not duplicate a pick in an actual game. Relaxing that assumption yielded **five further answers per starting set**. Each reuses the top paired with Skarner. The [order-by-order certificate and independent Kotlin enumeration](FIFTH.md#can-the-coach-keep-kennen) agree on all 45 under the featured ban policy.

I tried to generalize the finding to “reusing Kennen fixes the loss of Annie’s engage.” That claim fails. On the recorded demo line all five new options survive this change. Switch a single Liquid ban from K’Sante to Kennen and none does. Thirteen pairs can still answer the edited draft in isolation. The new comparison lets a coach play that counterexample before deciding what to rehearse. The [JetBrains workflow](WORKFLOW.md) records how it was checked.

A live test also caught a mismatch between the starter credits and the practice instructions. The rehearsal now draws names from the active starters and marks a missing start as a diagnostic trial. The map, coach sheet and observation form follow the same choice.

## 18 December UTC · How special is the proposed fifth?

We tried to replace the recommended pair without changing any of the first four assignments. With Liquid’s Skarner allowed, the sufficient construction admits **40** alternatives per original set. A coach favoring broad precedent would see 83 earlier Renekton/Wukong sides and only 21 Jayce/Wukong sides. Require the whole team to have appeared together and the former drops to zero. Four options had earlier examples of the exact five. Only Jayce/Wukong had two. This descriptive screen is retrospective and covers many teams and patches. It does not estimate adoption, transferability or an effect on winning.

Independent Python enumeration agreed with every selectable list in the [live comparison](FIFTH.md). We tested URL restoration for 2,112 selections across all 32 rule settings and six starting sets. The comparison also uncovered a design risk. Coaches could change a Liquid action, request a repair and silently lose that action. Rebuilding now preserves legal opposing edits and restores the modeled Cloud9 bans. The practice view tests whether removing Annie’s independent start changes last-pick coverage. No team sessions have been observed.

## 18 December UTC · Can a single game change the practice list?

[The fifth pair](FIFTH.md). After searching the weaknesses in the Sejuani and Taliyah lines, we gave Liquid both Poppy roles and let K’Sante initiate or peel. We allowed Cloud9 to commit to river on Annie at turn 11. Optimizing over full assigned lineups gives six different sets of four under the starting role filter. One extra Skarner game knocks them all out. Blaber’s Lillia gives six back. A disproof attempt admitted the other fifteen one-offs together, including Galio and Kha’Zix. None rescues four. Removing the independent start from Lillia also defeats that repair. Dropping Annie’s start breaks eight third picks even with no preparation cap.

We looked up the calculated fifth pair only after the continuity search. Our first three Jayce/Wukong leads had engage supports. A wider join disproved that pattern. All five champions in role appeared twice into Viktor, with opposing game outcomes. In the loss, Yunara held the bigger individual lead at 15 while the two modeled initiators were behind. That is a matched scrim question, with different opponents, regions, gold totals and patches to control. Lillia’s single start came in October, in a loss.

If the entire list can change, every row can have at least 26 earlier co-starts and one on the board patch. An apparent exact count had a data-quality sensitivity. One EBL game lacked a stable club ID. Including all such valid matches moves 26 to 27 and changes the optimizer’s preferred pairs. The pivotal Jax/Vi stays compulsory and has no prior co-start with Annie mid. The number changed while the rehearsal priority held.

`python3 -m tools.verify_fifth --all --client` agreed with the independent implementation on 32 settings and the two archive filters. The chronology is a retrospective robustness check. The exercise never entered the locked forecasting protocols.

## 18 December UTC · How much room does Loki need?

[Our wall, their pin](WALL.md) connects the recorded comparison to a separate synthetic charge test. With exact sight a level wall gives Yeon 53 units in the starting drill. A 70-unit uncertainty radius admits a Poppy pin. The closest tenth-degree correction to reach a +25 target fails with a 2° aim error. A centered −9° command passes. At ±250 no angle clears the duo until they move. With the aim error included the smallest tested backstep is 75 units.

The full verification exposed a floating-point boundary at exactly 25 and prompted a new exact-contact regression. All 140,811 control tuples now pass the independent check. Two player guides support the cross-spell premise. Uniform wall width, point targeting and the patch-specific collision still require client work. The April game does not supply this evidence.

## 18 December UTC · Can they ban two mids?

[Ban pressure](BAN_PRESSURE.md). We deliberately tried to disprove the one-turn gain. Of 2,685,480 legal sequences at turns 13–15, 110,952 permit more final bans when the map call waits. The headline 1 → 136 is rare, appearing on 792. After Annie and Gragas specifically it holds on 132 of 138 replies. A uniform sample cannot predict Liquid’s choices.

The targeted version is stronger. At turn 12, reserving Pantheon at 16 survives every later eligible reply after 4 first bans before the last pick and 137 after it, out of 139. Annie and Taliyah in either order defeat it even with hindsight. Neither removes a role-supported Liquid finish. The same counts for the unsupported Aatrox show why target value needs its own evidence.

A shorter Poppy denial survives all 19,320 reachable histories. At 14 take Poppy if available or Gragas otherwise. At 16 prefer Gragas then Maokai. Reverse on Taliyah. If both gone, any ban works. Matched fixed priorities fail twice and four times. The rule survives adding Morgan’s Poppy role. It fails when K’Sante gets both jobs. After Annie, the two single objections already have disjoint safe 14s even with no target. We started searching alternatives at turn 11.

`python3 -m tools.verify_pressure --all --client` compared 47,776 distinct blocked sets in all eleven variants against the browser code and the direct role checker at both deadlines. See also `tests/test_pressure.py`. These are post-hoc combinatorial findings. No future labels, scrim success or team preference are inferred.

## 18 December UTC · Who else has hit the same crossing?

[The second arrival](THE_CROSSING.md). Rank the opposing draft in each of the 108 public starts by Yeon and CoreJJ together. For each legal order that actually needs the last pick, consider the closest opposing five by champion in role. Use similarity and recency to select a film lead after fitting the rule. No game results enter that search. Flipping all 108 outcomes leaves the selected branch unchanged.

Poppy fourth and K’Sante last give four matches in one game. At 27:06 the top laner is still near bot while Poppy and Neeko are on the duo. At 27:11 he is next to CoreJJ. The camera alone cannot tell us which spell stunned CoreJJ, what Liquid saw or who called the play. Yeon and CoreJJ were on different champions, their opponents had Azir in mid, and Liquid won. Keep the later contest in the review. We discarded the interpretation that the two deaths establish a lasting weakness.

Test the second approach under the same wave and ask for a call to give up the crossing. In the model, after Poppy fourth the K’Sante and Gnar scrims jointly challenge 19 of 19 eligible fixed instructions. Ask whether both exits are actually available with the proposed lineup. Run `python3 -m unittest discover -s tests -p test_crossing.py`. The file checker reconstructs the opposing seats for all 168 orders on this board. The browser test follows the same lineup from the model through the broadcast notes and into the coach sheet.

## 18 December UTC · Can we redirect the last ban?

[Decision clock](DECISION_CLOCK.md). We checked the order Liquid actually used when selecting second. In the 49 games in the public window, none left jungle and bot as the last two roles. Nine left jungle and top, with top last eight times. We therefore tried the observed third pick Ezreal in the Sejuani study. The second bans are a deliberate stress test. This is exploratory opponent preparation, using matches after June and no holdout.

With Annie, Gragas and Kennen banned, an early map commitment permits one Cloud9 ban. Waiting for the reveal permits 136. The difference is the freedom to target a different champion. It gives no estimate of the value of that target. After a Pantheon ban, the shortest one-name instruction reads K’Sante in either slot. A one-slot test always has an exception. Of 168 orders with the selected fives fixed, 49 force river, six force side and 113 permit both. One name is convenient in those last cases, never compulsory.

The optimistic result falls to one late ban if K’Sante can both initiate and peel. Adding Morgan’s older Poppy role removes even that ban. The two second bans cannot hit a triangle of counters and a separate pair. Changing Liquid’s ban from Kennen to Taliyah also erases the gain under the original rules. Earlier in the tree even the base coach can choose a different first ban. No claim survives beyond its stated prefix.

The [independent enumeration](../tools/verify_clock.py) rebuilds the two call checks directly from role assignments. The browser separately solves for a short spoken instruction and a minimum menu. Use `python3 -m tools.verify_clock` and `python3 -m unittest discover -s tests -p test_clock.py`. Game-level order sources and the reconstruction command are in the [data notes](../metis/open/NOTICE.md).

## 18 December UTC · What can wait until turn 20?

[Let Liquid pick last](LAST_CALL.md). Our first solver locked the map instruction when Cloud9 chose its final pair. That assumption hid a possible response. We added a second policy that fixes the same players and champions and allows only the choice between two prepared calls to wait. We rechecked the earlier five guarantees against the prior comparison. No existing result changed.

In the first two full search grids the new option rescued zero additional third-pick pairs. In the grid with two Liquid Poppy roles and Blaber Zyra it rescued **six of 685**. We then focused on Sejuani into Gragas, removed two unused role grants, and let Xin Zhao initiate. With all later bans adversarial, waiting improves coverage from 23/24 to 24/24 supported Liquid thirds. This is a selected case. Vi can already protect river against Gragas without waiting.

For one concrete ban sequence, all 19 fixed calls across 17 pairs have counters. After seeing Liquid’s jungler, the Jax and Ambessa lineups each cover 42/42 orders with a single question about Poppy. Giving her a wall pin cuts that to 36/42 and eliminates the worst-case guarantee. The [independent checker](../tools/verify_last_call.py) tested 19,043 Cloud9 replies to Liquid’s forcing bans and 19,320 ordered Liquid ban histories against Cloud9’s response. Neither implementation tests whether a fight succeeds.

## 18 December UTC · Can the four get out?

[The missing ban](RELAY.md). In the December roster replay, three of 141 possible fifth turns preserve two distinct finishes against all later bans and supported picks, **conditional on unchanged turns 6–12**. Only one of 139 later bans works after the early Maokai change and Liquid’s Ambessa. Cloud9 should remove Poppy. A subsequent Kennen ban forces the Xin Zhao ban. A Zyra ban forces Cloud9 to keep Xin Zhao. A separate search checked the contingent response on 19,320 ordered Liquid ban histories. Earlier mid changes break this result.

After the Kennen line, a single Jax–Zyra lineup covers both calls for 17 of 18 fourths. The exception is Liquid taking Jax. In this exact position requiring two players for the clear and rotation still permits 36 of 36 fourth-and-call combinations with three lineups. Blaber can take the wave and Loki can move. Removing Taliyah’s shove leaves nine side calls uncovered even with **all** modeled lineups. Two cover the same 27 cases as three. This finding makes the handoff and the timing of the shove a more useful first drill than adding a fourth top champion.

The terminal and all-turn questions differ. Existence of an assignment under these four bans does not mean it survives a different ban order. In particular, a separate clear and rotation is much less reliable before Liquid has spent its bans. No spell, game or scrim outcome is inferred. The [practice table tests](../tests/test_relay_ledger.py) independently rebuild the assignments for all 32 combinations of five changes to Cloud9’s jobs.

## 18 December UTC · What one answer is worth

[Maokai fourth](MAOKAI.md). Giving both teams one additional role produced four Cloud9 repairs in 76 earlier-league alternatives against two older Liquid threats. Qiyana has prior player evidence outside that sample. Widening the opposition again left a single fourth pick without a response after banning Gragas. A declared last pick makes all eight possible endings answerable one by one. Asking whether the last will be K’Sante is sufficient if Liquid is bound by the answer. Actual last pick remains theirs. One hidden role, one visible pair, and a two-name last-pick menu are sufficient to break every Cloud9 finish.

A model restriction that prevents Neeko starting the fight removes the need for Qiyana in this case. It cannot be earned by recognizing a disguise alone. Earlier use of two jungle additions also suffices to defeat all 137 bans even against a much more generous Cloud9 pool, conditional on the original spell rulings.

The [later role comparison](LIQUID_SCOPE.md) is exploratory. The highlighted final was known. Four role pairs out of 388 reachable combinations stopped both fixed Qiyana finishes without taking the picks. One appeared in 41 later Liquid games and **lost**. The observed first double pick included Maokai. The final pick was Gragas. The draft order differed, and neither the match outcome nor the later use is an evaluation of foresight. All misses are available in the game strip.

## 18 December UTC · The ban Liquid paid for

[May game two](MAY.md). Changing turn 15 to Gnar guarantees an earlier Thanatos–Blaber pairing that passes the attack check and denies every Liquid plan under the stated rules. A second independent enumeration agrees on 294/21,756 ordered ban pairs. Requiring earlier Liquid pairs too, allowing unfamiliar Cloud9 pairs, accepting simultaneous plans or removing Gnar’s engage removes the unique recommendation. Adding Caitlyn zone makes the test impossible. All are post-result variations of the same draft.

## 17 December · Can Cloud9 profit from hiding Ambessa?

[Second-selection test](ROLE_CONCEALMENT.md). Of 35 openings only two have both a multi-role fourth and a complete opponent pool. Disclosing Ambessa’s role costs nothing against Liquid in May. LYON in June has 69 pairs that work against both roles. No advantage from concealment across the 20,047 alternative ban pairs leaving the flex and both menus available. The 146 May cases where even the known roles lack an answer have a champion in common. Gnar is banned.

## 17 December · Would a veto have caught Shen?

[Replay all three rules](CLOSING_VETO.md). A hard five-role check improves June game three, the only gain in 43 Cloud9 opponent drafts. Seven hits vanish. In July, Liquid's visible Syndra blocked even Gnar, the correctly predicted fifth pick. The app now names the gap. Screening the fifth alone gained one net hit on opponents and lost one on Cloud9. The unfiltered model remains the reported call. A hand-built hedge with recent role and team comfort tied the local score. Neither comparison was registered.

## 17 December · What if Liquid can reach back too?

The [opposing permission audit](COUNTER.md) defeats the two-line Gragas repair. Adding jungle Gragas to Liquid’s pool turns an existing fourth into a role trap. Cloud9 has three answers to known top, one to known jungle and zero if Liquid chooses after Cloud9 shows its pair. Liquid needs only K’Sante or Naafiri as the closer, based on visible champions alone. A separate Kennen top permission restores a fixed Wukong then Kennen denial. In either case no Cloud9 ban after Annie covers. These uses are hypothetical. We checked older player appearances only after the search. Removing individual ability credits can reverse the result.

## 17 December · Could Liquid write down both remaining picks?

The [fixed-response search](SCRIPTS.md) takes away Liquid’s opportunity to read Cloud9’s pair and rejects any response whose intended last name can be stolen. At June’s Annie ban, crediting Jax as a start against the four lets three ordered responses cover all 137 legal Cloud9 bans. A second implementation recovered the same working orders in every ban class under five rules. **Forbid previously unseen Liquid pairs and coverage falls to one ban.** This is a planning stress, with no evidence the opponent had that preparation.

The [roster exception search](SALVAGE.md) found no rescue even after granting all 12 additions backed by current-player starts in the local window. With both top-lane engage tags, adding jungle Gragas makes Jax the only covering ban. Blaber had played it in 2023, checked after the search. That evidence stays separate from recent starts. Withdraw his ability to protect the retreat and the proposed line fails. The broader river alternatives are sensitive to two tags each. All results are conditional and exploratory.

A [fixed assignment search](SALVAGE.md#a-call-for-pick-17) reduces the repaired response to two lineups. Play Ambessa and Gragas if Liquid takes Wukong, otherwise take Wukong with Malphite. The first handles the only fourth the second cannot answer. The second handles Ambessa and Gragas fourths, which the first cannot. The two fixed assignments cover 150 legal endings with TF mid under either timing. The only other minimum switches TF top to play Galio mid. Neither featured pair has recent Cloud9 co-start evidence. The calculation holds the opposing pool fixed.

## 17 December · Does the shortlist travel? Can we call a pair even earlier?

[Two new retrospective tests](CHALLENGE.md) after the first trial, with one family of eight comparisons. Locked before scoring 279 whole series in 2026 LCK CL and NACL. Turn 17 replicated, **253/745 against 183/745** for the best registered control, team in role. The lower bound on the gain was +4.86 percentage points. Ignore neither the 492 misses nor the 59 games where only the simpler rule of those two succeeded. Holding a third name on 725 openings and using it only after a denial would catch 27 more. This costs another preparation each time. The [source review](CHALLENGE_ORDER.md) found 43 conflicts between the schedule and actual draft display. Removing all affected series still left 226 hits against 170.

The [first-use pair study](CHALLENGE.md#before-anyone-bans-a-champion) failed. Across 558 club appearances it tied the other-leagues comparator at 64, with 934 false suggestions per 1,002 issued. Exact novelty at the start of a series is a weak basis for allocating scarce scrims. Both historical tasks are observational. The two clocks have different targets and cannot establish a causal advantage to waiting. Verify the stored eligibility, grades, rankings and paired intervals offline with `python3 -m metis.challenge_check`.

## 17 December · Can two names survive the next two picks?

At turn 17 the opponent has shown four champions. Name up to two possible last picks now, with no replacement if Cloud9 takes one. The [registered retrospective trial](CLOSING.md) cleared its thresholds, **167/435 vs 140/435** for recent role leaders. The other three controls got 128, 57 and 45. [Another implementation](../tools/audit_closing.py) reproduced the controls and scores. [Two public records](CLOSING_ORDER.md) agreed on all 8,400 draft actions that received forecasts. The paired improvement of 6.21 points has a simultaneous one-sided lower bound of 0.91. Repeated teams remain a concern. [Seven later challengers](CLOSING_STRESS.md) reached at most 139. Removing Team Secret Whales in the closing seat cuts the primary gain below the five-point target.

In the [Cloud9 compatibility check](CLOSING_LCS.md), the model caught 10 of 43 opposing picks against eight for the two stronger controls. Most of the proposed pairs of names fail to fit wholly within the coach’s player pools. Liquid's adjacent games offer a hit and a correction. Rumble goes to Cloud9, Ornn closes game two. Cloud9's next draft takes Ambessa. Shen, ranked third, closes game three. The two suggestions stay a miss. In [the model comparison](CLOSING_MARGIN.md), Ambessa led Shen by 0.023 on the raw score. The role term favored Shen and the field term favored Ambessa. Those opposing contributions suggest an easy mistake in interpretation. Knowing the role does not identify the champion. Never let a two-name call replace the legal reply search.

The compact local history gave the same 78 complete replay records as the public inputs. Two builds of the per-champion score archive agreed byte for byte. Every one of 498 accessible openings was checked against its frozen candidate set and top two. Playwright exercised the blind selector and working draft in Chromium and WebKit. A dimension check across all three reveal stops found the full name of Leviatan crossing its lineup column on laptop screens. After shortening the board label, all 10,458 width, stop and game combinations passed the geometry check. An automated accessibility scan reported no violations in the 17 read and test states after correcting a skipped heading.

## 17 December 2026 · What survived

| Test | Result | Decision |
| --- | --- | --- |
| [Whose Gwen?](TRAVEL.md) | Six earlier starts in Korea, zero for Liquid in 45 games. Gwen alone among the five eligible imported tops doubles the minimum new pairs. Exact tie sets agree across all 96 permission and engage scenarios. | Ask about Gwen fourth before rehearsing two new pairs. Check the Wukong exit before trusting either menu. |
| [Version audit](ROSTERS.md) | A late addition to the catalog inflated the June ban count by one. All twelve historical rosters now match Riot’s patch manifests. | Reject pre-release actions, remove them from availability counts and rerun both optimizers. |
| [Ban him. Keep him.](SWITCH.md) | One champion reversal across 18,906 ordered ban pairs under sequential clearance. It vanishes with no practice cost. | Fix Wukong fourth and vary Liquid’s ban. Challenge the Twisted Fate role and the extra peel. |
| [The fourth partner](PARTNERS.md) | All three previous tops paired with Naafiri were gone before Liquid took her. Two starts on Shen both came last. Trading the Jax ban for Shen reopens a top with three starts. | Preserve the price of the switch. The public case prompted the question. |
| [Pick both of their tops](PARTNERS.md#can-we-pick-both-of-their-tops) | Among 309 modeled fourth picks, one left two known partners that Cloud9 could field together in previously played roles. None under same-seat evidence. The passing side assignments left some partner open. | Treat denial as an option with a cost. Keep the failed Wukong example. |
| [One more point of damage](INFERNAL.md#how-much-error-can-the-call-survive) | At the derived minimum split only 3,716 whole starting HP passes Smite then Rend. One extra early point of true damage admits Vi. One extra starting HP leaves 0.71 HP. | One exact split is too fragile to recommend. Measure both endpoints before crediting a finish. No packet has been validated in the client. |
| [Infernal on soul point](INFERNAL.md) | A two-drake finish calibrated at 3,716 with 1,400 Smite leaves about 496 HP with three drakes if the remainder is physical or magic. Adding 632 measured two-drake damage closes the total and can still expose a Smite. | Derived after reviewing film. Recheck the packet at three drakes. Measure enemy access independently and withdraw any credit for a dead carry. |
| [Which ban comes back?](RELEASE.md) | The series ranker hit 58/182 against 45 from history alone. A prior-ban filter tied it, another got 59. The largest gain called KC’s Vi against Cloud9. The largest miss displaced FURIA's Ryze with Caitlyn. | Both promotion tests failed. Use the prior six as a rehearsal cue. Show both extremes and the narrower matched comparison. |
| [Original synthetic comparison](../metis/decision.py) | Utility moves from 1 to 5 if the decision waits. A legal hedge restores 1. | Keep both as executable regressions. Look for the opponent who can kill both plans. |
| [Turn 17 audit](../metis/audit.py) | 10 of 37 earlier Cloud9 first-seat replays admitted both routes. The two-route floor beat a fixed pair in five. It beat the best single tactic with adjustable champions in zero and lost in two. | Give the simpler alternative equal billing. A different route name alone has no demonstrated edge. |
| [Two ban rounds](BOOK_AUDIT.md) | 13 of 43 openings could be solved at turn 12. Nine had a book under the job model. A post-ban commitment before seeing fourth pick covered five. Four needed the option to wait to outperform both individual tactics. | Identify the decision point explicitly. Abstain when either modeled pool is empty. |
| [Structural failure](EXIT.md) | Three assigned side jobs could earn three checks without confronting the other team. Requiring both opposed checks killed all nine default books. Only one full default inventory survived. | Retain the counterexample. Require the four to have an exit when testing the featured plan. |
| [Turn 14 wave search](WAVE.md) | Baseline coverage 8/43, with 28 insufficient. Either wave repair gives 9/43. June 13 is the only change. Two implementations agree on the uncovered fourth picks for 9,397 final-ban rows over 13 variants. | Spend time on the one disputed wave. Jax as reliable engage destroys the repair. This is a selected retrospective example. |
| [Entry information](CONTACT.md) | Of 64 possible six-switch settings, 15 allow an early assignment, two require identification, and 47 fail on some approach. | Change the entrance. Challenge the knockback. Grading the information available at the moment of the call is a separate field test. |
| [Apparent novelty](REPERTOIRE.md) | Two unseen closing pairs against Liquid. Fourteen of 45 earlier fives could do the proposed river work on paper. Only one could do all the side work. | Give the historical counterexample to an analyst. Check who was bound to bot wave before calling the idea novel. |
| [Hidden roles](VISIBLE.md) | In the Ornn game, 20 modeled top closes and 28 jungle closes had no pair in common. Seven of 13 fourth picks kept both assignments possible. The actual Poppy last pick was outside the model. | Preserve roles through the last pick. Invite staff to amend the pools. |
| [Hard Fearless](SERIES.md) | Feasible picks for one role can collide with requirements for other roles or teams over later games. [Seat changes](CARRY.md) alter the immediate preparation cost. | Show the exact competing slots and legal reserve options before asking for a new approval. |
| [Practice allocation](REHEARSAL.md) | In the repaired June book, reducing 60 minutes to 45 cuts exhaustive terminal coverage from 26,539 to 23,755 states. | Show the missing card and one legal reproduction. These states have no assigned play probabilities. |

## 17 December · A permission only matters if they use it in time

[The timing challenge](TRAVEL.md#would-they-show-top-fourth) began as an objection to our own transfer study. Reserving Gwen for turn 20 restored the original one-new-pair minimum in 16 of 16 subsets under the original exit rule. The second implementation matched every tied optimum in the 96 primary and 48 follow-up scenarios. In the two closest historical drafts, Liquid took jungle before top twice. Broaden the filter and they took top fourth in three of ten. This weakens any story that early Gwen is likely. It gives the coach a specific pre-scrim question and a reason to keep a repair available. Neither the added timing check nor the retrospective draft filter was preregistered.

## 17 December · A missing pick is not always a pass

At the fresh-series September 1 cutoff, earlier Team Liquid G3 opening picks show Jarvan IV three times in thirteen games. Six prior series locks and four current drafts remove him before Liquid can act. All three remaining chances were choices from first selection. [Inspect a different denominator](OPPORTUNITY.md). A separate [role test](ROLE_GAP.md) enumerates every joint assignment for the visible picks and can expose the smallest group with too few shared roles. A proposed exception updates the working pool and keeps historical counts unchanged.

## Prediction attempts and negative results

| Question | Evaluation and disposition |
| --- | --- |
| [Predict a new pairing](FORESIGHT.md) | The August LCS regional rule sent zero alerts and missed Lucian + Milio, the sole qualifying adoption. The no-alert baseline tied it. Keep the miss visible. |
| [Transfer a role](ROLE_TRANSFER.md) | One recurring role in 18 checks, tied with both active baselines. A transfer claim is unsupported. |
| [Identify a reserve](RESERVE_FORECAST.md) | The September queue found 13 later appearances in 32 checks, compared with 10 under each predeclared active baseline. Eleven false alarms and eight unresolved. The post-reveal one-off restriction is a sensitivity check. |
| [Replicate the reserve queue](REPLICATION.md) | Korea and China, 400 checks. The queue scored 228 against 226 for domestic priority and 228 for foreign-only. It missed the transport rule. Use as a review queue only. |
| [Infer fourth-pick preference](REPLIES.md) | 42 of 66 held-out fourth picks were available under the fitted gates. The conditional ranker put 13 of those 42 in its first three. Its interval versus league rank included zero. Exhaust all replies for the minimum. |
| [Spend three approvals](REVIEW_BUDGET.md) | The role shortlist recovered 20 of 30 recoverable closes in the main cohort. Domestic meta recovered 22 with fewer new branches. The review policy missed the stated cost target in both cohorts. |
| [Characterize resource cost](RESOURCES.md) | Earlier gold and CS shares show differences between role assignments. Some focal estimates are based on three series. Inspect the underlying starts before treating two champions as substitutes. |
| [Predict first dragon](TACTICS.md) | An improvement of 0.000079 nats per game over team performance and side on 512 games is too small and uncertain for the proposed product claim. Use the checks to identify jobs. |
| [Predict four nearby players](MOVEMENT.md) | On Worlds after fitting at MSI, formation Brier loss was .134093 versus .129793 for simple counts. Keep the simpler baseline. |
| [Change the distance measure](ORDER.md) | One team was closer at all five ranks in 130 Worlds cues. Of 64 complete a minute later, 19 reversed all five ranks. A separate MSI check saw 18 of 82. Missing endpoints can materially change the proportions. |

## 17 December · An experiment that leaks the answer

The original matched drill asked staff to hide an entry, then repeat it. A defender who remembered the entrance or simply guessed it could pass. It also counted clearance as sufficient for a safe rotation. We rejected that interpretation before running any team trials and [froze the separation](READ_PROTOCOL.md). The announced pair now measures the last person to reach safety. A different exercise checks the first identification against defending POV on fresh, concealed draws with clone controls.

Independent scoring expectations passed in Chromium and WebKit for 405 scheduled timing cases and 576 probe cases. We also exercised ties, missing data, invalid orders, voids, corrected scores, protected player exports and random script retention. The first attempt to fit the blind map at all widths produced a zero-width SVG at 1366. A fixed aspect ratio and browser dimension check resolved that fault. There are zero completed field trials. The method can reject an implausible response, and it cannot establish either a team's identification skill or a causal advantage for revealing early.

## 18 December UTC · A different tournament changes the ban

The [Qiyana extension](MAOKAI.md) found a hidden-last problem against Liquid jungle Maokai. The initial LCS window missed a relevant **earlier** example. In the [qualifier check](QUALIFIER.md), adding 30 distinct non-LCS maps from the same five-player teams took 136 covering bans to one, Maokai, assuming Cloud9 could play Qiyana. Dropping one map at a time isolated Liquid's April 28 loss to FlyQuest. Withhold the Qiyana permission or admit one more Liquid jungle option, Gragas or Poppy, and coverage falls to zero. The October 4 Gragas and Maokai game is a later comparison. It cannot demonstrate a discovery before adoption.

## 18 December UTC · The role that changes a ban before the pick

In the [roster replay](RELAY.md), 985 public starts across the ten current players made it possible to keep the old game-three opening while changing the people playing it. The first proposed Ryze drill failed a basic board check. He was spent in game one. Twisted Fate had a credible older mid assignment but still preserved two plans against none of 24 Liquid thirds. Taliyah, who lost all three games in the 2026 window, was the only Cloud9 third to preserve two plans in any of 634 comparisons. We chose her for investigation and the threshold after inspecting the data. This is an exploratory counterfactual.

Adding Blaber's historical Zyra restored every reply in the narrow pool. The opposing Poppy permissions destroyed that result, and adding all 56 measured older two-start options gave 30/46. Investigating the failure exposed an eight-edge obstruction and two disjoint ban menus. In the repaired Ezreal branch, a Maokai ban at five changes Poppy from an insufficient ban to the only safe choice at 14 after Ambessa. The exact order matters. A literal independent search checked 19,320 opponent ban histories against the defense and 19,043 Cloud9 histories against the attack. Releasing Akali did not defeat the script by itself. Liquid choosing Annie, Azir, Galio, or taking Taliyah away at nine did.

After the specific repaired bans, 70 lineups supplied at least one answer. The shortest complete practice book needs three. A one-lineup Jax–Zyra drill would pass both tests in 17 branches but is illegal in the 18th when Liquid picks Jax. The October LYON loss gave us a failure condition for rehearsal. A wall that leaves either bot player unable to retreat is a failed rep regardless of arrival time. No staff experiment has been run.

## Reproduce and challenge

The [brief](BRIEF.md) records the original ambition. Individual study pages link to the relevant protocols, input manifests, commands, negative controls and exclusions. The two historical scouting queues have separate [forecast](RESERVE_LOCK.md) and [replication](REPLICATION_LOCK.md) locks. The [August adoption study](PROTOCOL.md) and [visible role study](VISIBLE_PROTOCOL.md) answer different questions. The density of apparent counterexamples motivated the [exit protocol](EXIT_PROTOCOL.md), [wave protocol](WAVE_PROTOCOL.md) and exploratory [contact protocol](CONTACT_PROTOCOL.md).

On this Apple Silicon development machine, `python3 -m metis.audit --timing 3` on Python 3.11 produced 111 in-process replay timings with median 1.64 ms and p95 14.90 ms. This measures the turn-17 audit after its first pass. It excludes browser startup, the full turn-12 solver, independent verification and film rendering. Rerun it locally for comparisons.

```sh
python3 -m unittest discover -s tests -q
python3 -m metis
python3 -m metis.audit --timing 3
python3 -m metis.wave
python3 -m tools.verify_wave --matrix
```

For licensed inputs, see the [separate local adapter](EVIDENCE.md). Compressed-file schema tests use original fixtures. Acceptance and telemetry completeness on the official starter remain unmeasured. Do not infer either from the public studies.

## Outstanding tests

- Obtain independent staff rulings on Jax, Viktor, TF top and whether the assumed exits can be executed with actual vision, cooldowns and distances.
- Verify the actual safety posts, wave crash and both disengages through a possible second Cyclone. Check whether the scrim patch and defending POV offer any reliable earlier cue when using Destiny.
- Run actual team sessions, preserve failed reps and measure whether the proposed play buys enough side pressure to justify the objective concession. There is no completed practice or coach endorsement in this build.
- For another adoption study, reserve an untouched competition window and freeze the candidate list, exclusions, baseline, metric and decision threshold before scoring. Do not retune the published holdouts.
