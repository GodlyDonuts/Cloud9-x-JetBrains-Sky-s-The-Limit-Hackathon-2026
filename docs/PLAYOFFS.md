# From a watchlist to a practice block

In [Scout](http://127.0.0.1:8765/#forecast) choose Team Liquid, the fourth call, Morgan on Camille top. The screen opens on information available at the September 1 cutoff. Open **Check the draft** to inspect the earlier evidence. On February 27, in Game 4 against LYON, Liquid finished with Camille and Galio. [Morgan and Quid played them](https://gol.gg/game/stats/74855/page-fullstats/). [Liquid lost](https://gol.gg/game/stats/74855/page-game/). A pick belongs on the review queue if it could return. Its earlier result plays no part in that ranking.

At cutoff, the last local start for this player was 186 days old. The same role had recent support across 11 LCK, LPL and LEC teams and one LCS team. The [locked rule](RESERVE_PROTOCOL.md) predicted a later **player, champion and role**. It did not forecast a particular series, a pick number, a teammate, or a match result. The pairing with Galio and this Cloud9 example were chosen after inspecting the holdout. No claim is made about what Cloud9 actually knew or expected.

## Stop at turn 16

Select **Test in draft** and September 27, Game 2. The public draft shows Liquid first with Lee Sin, Ziggs and Nautilus. Cloud9 have Yunara, Lulu and Orianna. Game 1 picks are unavailable to both teams. History, player counts and roster choices stay frozen at the forecast date. A later champion, even one already used in these playoffs, adds no evidence to those estimates.

1. **Allow visible roles.** Neither opening has a complete assignment under the frozen player pools. Search all injective mappings of the three shown picks. Skip staff vetoes and require that every new assignment belongs to the lane catalog. Keep the union of all smallest repairs that leave a complete pair. This offers Tactical on Yunara bot and both Quid mid and Yeon bot on Ziggs. These permissions are explicit hypotheses. Neither hidden player assignments nor later matches participate.
2. **Include Camille.** With the displayed Jarvan IV fourth pick, the legal opposing pairs grow from 164 to 179. All 15 additions include Camille. A February combination reappears among them. Select Xin Zhao to ask what to do after the fourth pick Liquid actually saw. Try the historical two-champion close. Against Camille and Galio, 2 of 10 modeled last picks minimize the opposing check count to four. Ambessa and Gwen tie. This cannot establish which lane Cloud9 should take.
3. **Reveal actual finish.** The broadcast shows the [first six](https://www.youtube.com/watch?v=T_xCmDG0huA&t=197s), [Xin Zhao](https://www.youtube.com/watch?v=T_xCmDG0huA&t=240s), [Camille and Galio](https://www.youtube.com/watch?v=T_xCmDG0huA&t=290s) and [Cloud9's last pick](https://www.youtube.com/watch?v=T_xCmDG0huA&t=315s). The default model misses Jax. Thanatos has no Jax top game in the earlier joined Cloud9 archive. The coaches’ actual pool was broader. [Final assignments](https://gol.gg/game/stats/83244/page-fullstats/) · [Draft history](https://maisesports.com.br/en/teams/liquid/stats?aba=draft&serie=league-of-legends-lcs-summer-2026)
4. **Pause at Herald.** Make an exit call, step through the observed sequence and test a different call in practice. A chosen alternative has no observed outcome. Record the execution result and the objective owner separately. **Save drill & log** creates a local text file. Trial entries are in this tab's memory only.

## Film notes

These are original observations from the official LoL Esports Latinoamérica broadcast and a cross-check of the public [game clock and event log](https://gol.gg/game/stats/83244/page-timeline/). No broadcast footage is bundled. Each scene is a post-evaluation selection. The map is an abstract index of groups visible in the observer feed. Pins mark areas and can overlap. The reviewer has access to information a player may lack. No line of sight, comms, intention, unseen route or spell target is inferred. Gold is rounded to the broadcast display.

| Game clock | Broadcast | Observation |
| --- | --- | --- |
| 11:35 | [17:34](https://www.youtube.com/watch?v=T_xCmDG0huA&t=1054s) | Jax and Camille are in top lane with 17 seconds to the next dragon. |
| 11:40 | [17:39](https://www.youtube.com/watch?v=T_xCmDG0huA&t=1059s) | Lee Sin is also at the top wall. The event log puts the kill on Jax at 11:48. |
| 12:43 to 12:48 | [18:42](https://www.youtube.com/watch?v=T_xCmDG0huA&t=1122s) | Xin Zhao is at the dragon. Blaber takes Cloud Drake at 12:45, 57 seconds after the top death. |
| 15:46 | [21:45](https://www.youtube.com/watch?v=T_xCmDG0huA&t=1305s) | The Herald health bar reads 5,119. The teams are within about 300 gold. Galio and Lee Sin are by the pit. |
| 15:56 to 16:13 | [21:55](https://www.youtube.com/watch?v=T_xCmDG0huA&t=1315s) | Camille kills Orianna, Galio kills Lulu, then Xin Zhao, Yunara and Jax die. First to last loss takes 17 seconds. |
| 16:16 | [22:15](https://www.youtube.com/watch?v=T_xCmDG0huA&t=1335s) | The broadcast shows an ace and about a 2,900 gold deficit for Cloud9. The change includes all income. |

The exercise is to test an exit while accounting for the objective left behind. A single death top did not prevent a dragon take. At Herald the first loss preceded four more. Neither example identifies the effect of moving a player, playing Jax, or drafting this composition.

## Two archives and a control

The [2026 scouting test](RESERVE_FORECAST.md) uses ChainCC’s own 213 earlier LCS games. The draft lab uses 210 earlier games where LoL-Draft and ChainCC agree on teams, sides, bans, patch and both sets of picks. In these 420 team drafts, 415 have identical pick order, three only reorder picks inside a consecutive turn and two differ across turns. Earlier lab openings use LoL-Draft. The September and October replay track uses ChainCC separately. The 17 later Cloud9 games in five series carry no player-role labels or outcomes in the draft engine. Film annotations are separate and load only on entering Film room. A local reveal is a teaching device. The files in this build include the published results.

After observing that all 32 regional calls were one-offs, we restricted domestic priority to the same group. It found 11 hits. Choosing four at random per team from this restricted group averages 7.47 hits. The exact conditional reference counts every possible four-item draw within team and multiplies their generating polynomials. The tail from 13 up is 0.88% of these queues. This comparison was added after the reveal, treats the outcomes as fixed and samples a particular class of random queues. It gives no significance level for the regional rule and no fresh-patch forecast. The [2025 transport check](REPLICATION.md) found no advantage over a simpler foreign-only rule in aggregate.

Run the [source and forecast setup](RESERVE_FORECAST.md) first. Point the commands below at the same directory containing the pinned ChainCC files.

```sh
python3 tools/playoffs.py /tmp/metis-reserves > /tmp/metis-playoffs.json
cmp /tmp/metis-playoffs.json metis/open/playoffs.json
python3 -m metis.reserve_control /tmp/metis-reserves > /tmp/metis-control.json
cmp /tmp/metis-control.json metis/public/control.json
python3 -m unittest discover -s tests -p test_bridge.py -v
python3 -m unittest discover -s tests -p test_film.py -v
```
