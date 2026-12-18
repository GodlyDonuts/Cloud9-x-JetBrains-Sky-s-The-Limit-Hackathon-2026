# Different champions, familiar work

**Cloud9 vs Team Liquid, June 13, game 3.** Before turn 17, neither proposed closing pair had appeared together against Liquid in the earlier archive. The two zeros hide different problems. Under the current kit assumptions, **14 of 45 earlier fives** could supply every tested river assignment. Only **one of 45** could cover every side-pressure assignment. That lineup was Dignitas with Renekton, Pantheon, Taliyah, Aphelios and Thresh. Liquid had already drafted Neeko and Ezreal together into that five.

The immediate coaching question is whether Blaber can leave the bot wave when APA also needs to move. Rehearse the delayed release before spending a full session on the proposed surprise. This recommendation is a proposed experiment. No scrim outcomes have been entered.

## Reproduce the decision

1. Open Evidence on the default draft. Choose **Side pressure**. The colored wires show one simultaneous assignment for each team. K’Sante is on side, Pantheon and Twisted Fate rotate, and Lulu disengages. Renekton, Pantheon, Taliyah and Thresh can cover the same four tasks under the tags. The two unlit bot carries have no requested job in this example.
2. Use **Review the bot wave**. The [recording](https://www.youtube.com/watch?v=pLKTXdN6a2Y&t=962s) shows a low-health FBI channeling at 10:18, eXyu’s Pantheon under the bottom outer turret at 10:21 and Photon and Morgan top at 10:27. At 10:32, Josedeodo and Yeon are at dragon with CoreJJ nearby. Quid is visible in river at 10:35 with Yeon channeling. The [event timeline](https://gol.gg/game/stats/74232/page-timeline/) credits Liquid’s jungler at 10:42. The take appears on the broadcast by 10:43. These are hand-checked observations at game-clock times from a February 9 UTC game, February 8 local time. No media is included. Vision, communication and alternative choices remain unknown.
3. Hold out the jungler. Six demands fall to two. Eight earlier fives can supply both of those, including four with neither closing pick and at most two shared champions. The historical fives keep all their jobs. The increased count means a **weaker** proposal is easier to match. Mid unavailable also leaves two demands. Neither result claims that a player actually arrived late. These perturbations were added after inspecting the first comparison.
4. Reset, then **Rehearse this test**. The chosen jobs take 15 minutes in Practice. Repeat the same wave and vision conditions with a player on cover. Reject a double assignment or an unannounced late arrival. Releasing the slot restores the ordinary optimizer. The assignment changes only the planned practice, and stays local to this session.

| June 13 game three | River collapse | Side pressure |
|---|---:|---:|
| Proposed picks | Malphite + Wukong | K’Sante + Pantheon |
| Earlier exact closes / eligible turns | 0 / 10 | 0 / 5 |
| Earlier fives with at least the same capabilities | 14 / 45 | 1 / 45 |
| Identical job menu | 1 / 45 | 0 / 45 |
| Different champions, same or more options | 10 / 39 | 0 / 38 |
| Both champions open in historical draft, same or more options | 2 / 10 | 0 / 5 |
| Both open and different champions, same or more options | 0 / 8 | 0 / 5 |
| Smallest set of tests exposing every earlier lineup with a gap | 4 | 1 |

“Different champions” excludes both closing champions and requires at most two shared picks across the full five. It matters here. The Dignitas example includes Pantheon. Tightening this filter removes the one full side comparison. A request for two movers alone already rules out every older five meeting the different-champions condition. Reduce the limit from two people per duty to one, and two of those 38 fives can cover all the remaining options. The test measures both redundancy and type of job.

## Comparison over all first-seat windows

The [frozen descriptive design](REPERTOIRE_PROTOCOL.md) calls for 43 Cloud9 first-seat windows across 23 series. The usual regular archive selector returns 37. Six more come from the separate [playoff replays](PLAYOFFS.md). An initial development run used the regular selector alone. The complete calculation below restores all six as specified and keeps their prior archive fixed. No new labels or game outcomes were used to revise the test.

| Stage | Routes | Drafts | Series |
|---|---:|---:|---:|
| A proposed pair of routes | 24 | 12 | 10 |
| Qualifying simultaneous jobs | 21 | 12 | 10 |
| Exact pair unseen in any slot with at least five eligible turns | 15 | 10 | 8 |
| Same subgroup with a valid request | 13 | 9 | 7 |
| At least one different earlier five covers everything | 7 | 7 | 7 |
| No different earlier five covers everything | 6 | 6 | 4 |
| No earlier five covers everything even allowing overlapping champions | 4 | 4 | 3 |

The other 31 openings lack a role-complete finish inside the pools, 27 for the opponent and four for Cloud9. Three proposed side routes have no fast mover left outside the reserved solo. Two of these fall within the unseen subgroup. Across the 24 routes, 1,038 earlier opposing lineups joined to their published role maps, with no missing or contradictory record. Repeated comparisons can share a lineup. The primary result covers four of seven river and three of six side proposals in the scorable subgroup. The other six scorable cases remain visible in **How it works → Audit all first-seat drafts**. Route, draft and series counts overlap across rows.

| Maximum people per duty | Earlier different five covering every request | Also exactly the same request set | Covered with both closers originally available |
|---|---:|---:|---:|
| 1 | 13 / 13 | 11 / 13 | 10 / 13 |
| 2, primary | 7 / 13 | 4 / 13 | 6 / 13 |
| 5 | 6 / 13 | 4 / 13 | 5 / 13 |

The last two columns independently refine the first. All three apply the different-champions filter. “Available” requires the studied opponent to have second selection, both closers unpicked and unbanned through turn 16 and neither locked by a previous game. An earlier lineup drafted on the other side of the table still counts toward an opponent's experience in the first two columns.

## Why a small set of tests works

A request is a vector of simultaneous duty counts. For the river, require an engage and count backline access, holding the front and area threat. For side pressure, reserve a tagged solo in top or mid and require a rotation. Count clear and disengage in the remaining four. On the proposed lineup the solo is fixed. Each older lineup may choose a legal side player afresh on each test. Any other position may handle an available job. Only one job is allowed per player in a test. The rest may stay idle.

For each champion, extend every staffing vector that was feasible before adding that champion. Either leave them idle or add exactly one of their eligible duties. Vectors with the same counts have the same remaining people, so keep one assignment per vector. A prior lineup matches if its set contains every proposed request. Exact equality is a more restrictive question. If a request fails with a particular solo, there is a group of duties requiring more distinct players than its eligible champions. The interface gives a shortage for each legal solo or reports the absence of one.

Each request eliminates a particular set of older fives. Find the smallest number of requests whose union eliminates every five missing any capability. Use an exact recursion over the set of still-undistinguished historical fives. Choose one with few alternatives, try every undominated request against it, then solve the smaller problem. On ties prefer fewer assigned people, then a fixed index order. A star in the selector marks one of these tests. Only the four river tests together expose all the differences here. The side test that combines two rotations and a disengage suffices alone. Individual tests are alternatives. The starred list is computed on the full earlier archive before applying a screen filter.

## Limits and reproduction

A solved assignment comes from tag assumptions. In particular, a movement tag omits destination, range, cooldown, opportunity cost and execution time. The test is silent on whether a team made those calls, obtained an advantage or remembers a strategy. It also leaves out defensive replies. The earlier selection process saw the same archive. These results challenge an absolute novelty claim under a specific model and carry no predictive credit. The Dignitas clip was located afterward and illustrates one practical objection.

```sh
python3 -m metis.repertoire > /tmp/metis-repertoire.json
python3 -m unittest discover -s tests -p test_repertoire.py -v
```

[Implementation](../metis/repertoire.py) · [Exhaustive assignment and set-cover checks](../tests/test_repertoire.py) · [Earlier draft and role licenses](../metis/open/NOTICE.md)

The calculations adapt LoL-Draft v2026.08 by DeusExMachina1993 and Leaguepedia contributors under CC BY-SA 4.0 and the 2026 ChainCC role export under CC BY 4.0. The data adaptations carry the [CC BY-SA 4.0 license](https://creativecommons.org/licenses/by-sa/4.0/).
