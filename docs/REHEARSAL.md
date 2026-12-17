# What is the last block for?

Two different questions have different budgets. The **Draft lab** schedule tackles uncertainties in the pair of routes currently on the table. The **Second bans** schedule chooses which exact finishes to rehearse across the ban phase. The source is printed on the page. Neither schedule estimates the effect of practice on wins.

## Rehearse a repaired book

1. In **Second ban phase**, start with Cloud9 vs Team Liquid, June 13 game 3. Try **Test their one-offs**, then **Rehearse Renekton**. The opponent gate now accepts one earlier team pick. The role gate stays in place. The original two Cloud9 bans in the model counterexample can stay.
2. Choose **Plan the rehearsal → 45 min → Open in Practice**. Clicking Practice directly from Second bans also carries the current book. The drill list starts with an answer to the chosen fourth pick wherever possible. Press **Return to second bans** to keep experimenting, or **Use the draft lab schedule** to return to the turn-17 exercise.
3. Read the exact player assignments. Into K’Sante fourth, choose Pantheon and Renekton. Vi last leaves **3/5** under the kit checks. Sejuani and Skarner tie Vi. Xin Zhao would leave four. The three passes credit pressure, clear and rotation. The two misses warn about disengage and the opposing solo matchup. Cloud9 had eight prior starts with the selected top player on Renekton and none with this pair. All drafts in this paragraph after turn 12 are modeled alternatives.
4. Start at dragon −45s. Restore wave, vision, cooldowns and side for the second run. Require Twisted Fate to call mid clear. Record Pantheon’s departure and landing, Renekton’s crash and exit and first contact by Vi or Neeko. Concede if the four can be engaged before Pantheon arrives or the solo has no exit. A successful exit is distinct from securing the objective. In a river drill involving Gnar, [check his transformation](https://www.leagueoflegends.com/en-us/champions/gnar/) before committing to an engage.
5. Choose **Record decision** to annotate a rep. The tab keeps the judgment only for the same assignment and replay. Reloading or resetting clears it. The text export carries notes. The printed version carries approval status. No decision updates draft scores.
6. Choose **Replay gap** to see the bans Galio, Ambessa, Gnar and Xin Zhao. Pantheon taken fourth eliminates the last supported answer at 45 minutes. Restore Annie + Vi. This replay is a different line from the selected K’Sante attack. Reopen the rehearsal to return to that attack.

| Minutes | Covered ban states | Total states | Finish dropped by removing 15 minutes from the next larger block |
| ---: | ---: | ---: | --- |
| 60 | 26,539 | 26,539 | Full set |
| 45 | 23,755 | 26,539 | Annie + Vi |
| 30 | 15,187 | 26,539 | Gnar + Sejuani |
| 15 | 0 | 26,539 | Galio + Wukong |

At 15 minutes the single side finish still answers the displayed K’Sante fourth pick. No ban state retains an answer for *every* supported fourth pick. The table holds the full menu’s ban domain fixed. Losing 15 minutes reruns the optimization. The removal cost shown on a drill instead holds the rest of the current schedule fixed. At 45 minutes removing Pantheon + Renekton in isolation loses 8,568 fully covered ban states and leaves 27,832 fourth-pick situations without their sole answer. One ban state can have many fourth-pick situations. Removal counts can overlap across drills.

### Allocation and replay

Use the [turn-12 job contract](BOOK_AUDIT.md) and ban-state representation. Enumerate all subsets of the active book of each feasible size, up to six 15-minute drills from menus of up to twelve pairs. If a selected scenario has a response, require at least one of its passing pairs. Within a state, test all supported opponent fourth picks, allow Cloud9 to choose the pair, and check every supported opponent final pick. Count states where every fourth pick has an answer, then total distinct state / fourth-pick combinations answered, then more assignments with fewer than two prior starts, then more earlier appearances together. The third comparison deliberately spends practice on less familiar assignments when tactical coverage ties. Each ban effect counts once. The set of bans excludes Cloud9 banning a prepared champion and requires the protected ban when applicable. Preserving those bans and using another line are separate assumptions.

For each scheduled pair, a bit set tracks all situations it alone covers in the chosen subset. The software prioritizes a selected passing scenario, then a unique response where possible, then a state fully covered by the chosen set. It orders bans by seat, fills immaterial bans with distinct legal choices, checks all 20 actions, and chooses a lowest-scoring last pick. Ties favor a more frequently played last pick and then name order. For generated examples, high-prior-count fourth picks are preferred within each priority tier. The exact worst counter, all other replies and the five checks can be inspected through the chart. An unhelpful pair without a passing replay is explicitly marked for review.

## Rehearse the current draft

In Draft lab, use **Plan scrim**, or enter Practice from the draft. The scheduler enumerates all subsets of eligible tests with 15- and 30-minute costs. It counts each risk once. The optional **Evidence** exercise reserves the first 15 minutes. **Change drills** shows how reserving one additional drill affects the score and names the displaced work. A reservation that cannot fit yields to the time limit. Increasing the budget can make it feasible again. The priority disclosure lists all weights. A [timing notebook](../metis/public/timing.js) is available when a player has the relevant wave and movement tags. Paired timing observations are recorded separately from the coach’s discretionary approval.

## Check it

```sh
python3 -m unittest discover -s tests -p test_book.py -v
python3 tools/browser_test.py
```

The browser check requires Playwright and Chromium. It compares the interactive priority allocator with an independent Python enumerator across 264 cases, switches between 30, 45 and 60 minutes in the repaired book, checks the text export and print view, and returns from a budget-gap replay. The book tests independently remove each scheduled pair, recompute the state and fourth-pick losses, and replay the legal example.

[Solver](../metis/pressure.py) · [Practice UI](../metis/public/rehearsal.js) · [Second-ban handoff](../metis/public/book-rehearsal.js) · [Draft sources and adaptation licenses](../metis/open/NOTICE.md)

[Fixed-pair flex rehearsal](VISIBLE.md) carries a coach-approved role hypothesis into the same scheduler. The handoff records which roles were assumed. The blind role call has weight two.

### Print test

```sh
python3 tools/coach_pdf.py output/pdf/metis-coach-sheet.pdf
python3 tools/coach_pdf.py tmp/pdfs/examples --scenario all
```

The default is a 45-minute repaired-book sheet. The second command renders Chromium print mode for all 40 supported scenario and duration combinations. It fails if a reference schedule overflows a single A4 page. Very long custom names and staff settings may wrap differently, so check print preview before sharing. The code uses no outside service. Only the bundled public and synthetic cases enter the test.
