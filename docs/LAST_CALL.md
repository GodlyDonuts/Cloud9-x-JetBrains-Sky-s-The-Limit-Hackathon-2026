# Let Liquid pick last

**A coaching problem.** Cloud9 has locked Jax, Sejuani, Taliyah, Yunara and Lulu. Liquid has shown Gragas, Neeko, Viktor and Ezreal. Liquid picks a jungler. Do you send Frog to the river or keep him on side?

Against Poppy, test the side call. Against Vi, bring five. In the model the same division works across all seven remaining junglers with a single question. **Is it Poppy?** If yes, play side. Otherwise, use the river plan. Pantheon and Shyvana leave both options open. The choice between those two instructions is a convention on those picks.

This is a counterfactual search, using the [December 2026 roster projection](RELAY.md) on a June Fearless board. Every score counts legal answers to an explicit test. It says nothing about who wins the fight. The players can know the entire policy. The result does not require Liquid to guess wrong.

## Why the last word matters

Use the first ten turns and twenty series locks from June 13 game three. Require two 2026 starts in role for both teams, with **one exception** for Josedeodo Poppy. Give Xin Zhao both an entry and a reset. Allow Jax and Ambessa to start. Require two entries and area control to fight. A river call passes if entries outnumber resets or backline threats outnumber frontliners. For side, one solo pushes. The other four must cover the wave and rotation and have at least as many exits as Liquid has entries. Loki can clear then move. The same player may take both jobs in succession. Keep Taliyah’s W available. The [stronger objections](#what-breaks-it) matter more than a precise score.

| Turn | Team | Model action |
| --- | --- | --- |
| 11 | Cloud9 | Take Sejuani instead of the observed Twisted Fate |
| 12 | Liquid | Take Gragas instead of Ezreal |
| 13–16 | Alternating bans, Liquid first | Annie, Maokai, Kennen, Xin Zhao |
| 17 | Liquid | Take Ezreal |
| 18–19 | Cloud9 | Take Jax and Taliyah, or Ambessa and Taliyah |
| 20 | Liquid | Pick any remaining jungler |

After Ezreal, **17 pairs** meet the structural requirements for at least one instruction. There are ten river instructions and nine side instructions. The seven legal last picks are identical for all 17 pairs. Cloud9 cannot obtain this result by taking away a counter. Here is the Jax version.

| Liquid last | River with five | Four hold, Jax pushes |
| --- | --- | --- |
| Poppy | Fails. Gragas and Poppy can each reset an entry. | Holds. Lulu and Taliyah match Neeko and Gragas. |
| Vi, Qiyana, Naafiri, Wukong | Holds. One credited reset against two entries. | Fails. Three entries against two exits. |
| Pantheon, Shyvana | Holds | Holds |

**Nothing fixed in advance works.** Poppy defeats every river instruction. Vi defeats every side instruction. A single last pick cannot defeat them all. The four minimum sets of counters are Poppy with any one of Vi, Wukong, Qiyana or Naafiri.

Even a secretly randomized early instruction has a sharp limitation. Against an equal mix of Poppy and Vi it covers at most one half of the two possibilities. Conversely a private equal mix of the two calls on Jax and Taliyah covers at least half against every pure last pick. Thus the value of the simultaneous choice is exactly ½ under binary coverage. Once the actual last pick is observed the same five cover all seven. This is a worst-case result for a specified game. It is neither a frequency model for Liquid nor a win probability. A coach can simply wait.

## Is the ban sequence contrived?

At turn 12, ask if Cloud9 can guarantee *any* one covered instruction against all later bans and picks. For a given fourth, fix the lineup and its player assignments before the fifth. Test two different decision times.

- **Before the last pick.** One fixed role and task assignment must work against every available last. Liquid can force a gap by banning Annie and then Kennen. If Cloud9 itself takes Kennen out, Liquid bans Sylas instead. This defeats all 139 × 137 = 19,043 ordered Cloud9 ban responses.
- **After the last pick.** Cloud9 still picks its last two champions and assigns roles before seeing the last. It may prepare one assignment of tasks for each map call and choose which one to use once Liquid finishes. A strategy exists for all 140 × 138 = 19,320 legal ordered Liquid ban histories.

One complete policy bans Maokai first unless Liquid just did so, in which case ban Xin Zhao. Next ban Xin Zhao if available, with one exception. If Annie and Taliyah were both removed by Liquid, ban Poppy instead. If Xin is gone, ban Poppy when available, otherwise ban Vi. These choices are witnesses. Some branches admit other replies.

After Annie, **only Maokai** works at 14. After Annie and Maokai, a Kennen or Sylas ban forces Xin Zhao. A Taliyah ban forces Poppy. In that last branch, against Ezreal fourth, Kennen with Sylas is the only protected river pair and there is no side answer. It would be a mistake to teach a single unattended second ban.

In the featured Kennen line exactly ten supported fourths remain. Liquid can show a bot laner (Corki, Ezreal or Senna) or any one of seven junglers. The same two finishing pairs can cover all 42 orders. If the jungle is revealed at 17 the call can be made then. With a bot laner at 17, wait until 20. The order of Liquid’s picks changes what Cloud9 knows even when the final ten champions match.

## How it was found

This was exploratory. We initially froze the instruction as well as the lineup. The first [three comparison grids](RELAY.md#work-from-both-rosters) contain 634, 658 and 685 choices of third picks. On the first two, waiting for Liquid’s last did not rescue any additional guarantee. In the third it rescued six. Against Gragas, they were Sejuani and Skarner. Against Maokai, they were Vi, Wukong, Naafiri and Malphite. Later we removed the extra Zyra and Poppy top permissions, added Xin Zhao as an initiator and searched the Sejuani branch again. These are dependent model comparisons selected after inspection. There is no held-out inference.

Under the narrower Poppy jungle exception and Xin Zhao rule, Sejuani covers 23 of 24 supported Liquid thirds if the call must be final at 19. Gragas is the one missing reply. Waiting covers 24. This does **not** make Sejuani the best third. For example, Vi into Gragas guarantees a river plan without waiting. Taliyah covers at least one call for all 25 supported replies without waiting for the last. The late instruction is useful if the staff values securing Sejuani. Blaber had 10 starts on her in our 2026 window. The team has no observed success on this proposed lineup in this exercise.

The [solver](../metis/relay.py) keeps a set of losing last picks for every pair, role assignment and instruction. With the same roles and pair, the available lasts coincide. Requiring both calls to survive means avoiding the **union** of their losses. Allowing a call after the last means avoiding the **intersection**. Combine the loss sets before applying the four-ban bound. Two individually unprotectable assignments can have disjoint vulnerabilities. A role swap or a champion substitution after 20 is never part of the proof.

## What breaks it

- The extra jungle permission is disputed. Josedeodo has five earlier Poppy starts in the 2024–25 sample and [one 2026 start against T1](https://gol.gg/game/stats/79527/page-fullstats/). He faced Vi with Taliyah on his team. Yeon and CoreJJ were then his teammates. The [game timeline](https://gol.gg/game/stats/79527/page-timeline/) gives review windows around 06:06–06:23, 12:45 and 23:32. These are event times. They do not establish that a wall pin occurred. Removing that Poppy permission can make a fixed river instruction sufficient.
- Let Poppy use a wall slam as an independent entry, while still allowing her to stop a river entry. Now the Poppy finish defeats **all 19** instructions. The same earlier ban counter defeats all 19,043 replies even if the coach can wait. Poppy's [Heroic Charge](https://ddragon.leagueoflegends.com/cdn/16.11.1/data/en_US/champion/Poppy.json) can stun on impact with terrain. A [community specialist guide](https://www.mobafire.com/league-of-legends/build/26-21-the-poppy-support-encyclopedia-eleven-years-of-knowledge-613177) specifically lists Weaver’s Wall on either team. Verify on the practice patch. Do not assume the wall creates a safe retreat.
- Withhold Seismic Shove as an exit, disallow Taliyah’s area control, or require separate players to clear and rotate. Each edit removes the full guarantee. Withholding a start from just one of Jax and Ambessa leaves the other option. Requiring only senior-league games leaves the local Jax and Ambessa example intact but removes the guarantee across all bans.
- A hard reset of the side plan is warranted if the four cannot disengage in time. Check whether the carry can exit after the wave clear. Watch the first contact from fog and check the direction of Gragas’s cask. An abstract two-against-two count may overstate how many exits are usable at the same time.

## Reproduce

```sh
python3 -m tools.verify_last_call
python3 -m unittest discover -s tests -p test_last_call.py
python3 -m metis.relay_study --check --jobs 4
```

The [independent checker](../tools/verify_last_call.py) starts from complete role lineups, evaluates literal sets of legal last picks and verifies both ban policies one history at a time. It uses common job labels and public role facts. Agreement tests implementation of those assumptions. No game client or private data is used.

## Put it in the room

[Open Last pick](http://127.0.0.1:8765/#relay/last). Before the reveal, **Full draft** shows 19 turns. Choose **River fight** or **Side pressure** to let the solver try a counter. You can override Liquid’s reply and inspect the full matrix. A gold diamond means covered, copper means a gap and the lit diamond is the current pick. **Wait for last pick** lets the player roles stay fixed and changes the assignment of tasks. Reintroduce the Poppy pin. Select any of the 17 lineups and try again. For a different draft, use **Test last pick** in the draft tree.

In this study Practice budgets scrims against **last picks**, conditional on the same fourth and five. Each opponent is a proposed test. We enumerate all nonempty sets up to the selected limit. Include a gap if the lineup has one. Then maximize the number of distinct outcomes for the two prepared calls (river only, side only, either or neither), then the number of eligible fixed instructions a legal pick can refute across all lineups. A last denied by a different Cloud9 lineup cannot refute it. Prefer a smaller set and use display order to break any remaining tie. With seven choices there are 7, 28 and 63 sets under limits of one, two and three.

On the Jax line, Poppy alone defeats 11 of 19 fixed instructions. Poppy with Vi defeats all 19. A third slot adds a case where either call is available. This measures distinct rehearsal conditions, without assuming how often Liquid picks each champion. Selecting a portrait opens its drill on the map. Print or export the brief, then record what happened separately. With Playwright available, reproduce the two-slot PDF using `python3 tools/coach_pdf.py /tmp/metis-tests.pdf --scenario last-pick --slots 2`.

The [MSI draft order](https://pem.lol/msi/2026/matches/t1-vs-team-liquid-2026-06-28?game=2) places Poppy last after T1's Vi and Ambessa. Liquid lost. This was June 28 on patch 26.13. The model board is a different game on 26.11. The old roster and the draft order both matter. A single start is evidence to test the choice, with considerable uncertainty about today's willingness to play it.

Use the application off stage. The [2026 LCS Rulebook v2.1, §§8.1–8.3](https://cdn.sanity.io/files/dsfx7636/news_live/5f4a00d2b4d9c76e2944d1d207f33abb4d0ce55a.pdf#page=33) provided a 60-second trading phase after picks and bans. Coaches left the stage with five seconds remaining. Wireless devices were restricted in the match area including during pick and ban. [§9.3](https://cdn.sanity.io/files/dsfx7636/news_live/5f4a00d2b4d9c76e2944d1d207f33abb4d0ce55a.pdf#page=35) gives the trade deadline and note removal rule. Recheck the intended event's rules. Practice the short call from memory.
