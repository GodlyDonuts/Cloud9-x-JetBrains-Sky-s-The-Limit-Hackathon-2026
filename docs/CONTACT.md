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

Of 64 possible switch settings, 15 allow a fixed assignment, two require a correct read and 47 have at least one impossible approach. These counts describe the space of assumptions. They are **not frequencies in games**. [The protocol](CONTACT_PROTOCOL.md) records that the count was known before implementation. [Browser tests](../tools/browser_test.py) independently enumerate both assignments and every superset of permissions, compare the complete sets of minimum changes and exercise 135 timing and exit cases.

## Staff procedure

Choose **Rehearse this call**. Keep the same opposing entrance within a pair. Vary the entry between pairs. Share only the player copy. Keep the printed sheet with staff. Start at dragon minus 45 seconds and reverse A/B order on successive pairs. Fix lineups, starting state, vision, cooldowns and engage cue. Vary which carry takes the mid wave. For reactive calls, log the first correct call and check whether both groups escape.

A missed call, negative timing margin or failed exit loses the rep. A tie or uncertain exit needs review unless the rep already failed. New assumptions or approaches get separate logs. Manual reps live in memory in this tab. Retain a print or text copy before reloading. The blank sheet records no completed scrims.

```sh
python3.13 tools/browser_test.py
python3.13 tools/coach_pdf.py output/pdf/metis-contact.pdf --scenario contact
```
