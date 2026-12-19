# MĒTIS

**What have they never had to defend against?**

**One game changes what Cloud9 should practice.** The new bot lane once sat on the other side of this draft. A game they played alongside Liquid’s jungler is enough to change a four-pair practice plan under the model. Play the counter, try to disprove it, then take the surviving lineup onto Summoner’s Rift.

A League of Legends draft laboratory for Category 2 of [Cloud9 × JetBrains, Sky’s The Limit 2026](https://cloud9.devpost.com/details/submission-specifics). [Watch the 2:57 demo](https://www.youtube.com/watch?v=V49lAx-C-4w) · [Play along](docs/DEMO.md) · [Research](docs/FIFTH.md) · [JetBrains case study](docs/WORKFLOW.md) · [Sources](metis/open/NOTICE.md)

![Four paired portraits show the eight champions in Cloud9’s prepared sets. The opposing coach takes the first pick.](docs/figures/pairs.png)

## Run it

**Have the single-file edition?** Open `METIS.html` in a current browser. The six chapters from **The pairs** through **Practice** work offline. No server or installation is needed. **Field guide** has the controls and credits. Keep the file to reopen saved positions.

**Have the source folder?** Extract it completely. The full laboratory includes this study, earlier matches, a series room and the research archive. From the folder containing `run.py`, use Python 3.10 or newer and a modern browser.

```sh
python3 run.py
```

On Windows use `py -3 run.py`. The script binds only to this computer, chooses a free port and opens the default browser. If the browser stays closed, open the address printed in the terminal. Stop with **Ctrl+C**. No installation, subscription, login, network connection, GPU or API key is required for the application.

To generate the single-file edition yourself, run `python3 -m tools.portable` and open `artifacts/METIS.html`. This also works from the extracted source package.

For a predictable address use `python3 run.py --port 8765 --no-browser` and open [MĒTIS](http://127.0.0.1:8765/#relay/fifth). The local links in the study notes assume this port. External film and evidence links are optional. Save any working series or notes before refreshing.

## The fifth pair

Keep the first ten turns of June 13 game three. At turn 11 give Loki Annie in place of Twisted Fate. Use the announced 2027 rosters with 2026 evidence. This is a rehearsal. Later starts are available to the coach, so this exercise cannot evaluate a June prediction.

1. **Take Gnar → Check the archive → Allow Skarner.** A two-start cutoff hid a game Josedeodo played with Yeon and CoreJJ. Add that one jungler and Liquid can remove the last pair. Try **Ban Skarner** for Cloud9, then **Restore attack**. Open **Show the search** to check why even changing all four pairs fails.
2. **Add a fifth → Swap pair.** Keep all four assignments. The film shows 40 options using two new champions. The live search finds five more by reusing Kennen. The model chose Jayce and Wukong without seeing a map result. Only this choice appeared twice with the other three champions before the cutoff. Choose another cell to test your own fifth. If time only permits four, try **Lillia** and inspect the risk of treating her as an independent starter.
3. **Compare both games → Reveal games.** Two teams played these same five into Viktor. Both led at 15. The team with the richer Yunara lost. Check the gap on mid and jungle before inferring a cause.
4. **On the Rift → Reverse the order → Plan practice.** Match conditions across both trials. Withhold Annie’s independent start. Can Yunara still enter safely? Print **Coach sheet**. Journal entries stay in the tab until reload. Only record outcomes from actual trials.

**Challenge the film.** Open [Swap pair on the repaired draft](http://127.0.0.1:8765/#relay/fifth?scene=fix) and click **Swap pair**. If Annie only follows, five of 45 additions still work on this line. Choose **Ban Kennen instead of K’Sante**. None of the 45 still works. Thirteen pairs outside that list can handle this one draft. Restore the turns, choose Kennen and Wukong, then toggle **Annie follows only** on the Rift. Compare their drill with Jayce and Wukong.

**Rebuild from scratch.** Back in the five-pair view, try **Require precedent**. Change how many previous games every pair must have and inspect the one youth-league appearance on patch 26.11. Relax the club-ID requirement to see where the bound changes.

[Reproduce the search and counterexamples](docs/FIFTH.md) with `python3 -m tools.verify_fifth`. Add `--all --client` to compare against the browser solver and check the saved positions with Node 22+. With Playwright and Chromium installed you can also run `python3 -m tools.coach_pdf output/pdf/metis-fifth-sheet.pdf --scenario fifth`.

## Play the missing ban

Choose **02　The ban** or [open the brass wheel](http://127.0.0.1:8765/#relay) to explore a separate opening with two map plans.

![A five-champion diagram shows eight Liquid pairs. Cloud9 has two bans.](docs/figures/decision.png)

1. **Try to break every link.** Each link joins two Liquid picks that can close Cloud9’s river plan after Ambessa and Kennen are banned. Try Poppy, then Maokai. A surviving pair still stops the plan. Click the number of remaining links for the proof.
2. **Rewind to turn five.** Trade the Akali ban for Maokai. Ban Poppy again. If Liquid removes Kennen you must take Xin Zhao away. If Liquid removes Zyra you must leave Xin Zhao up. Select either branch and try a different response.
3. **Show the plans.** After the Kennen branch, choose **Show the plans**, then **On the Rift**. Jax and Zyra can keep both calls open against Liquid’s Gragas fourth. Test whether Zyra can start a fight on her own. Switch to **Side pressure** and spend Taliyah’s shove.
4. **Plan practice.** With default execution assumptions, one lineup covers 34 of 36 fourth-pick and call combinations. Two slots force a choice against Jax. Test three slots and remove the shove. Export the coach sheet or take a lineup back to the map and record a rep.

This is a [roster rehearsal](docs/RELAY.md) using the announced 2027 players, 2026 starts and selected older roles on a June 2026 Fearless board. The new bot lane played that historical game **for Liquid**. The player pools and tactical rules are assumptions. Freeze the intervening picks for the early-ban test. In the draft tree, open **Quid** to see what happens if he changes his earlier pick. Inspection links are optional. Scrim entries stay in this tab until reload, separate from the replay address.

**Try [the earlier counter](http://127.0.0.1:8765/#relay/pressure).** Click **Try Taliyah** to see how Liquid’s second ban can still stop the plan. Choose **Deny Poppy** on the starting position and change that same ban. The answer now changes from Gragas to Maokai. [How the test works](docs/BAN_PRESSURE.md).

**Compare [the April tape](http://127.0.0.1:8765/#relay/film).** Yeon and CoreJJ have already faced four of five opposing picks in role, under different jerseys. Advance from 27:06 to 27:11, inspect the later contest and take the draft to **The Rift**. The zones are approximate. [The viewing notes](docs/THE_CROSSING.md) include each original broadcast timestamp. For a two-scrim worksheet, run `python3 -m tools.coach_pdf output/pdf/metis-coach-sheet.pdf --scenario clock --slots 2` with Playwright and Chromium installed or print it in the app.

**Try [Decision clock](http://127.0.0.1:8765/#relay/clock)** from the bottom of **The ban**. Hold the first 15 actions fixed. Select **Wait one pick**, then **Ban Pantheon**. On the order table, try Liquid taking Xin Zhao and then K’Sante. Compare both early calls, or let K’Sante initiate and see why the proposed ban fails. The [proof and its counterexamples](docs/DECISION_CLOCK.md) include every eligible fourth and last pick under these assumptions.

**Try [Last pick](http://127.0.0.1:8765/#relay/last)** for a separate exercise. Keep Cloud9’s five locked. Compare a river commitment, a side commitment and a call after Liquid’s last pick. Put Poppy’s wall stun back in the model. In Practice, choose one to three opposing last picks and export a coach sheet. [Proof, objections and reproduction](docs/LAST_CALL.md)

[Draft tree with 2026 evidence only](http://127.0.0.1:8765/#relay/tree) · [Repaired line on the Rift](http://127.0.0.1:8765/#relay/rift) · [Optimize practice](http://127.0.0.1:8765/#relay/practice) · [Experiments and limitations](docs/RESEARCH.md)

## Return to the June lineup

In the full laboratory choose **All studies → The June draft**, or [open the original study](http://127.0.0.1:8765/#wave).

1. **Play Team Liquid.** In the June 13 LCS lower final, 20 champions are locked out. Cloud9 has shown Lulu, Yunara and Twisted Fate. Ban Wukong. Cloud9 has an answer. Choose **Find the forcing ban** or restart and try Annie.
2. **Follow the nine lines.** Click a finish to inspect who can play it and what breaks it. Let Twisted Fate clear mid before rotating. Which last ban now covers all 18 supported fourth picks?
3. **Try to disprove the answer.** Test Wukong fourth. Count Ambessa as engage, then Jax. Inspect why none of the 60 role-complete pairs works. Try changing Cloud9’s ban. Liquid needs only [three ordered responses](docs/SCRIPTS.md) to cover 137 bans under this rule.
4. **Give each team one older role.** Test Gragas jungle and let Blaber play it. Challenge the resulting [two-line menu](docs/SALVAGE.md) with **Give Liquid the same test**. Pick before Liquid reveals the role, then compare with early disclosure.
5. **Choose what to rehearse.** If the staff rule out the archive threats, return to the repair and choose a paired scrim. If Jax cannot reach the four, return to the original draft and switch Jax off. Review the actual river setup, test the peel call and choose **Rehearse this call → Run a blind test**. Draw an attack or clone. Remove a defender’s coverage and see when to leave.

Short route for film review · [Play the Gragas flex](http://127.0.0.1:8765/#wave/flex). The app rebuilds the [role test](docs/COUNTER.md) from the first 14 observed turns. **Model · how we got here** explains both hypothetical bans, the role exceptions and the engage assumptions.

[Operator guide](docs/DEMO.md) · [Other coaching workflows](docs/PLAYBOOK.md) · [Research log](docs/RESEARCH.md) · [Method and limits](docs/WAVE.md)

## Who stops Qiyana?

[Play the 38 fourth picks](http://127.0.0.1:8765/#qiyana) or choose **Find another answer** in the Gragas study. Blaber has two earlier Qiyana games with this roster in Korea. Both used Rumble, locked here. Try a new top partner. Click the red diamond, choose a river or side play and let Liquid take the last pick. **Reveal their last early** isolates exactly which information would change the decision.

**Later games** compares every flagged role pair with all 41 Liquid games in a bounded public window. One pair appeared. Liquid lost. The October final was already known. **Practice** lets staff test whether keeping Neeko out could save a rehearsal slot. [Research and counterexamples](docs/MAOKAI.md)

## A hit, a miss, and your own call

Choose **[Forecast the last pick](http://127.0.0.1:8765/#read)** in Match Study. In game two, Cloud9 take one of the two proposed names. Reveal Liquid’s reply. Advance one game and repeat. This time the model misses. Inspect why the third name fell just short, then trace the pairings Liquid had left.

The [435-game test](http://127.0.0.1:8765/#read/test) puts both sides of the comparison on screen. The frozen ranking hit **167/435** against **140/435** for the strongest of four registered baselines. Choose **Role only** to open one of the 44 games where that baseline beat the model. Use **Try a blind draft** to name two champions before the suggestions appear.

In the [2026 replication](http://127.0.0.1:8765/#read/retest), MĒTIS caught **253/745 last picks against 183/745** for the best registered control. It missed 492. Choose **A third name?** to see the preparation cost and open a different Shen surprise. Choose **Before the bans** for the failed pre-series pair study, tied at 64/558. Both were retrospective. [Study and examples](docs/CHALLENGE.md) · [Check disputed draft orders](docs/CHALLENGE_ORDER.md) · Verify offline with `python3 -m metis.challenge_check`.

The [Cloud9 rehearsal](docs/CLOSING_LCS.md) is separate. MĒTIS caught just 10 of 43 opposing last picks. Rehearse the shortlist first and keep testing every credible alternative. [Decision protocol](docs/CLOSING_PROTOCOL.md) · [Results and limits](docs/CLOSING.md) · [Score breakdown](docs/CLOSING_MARGIN.md) · [Post-hoc checks](docs/CLOSING_STRESS.md)

Select **Test a roster veto**. The stricter list catches Shen. After the reveal, follow the July Liquid example to see why the same rule [lost seven other hits](docs/CLOSING_VETO.md).

## A ban that changes sides

In Match Study, choose **[The Xin Zhao switch](http://127.0.0.1:8765/#switch)**. Liquid bans Jayce. Change its ban to Annie while leaving Wukong fourth. Cloud9 now needs the very champion it wanted to ban. Choose **Plan before their ban** to solve all 138 possibilities at once. [Challenge the switch](docs/SWITCH.md) · [Review the practice cost](docs/WHOLE_BOOK.md)

**Try to invalidate it.** Choose **[Can Liquid take Gwen?](http://127.0.0.1:8765/#travel)** The same top laner has a different history in Korea. Add one champion, inspect the lost branch, then compare the smallest repairs. [Evidence, opposing arguments and reproduction](docs/TRAVEL.md)

## Why the nameplates matter

![At 13:17 the observer shows the same player label at two entrances. The markers are approximate reconstructions.](docs/figures/ocean.png)

Two seconds before Liquid takes Ocean Drake, the [spectator feed](https://www.youtube.com/watch?v=SO-B2H9Pko4&t=1188s) shows two labels reading “TLAW Yeon”. We cannot know what Cloud9 saw. In a hypothetical Wukong draft, Lulu and Xin Zhao might each be able to cover one approach. If their jobs must switch, a late identification can break a plan that passed the draft test. [Film log and assignment test](docs/CONTACT.md)

The draft record through turn 14 is observed. Later branches are conditional searches over role evidence, legal choices and disputed spell credits. **Team Liquid played Naafiri and Shen. Cloud9 played Sejuani and Ambessa.** The artwork shows approximate zones and proposed jobs. We selected this example after inspection. Fifteen of 43 Cloud9 first-selection drafts have both lineups under the baseline gates. Only this one changed coverage under the timing rule. The proposed scrim has no recorded results.

## Beyond the match study

| Question | Open | Evidence |
| --- | --- | --- |
| Can we field the picks on this board? | Series room → lineup count or role gap | [Role assignments and approval tests](docs/ROLE_GAP.md) |
| Did they pass or was the pick unavailable? | Series room → Was it available? | [Draft evidence](docs/OPPORTUNITY.md) |
| Which opponent should we prepare for? | Series room → Match → Start fresh, or choose a recorded game | [Hard Fearless](docs/SERIES.md) · [Later games](docs/CARRY.md) |
| What can the other team infer before the last picks? | Draft lab → Match → Study the Ornn flex | [Unrevealed roles](docs/VISIBLE.md) · [Second selection](docs/DEFENSE.md) |
| What breaks if practice loses 15 minutes? | Draft lab → Rewind bans → Test their one-offs | [Minimum book](docs/BOOK_AUDIT.md) · [Rehearsal](docs/REHEARSAL.md) |
| Have they seen the same work under different names? | Evidence → Side pressure | [Job assignments](docs/REPERTOIRE.md) · [Early resources](docs/RESOURCES.md) |
| Could last game’s ban be their next pick? | [Worlds · Read the bans](http://127.0.0.1:8765/#returns) → name a pick → test the opposite result | [All 182 decisions](docs/RELEASE.md) · [Frozen predictions](docs/RELEASE_LOCK.md) |
| Does our finish still work at soul point? | [Infernal · 34:05](http://127.0.0.1:8765/#infernal) → make the call → test the finish → log two reps | [Observer notes and damage test](docs/INFERNAL.md) |
| Which reserve picks merit film time? | Scout → Team Liquid → Morgan → Test in draft | [September replay](docs/PLAYOFFS.md) · [Failed replication](docs/REPLICATION.md) |
| Can an objective lead reverse at every radius? | Film room → make the call before revealing the next minute | [Distance ranks](docs/ORDER.md) · [Movement model](docs/MOVEMENT.md) |

## Verify

```sh
python3 -m unittest discover -s tests -q
python3 -m metis.audit --timing 3
python3 -m metis.wave
python3 -m metis.anticipate
python3 -m tools.verify_wave --matrix
```

The last command runs a slower independent comparison on the featured game. The original synthetic decision regression is available with `python3 -m metis`. Tests that need optional source snapshots or codecs report skips. The [research log](docs/RESEARCH.md) links the reproduction protocols. [Browser and packaging checks](docs/SUBMISSION.md) are optional for development.

## License and credits

The [MIT License](LICENSE) covers the original MĒTIS work throughout this repository. Third-party content and adaptations that carry separate licenses retain their own terms. This includes match data, Riot artwork, maps, fonts and trademarks. See the [source notices](metis/open/NOTICE.md) and [asset credits](docs/ART.md).

The product bundles open LCS draft facts, role and resource records, public research aggregates, manual viewing notes and a separate fictional input for testing the GRID reader. The screenshots show these same materials.

No GRID archive, derived GRID data or credentials are bundled. Use the [local evidence guide](docs/EVIDENCE.md) only with authorized access and after reading the [starter license](https://github.com/cloud9esports/stl-hackathon-2026-grid-starter/blob/main/LICENSE.md). Match data for that optional integration is provided by GRID. The included tests of this integration use synthetic inputs.

MĒTIS is not endorsed by Riot Games and does not reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games and all associated properties are trademarks or registered trademarks of Riot Games, Inc.
