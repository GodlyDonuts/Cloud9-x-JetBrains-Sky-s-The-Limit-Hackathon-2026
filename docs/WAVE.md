# What is a mid wave worth in draft?

Open [Match study](http://127.0.0.1:8765/#wave) after starting the local server. Take Team Liquid's seat in game three of the June 13 LCS lower final. Use the pointer or Tab to preview which finishes a ban removes before the reply. Choose **Pantheon**, then **Wukong**, then **Annie**. On a phone, tap a champion to see both the direct loss and the reply. Inspect a line in the table. Widen Cloud9's pool. Try clearing mid before rotating. Check why banning Gragas matters, then take Wukong fourth. Change who can force contact and send a surviving pair to practice.

The recommendation is to spend one 30-minute block testing a timing dependency. The model cannot demonstrate that the timing works in play. We selected this draft **after** looking at it. This is a retrospective case study. No coach endorsement, historical prediction or win estimate is implied.

## What was visible

The [game record](https://sightstonestats.com/matches/167650/c9-vs-tl-lcs-2026-spring-playoffs-round-3/game/3) and [broadcast](https://www.youtube.com/watch?v=SO-B2H9Pko4) identify the teams, patch 26.11 and starting position. The draft archive supplies picks and bans. [Player evidence](../metis/open/NOTICE.md) supplies roles and prior starts. The earlier two games remove 20 picks, with bans resetting. Cloud9 has first selection on red side. Lulu, Yunara and Twisted Fate face Neeko, Viktor and Ezreal. Liquid has banned Gnar and Cloud9 has banned Renekton.

Stop at turn 14. Prior evidence excludes later games and entire series straddling the cutoff, with a six-hour availability buffer. Use the last reported lineup in earlier evidence. At least one prior start by the player in role is required. Unseen champions need two prior Cloud9 picks or one prior Liquid pick, as appropriate. The three visible picks on each side are public. Earlier patches count. These filters can omit reasonable choices and admit a champion the coach would veto. They are separate from Fearless legality.

The last six actions on screen are hypothetical until **Reveal the played draft**. A separate request returns the recorded Jayce ban, Jax ban, Naafiri pick, Sejuani and Ambessa pair and Shen last pick. Spoiling all six later actions leaves the experimental matrix unchanged in a regression test.

## The statement the search checks

For every opposing ban at 15, does Cloud9 have a ban at 16 such that for every opposing fourth pick at 17 there is at least one Cloud9 finish at 18–19 that holds against every available last pick at 20? A finish includes roles and a map plan fixed before the last pick. Different fourth picks can prompt different finishes.

The [protocol](WAVE_PROTOCOL.md) fixes two tests. River needs two tagged engages, zone control and either more engages than opposing resets or more reach than opposing anchors. Side pressure requires a credible top or mid solo threat, someone to hold the wave and someone to rotate among the other four. The four must have at least one tagged disengage for every opposing engage. The isolated champion cannot supply a reset. The original rule requires separate players for wave and rotation.

The search retains complete role assignments. In June the nine initial plans each have distinct pair and mode. Bans of names outside the union of feasible pairs have one equivalent effect, shown as Other. Two such bans use different earlier champions. Prefer examples played or banned on the same patch, with earlier archive evidence for patch openers. Every tested answer must leave a legal opposing last pick. Exhausting a modeled pool earns no automatic success. No probability distribution over names is implied by counting effects.

## A legal forcing sequence

| Check | Result under the stated rule |
| --- | --- |
| Roles after turn 14 | 77 Cloud9 pairs and 90 Liquid pairs. Six river and three side plans meet Cloud9's initial jobs. |
| Liquid bans Pantheon | All three side finishes disappear. Cloud9 has 25 covering bans out of 27. |
| Liquid bans Wukong | Three river finishes disappear. Cloud9 has one covering ban, Xin Zhao. |
| Liquid bans Annie | Only this one of 28 distinct ban effects leaves no covering response. All 27 remaining Cloud9 ban effects fail. |
| Cloud9 bans anything except Wukong after Annie | Wukong fourth is the only uncovered pick for each of those 26 effects. |
| Cloud9 bans Wukong after Annie | Liquid can pick Gragas or another of 18 uncovered fourth picks. |
| Cloud9 bans Gragas after Annie | Annie cuts four river plans. Wukong fourth cuts two more. The three side plans assign Twisted Fate to mid and Pantheon to rotate. Only Lulu is credited with peel against the two starts of Neeko and Wukong. |
| Admit one prior team start | 151 role-complete Cloud9 pairs and 13 initial plans. Annie still breaks coverage. |

Now allow Twisted Fate to clear mid **before** using Destiny. Alternatively let Yunara hold mid while Twisted Fate moves. Either assumption admits a single covering Cloud9 ban after Annie, **Gragas**. Each of the 18 supported Liquid fourth picks now has an answer. Wukong leaves the fewest. In that branch Xin Zhao replaces Pantheon and adds a second reset. Gragas left open would supply a third engage as Liquid's last pick. Morgan had two earlier Gragas top starts and Josedeodo had three Wukong jungle starts in the evidence.

| Cloud9 closes after Annie, Gragas, Wukong | Thanatos top starts | Blaber jungle starts | Earlier C9 games with both | Supported Liquid last picks checked |
| --- | ---: | ---: | ---: | ---: |
| K'Sante + Xin Zhao | 7 | 4 | 0 | 7 |
| Gwen + Xin Zhao | 2 | 4 | 0 | 8 |
| Ambessa + Xin Zhao | 1 | 4 | 0 | 7 |

Default display order prefers the stronger minimum player evidence among passing assignments, then combined team appearances and a stable name order. The fourth-pick example has the fewest passes, then greater prior team use and alphabetical order. The turn-16 example prefers a covering ban common to the timing comparison when available. The player can change every choice. These are witnesses to a logical result. They provide no estimate of what Liquid would choose.

## Ways to defeat the repair

- Withdraw Xin Zhao's reset, add Viktor as a starter or require the absence of a side duelist. Each change removes all covering bans after Annie.
- Withdraw Gragas's engage and 26 of 27 Cloud9 bans cover. This is a critical assumption. Requiring two earlier team picks for Liquid still leaves only Gragas.
- Require two prior starts by each player in role. The top Twisted Fate observation disappears from the pool. Annie leaves the named ban set. Xin Zhao becomes the sole forcing Liquid ban.
- In **additional checks after the protocol**, count Ambessa as an engage. Only taking Ambessa with Xin Zhao passes after Wukong, because Liquid cannot now pick her. Count Jax as an engage, with or without Ambessa, and the repair fails. The top-lane challenge checks the original side finishes against every remaining last pick, including the effect of denying a champion to Liquid. Use a passing pair to carry that objection into the scrim.

The [Riot ability data](https://ddragon.leagueoflegends.com/cdn/16.11.1/data/en_US/champion/XinZhao.json) describes abilities. The kit labels are our assumptions. For example, Xin cannot knock away his challenged target with Crescent Guard. The count does not establish range, ultimate availability, control immunity, target selection, communication or sufficient time to leave. A tie in tool count is a reason to rehearse.

## When both top laners can start a fight

With Wukong fourth after the Annie and Gragas bans, toggle Ambessa and Jax. Inspect the zero in the center of the portraits to see all 60 Cloud9 pairs, including the 40 that never meet a setup requirement. Change Cloud9’s ban to see how [three ordered Liquid responses](SCRIPTS.md) cover all 137 literal choices. Returning to the original engage rules restores the starting pair. These searches assume the opposing side is willing to field the proposed pair. A stricter co-start requirement covers only one ban.

Use **Test Gragas jungle** to switch the final Cloud9 ban to Jax. The [conditional repair](SALVAGE.md) opens with Blaber’s role permission off. Try it, then remove his ability to peel. Inspect a champion in the strip to see the corresponding fourth and remaining last picks. When all fourths have replies, choose a matched trial against Wukong. The notebook records the exception and retains its own log for the selected roster, last pick, engage assumptions and permissions.

## How unusual was the example?

The 43 Cloud9 first-selection windows include the later playoff replays with September 1 scouting freezes. Twenty-eight leave at least one team without a five under these filters. Preserve those as unavailable. The baseline covers eight of 43 windows in seven series, or eight of 15 with both lineups. Each wave variant covers nine of 43 in seven series. They agree on coverage status in every window. The June game is the only change. Widening Cloud9's team gate also covers nine but changes a different window, case 203 against LYON. The two approaches would send coaches to different replays. No frequency inference follows from a selected case.

## Measure before committing

Lock both lineups, wave, vision, cooldowns and opposing engage cue. Start the stopwatch at dragon minus 45 seconds. Run A with Yunara clearing and B with Twisted Fate clearing. Reverse the order next pair. Record wave completion, TF departure and arrival, when all four are in position and the first correct call where required. The deadline is the planned pressure cue, moved earlier if the opponent engages first. Subtract the last prerequisite from this deadline. A negative margin, missing call or failed exit fails the rep. A clear pass requires the assigned top crash and both groups out. Review ties. Void absent pressure. Announce the same entrance to both teams for A and B. Use [fresh hidden draws](CONTACT.md) for the separate recognition test. The app keeps manual entries for this matchup and set of assumptions in this tab. Print a sheet or save a text copy before reloading. No reps are prefilled.

## Reproduce locally

```sh
python3 -m unittest discover -s tests -p test_wave.py -v
python3 -m metis.wave
python3 -m tools.verify_wave --variant sequential --witnesses
python3 -m tools.verify_wave --matrix
```

[The suffix search](../metis/wave.py) builds legal closing pairs after turn 14. For each fourth pick and finish it tracks bits for eligible last picks and for those that defeat that finish. [A second implementation](../tools/verify_wave.py) starts at turn 12 and uses the playbook engine's terminal-state bitsets restricted to the two observed bans. The implementations share draft facts, role evidence and base tags. They independently evaluate the jobs and opposing checks. Their sets of uncovered fourth picks agree across 7,126 ordered final-ban rows under the ten specified variants, and 9,397 including the three additional top-lane variants. This tests implementation agreement under the same assumptions. It cannot validate those assumptions.
