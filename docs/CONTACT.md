# Two Yeons

From [Match study](http://127.0.0.1:8765/#wave), choose **Ocean Drake · 13:17**. Visit each game clock or jump to the [official broadcast](https://www.youtube.com/watch?v=SO-B2H9Pko4&t=1188s). Select **Test a Wukong draft** to explore the question without playing the draft. Starting from [the full draft exercise](WAVE.md) also carries the selected Cloud9 pair and the staff's top-lane ruling.

The observer shows the same player label twice, once on either approach. We designed a drill around that ambiguity. We do not know which cues Cloud9 had. We do not know whether anyone was fooled. Neither staff speech nor either team's vision can be reconstructed from these notes.

## Film log

LoL Esports Latinoamérica, June 13 LCS lower final, game three. These are observations at separate moments. The board shows approximate zones. It supplies no intervening paths or range checks. The clock in links is the video time. The first column is the game clock.

| Game | Broadcast | Observation |
| --- | --- | --- |
| 12:02 | [18:33](https://www.youtube.com/watch?v=SO-B2H9Pko4&t=1113s) | APA on Twisted Fate and Quid on Viktor are at the mid wave. The timer reads 46 seconds. |
| 12:27 | [18:58](https://www.youtube.com/watch?v=SO-B2H9Pko4&t=1138s) | Zven and Vulcan are bot side. CoreJJ is near a jungle entrance. Getting Yunara to mid requires a different setup. |
| 12:47 | [19:18](https://www.youtube.com/watch?v=SO-B2H9Pko4&t=1158s) | The timer reaches zero. Blaber and Josedeodo are on opposing sides of the entrance. |
| 12:57 | [19:28](https://www.youtube.com/watch?v=SO-B2H9Pko4&t=1168s) | Quid is near the mid wave. |
| 13:07 | [19:38](https://www.youtube.com/watch?v=SO-B2H9Pko4&t=1178s) | Quid is at the pit mouth. Ten seconds separate the sightings. |
| 13:17 | [19:48](https://www.youtube.com/watch?v=SO-B2H9Pko4&t=1188s) | Two simultaneous “TLAW Yeon” nameplates, one in river and one in jungle. |
| 13:20 | [19:51](https://www.youtube.com/watch?v=SO-B2H9Pko4&t=1191s) | Thanatos on Ambessa pressures top tower. [Games of Legends](https://gol.gg/game/stats/79297/page-timeline/) logs Ocean Drake for Liquid at 13:19. |

The played game had Liquid on Naafiri and Shen against Sejuani and Ambessa. Replacing the close changes how both teams may approach dragon. The observation motivates a test of communication. It cannot validate a Wukong counterfactual.

## Why the order of the call matters

[Neeko](https://ddragon.leagueoflegends.com/cdn/16.11.1/data/en_US/champion/Neeko.json) can disguise herself. [Xin Zhao](https://ddragon.leagueoflegends.com/cdn/16.11.1/data/en_US/champion/XinZhao.json) cannot knock away his challenged target with Crescent Guard. [Lulu](https://ddragon.leagueoflegends.com/cdn/16.11.1/data/en_US/champion/Lulu.json) can knock up enemies near an ally with Wild Growth. These descriptions do not establish successful peel. Assume one job per defender. The six switches explicitly expose which targets a defender can cover.

Under **Split the angles**, either defender can take Wukong. Only Lulu can cover a river Neeko. Only Xin can cover a jungle Neeko. A different assignment works in each case. A fixed call cannot handle both cases. A single change could let the team preassign jobs. Test whether Lulu can reach jungle as well, or whether Xin can cover river too. If Xin challenges Wukong, remove his knockback on Wukong. The river case now fails even with advance warning. Leave or change the setup.

Of 64 possible switch settings, 15 allow a fixed assignment, two require a correct read and 47 have at least one impossible approach. These counts describe the space of assumptions. They are **not frequencies in games**. [The protocol](CONTACT_PROTOCOL.md) records that the count was known before implementation. [Browser tests](../tools/browser_test.py) independently enumerate both assignments and every superset of permissions, compare the complete sets of minimum changes and exercise 405 timing and exit cases, plus 576 combinations of cue, decision, exit and timing across all eight script and trigger combinations. These are software tests. No scrim has been scored by staff.

## Staff procedure

A known entrance gives the second run an unfair advantage if it was meant to test recognition. Separate coordination from recognition. Read the [protocol amendment](READ_PROTOCOL.md) before testing and budget thirty minutes for prepared situations. Setup and acquiring footage take additional time.

**Twelve minutes for coordination.** Choose **Rehearse this call**. Under **Split the angles**, announce the same approach to both teams. Start at dragon minus 45 seconds and reverse A/B order on successive pairs. Fix lineups, starting state, vision, cooldowns and enemy go cue. Vary which carry takes the mid wave. Record the last of the four to reach the required post. Record the correct assignment for a reactive call. The earlier of actual engage and scripted pressure ends the clock. A pass requires positive time to spare, the top wave crashing, and both groups escaping through the possible repeat engage. Log interrupted attempts honestly. A safe withdrawal with no crash concedes the objective. No opposing pressure voids a timing test.

**Eighteen minutes for recognition.** Under reactive coverage, select **Run a blind test**. Fix the TF clear. Choose when to cast Destiny before drawing. The staff and sparring team see the draw. Only the player brief goes to the defense. Each attempt independently selects an entrance and a real or clone approach with replacement. Same draws can recur. A pending draw survives a trip back to the paired setup. Hiding the script conceals the prompt on the main screen. Keep staff exports, controls and history on the referee’s device.

Compare the first committed order with the first reliable distinguishing cue from defending footage. The correct call made too early is unverified. Ties need review. Record the Gate channel separately from the reveal. No inference here depends on whether Destiny breaks a particular disguise. The wrong assignment, dropped exit or late response fails. On a lone clone, spending either reserved ultimate or committing to a call is a false alarm. A safe retreat against the real threat earns a separate label. Log incorrect scripts as void and draw again. Corrections to the last reviewed score retain the prior entry.

**Record keeping.** Player text stays identical across draws and results. The staff text file records the full review including any pending script. The printed sheet is for staff, with space for three matched pairs and a blind summary. Logs live in this tab until reload. Different permission patterns or lineups have separate records. Known-route pairs are also split by entrance. Blind draws pool both entrances by design. A small block can expose a failure and cannot identify the better trigger.

```sh
python3.13 tools/browser_test.py
python3.13 tools/coach_pdf.py output/pdf/metis-contact.pdf --scenario contact
```
