# A finish worth rehearsing twice

**Worlds 2026, Karmine Corp vs Cloud9, game two.** A draft warning about [Vi](RELEASE.md) leads to a different question at dragon. Kalista and Wukong can threaten a combined finish. What would make a finish they rehearsed with two drakes fail on soul point?

## What we saw

These are separate readings of the official LoL Esports Latinoamérica observer feed. The links seek to the closest useful broadcast second. The game clock, kill display and the event logger can differ. No footage or frames are packaged.

| Game clock | Broadcast | Evidence |
| --- | --- | --- |
| 24:15–17 | [3:40:30](https://www.youtube.com/watch?v=iFmz2yFuQbw&t=13230s) and [3:40:32](https://www.youtube.com/watch?v=iFmz2yFuQbw&t=13232s) | Mid lane. Yike is low. The level-13 blue carry has a grounded label nearby. The banner credits Tactical’s Kalista with killing Vi. The event log places that kill at 24:16. |
| 33:50 | [3:50:04](https://www.youtube.com/watch?v=iFmz2yFuQbw&t=13804s) | C9 has three drakes, KC two. The Infernal contest can give C9 soul. Neither a reset nor conceding has zero cost. |
| 34:00 | [3:50:14](https://www.youtube.com/watch?v=iFmz2yFuQbw&t=13814s) | Several players meet at the mouth of the pit. The visible drake health is about 4,085. |
| 34:05 | [3:50:19](https://www.youtube.com/watch?v=iFmz2yFuQbw&t=13819s) | The objective shows **3,716**. The level-15 red jungler is resurrecting near the entrance. A resurrection gives no takedown. Its start time, remaining time, exact position and Smite readiness are unknown. |
| 34:07–08 | [3:50:21](https://www.youtube.com/watch?v=iFmz2yFuQbw&t=13821s) and [3:50:23](https://www.youtube.com/watch?v=iFmz2yFuQbw&t=13823s) | A resurrection label is still present in the earlier frame. Yike reappears at the pit in the later one. The dragon bar still shows 3,716 in these samples. We make no interpolation. |
| 34:09 | [3:50:24](https://www.youtube.com/watch?v=iFmz2yFuQbw&t=13824s) | The feed announces a shutdown on Tactical. The [event timeline](https://gol.gg/game/stats/83599/page-timeline/) gives the same whole second to Tactical’s death and Thanatos killing Kyeahoo. Drop any future Rend from a finish. These timestamps do not resolve the order of spell effects. |
| 34:16–21 | [3:50:31](https://www.youtube.com/watch?v=iFmz2yFuQbw&t=13831s) and [3:50:36](https://www.youtube.com/watch?v=iFmz2yFuQbw&t=13836s) | The objective shows about **1,802**. Then the banner and kill feed show Vi stealing Infernal. The log credits Yike at 34:17. The two teams reach three drakes each. No specific spell or damage value is inferred from last-hit credit. |

A [secondary recap](https://news.zhibo8.com/game/2026-10-16/6ad0568815502native.htm) helped locate the two fights. It suggests that opposing stasis prevented a revive. It also describes a clean five-kill fight, which conflicts with the Kyeahoo kill in the event list and broadcast. We do not score the stasis story, infer comms, or claim that a different decision wins. The observers in these clips can see things players cannot. The later draft and film were consulted **after** scoring the scouting study.

## The 496 HP exercise

Use [Worlds patch 26.20](https://www.leagueoflegends.com/en-us/news/game-updates/league-of-legends-patch-26-20-notes/). [Riot’s season update](https://www.leagueoflegends.com/en-us/news/game-updates/patch-26-1-notes/) specifies that the drake reduces damage by 15%, 30% and 45% at one, two and three prior drakes respectively. True damage such as the pet and Smite stays outside that reduction. The Smite tiers are 600, 1,000 and 1,400. A high player level does not establish tier, charge or range.

Consider the same health, target defenses, damage sources, range and time in both trials. Begin at the displayed 3,716. For a **constructed edge case** assume full Smite ready, no other true damage and just enough ordinary physical and magic damage to kill with two drakes. The eligible portion would have to remove 2,316 HP. That number is a requirement. No source says Cloud9 delivered it.

With three drakes the same actions remove 55/70 of that portion. The residual after Smite is about **496 HP**, assuming C9 gets all its damage through. This could be enough room for Vi. To cover the difference, the two-drake calibration needs 2,316 × 70/55 ≈ 2,947.64 eligible damage, or **2,948 whole units**. The increase required on the affected portion is 27.27% before whole-unit rounding. Changing true damage, the dragon level, stacks, armor or available players changes the answer. Include any controlled pet damage under other true damage. Never apply the ratio to the entire health change indiscriminately.

1. Let `H` be the sampled health, `T` confirmed non-Smite true damage, `S` allied Smite, `D` net physical and magic damage from a two-drake test. D includes the optional final Rend `R`. Use post-mitigation measurements, with the drake's 30% reduction already applied. For a controlled test, record the same burst against a sufficiently healthy target so overkill does not censor D.
2. At three prior drakes, subtract `T + S + 11D/14`. Clamp the health display at zero. Missing the carry removes R. Other missed hits from that player must also be removed by staff. These are discrete scenarios, not a DPS curve or a reconstruction from on-screen health differences.
3. At 34:16 the archived carry is down. Do not credit a new Rend. With full Smite available, at least 402 additional landed damage is required at 1,802 HP. Nothing in the film certifies either jungler's Smite charge or denies another opponent’s burst.
4. [Guardian Angel](https://wiki.leagueoflegends.com/en-us/Guardian_Angel) has a four-second resurrection from the **trigger**. A frame during the effect does not buy four new seconds. The [resurrection rule](https://wiki.leagueoflegends.com/en-us/Resuscitate) also matters for Renata’s Bailout. The jungler returning to play, reaching Smite range, seeing the monster and having Smite available are separate facts. [Ordinary stuns and knockups do not exclude Smite](https://wiki.leagueoflegends.com/en-us/Summoner_spells).
5. [Rend](https://wiki.leagueoflegends.com/en-us/Kalista) deals half damage to epic monsters. Against the soul-point drake this leaves 27.5% of nominal damage before armor if no other modifiers apply. A two-drake measurement includes the epic penalty already. Do not apply it twice. We cannot recover spear count, effective armor, spell availability or reach from a final inventory. There is no automatic credit for a Kalista pick.

### Give Vi one reply

A lethal total can still offer a response. In the stress test, the only rival action is **one ready Smite**, with a chosen threshold `E`. Give C9 the setup damage, then let the opponent act before each finishing action and after the last. A positive residual at or below E is a witness of exposure. If setup alone killed the target, the intervening states are unknown and we abstain. Equal numbers are unsafe. There is no priority assumption for simultaneous packets.

With equal Smite tiers, a necessary allied Smite last must start in enemy Smite range. A simple knockup cannot guarantee that finish. For the alternate order, reserve R from D, use Smite first, and require the HP entering Rend to be **strictly** above E.

```text
H − T − S − (D − R) × 11/14 > E
H − T − S − D × 11/14 ≤ 0
```

For the 2,948 example with both Smites at 1,400 this requires R of at least **1,783 two-drake units**. The split at 1,782 still offers a viable enemy Smite. The split at 1,783 clears this single check with less than one HP of spare damage. This is a mathematical boundary. We have no evidence Kalista can supply it in this position. A different enemy spell, a fraction of a second, display rounding or a missed hit could invalidate it. Never infer that a reverse cast order is a sound competitive play. The test gives the staff a reason to measure the packet or assign someone to keep Vi out.

### How much error can the call survive?

Hold the order fixed across the whole test. Let P be setup plus every hit before the final one, F the final hit, E the ready enemy Smite and H the starting health. The last handoff has the least remaining HP before the finish. Damage only decreases health. No intermediate reply is possible and the final hit is lethal exactly when **P + E < H ≤ P + F**. We check each possible finishing action, including the first cast if it kills alone. We give no credit for an already lethal setup.

This interval has a coaching consequence. A final packet no larger than E has no such interval. More early damage shifts both endpoints together. Only a larger last packet or a weaker reply can widen the interval, given fixed access. Denying access also changes the problem. For a required Smite last at equal tiers **there is no safe starting HP against this opponent**. This holds even with the rest of the setup going perfectly.

At D = 2,948 and R = 1,783 with Smite first, the allowable real-valued interval is approximately (3,715.36, 3,716.29]. That leaves exactly one whole HP value.

| Starting HP | After allied Smite | If Vi waits for Rend | Verdict |
| --- | --- | --- | --- |
| 3,715 | 1,399.64 | Lethal | Vi can already take it |
| 3,716 | 1,400.64 | Lethal | Passes the specified test |
| 3,717 | 1,401.64 | 0.71 HP left | Short |

In particular, **one extra point of early true damage** at 3,716 produces the first row. It makes this exact line worse. This is a stress case chosen after examining the equation. We cannot time actions to one HP or infer an observer’s uncertainty from these figures.

To ask for a margin of ±u, use H+u for total damage and H−u for the enemy’s threshold. The smallest two-drake total is the ceiling of (H+u−T−S) × 14/11. At that total the most eligible damage we can spend before Smite is the greatest integer strictly below (H−u−T−S−E) × 14/11. The rest must arrive in the final Rend. When the latter expression is nonpositive there is no such split. For ±50 the minimum measured two-drake amount is 3,012 with 1,910 of that in one Rend. Treat both numbers as targets to reject if a controlled measurement cannot achieve them. Spear buildup, total damage and time to cast are linked in play.

Open **Test the finish → Add 632 damage → Try a 1,783 Rend instead → Test a 1 HP change**. Set **±50** and **Try those inputs** to see the two endpoints pass, then change to **±100** to break them again. These are sensitivity ranges only. No model has estimated the distribution of HP error. The staff sheet carries the theoretical HP range, the actual decision and blank trial records.

[The model](../metis/secure.py) uses integer fourteenths. [Independent tests](../tests/test_secure.py) compare with rational arithmetic, insert the hostile response at each boundary, search every integer split for representative setups, exercise both sides of every calculated interval and show that reducing either minimum by one loses an endpoint.

```sh
python3 -m unittest discover -s tests -p 'test_secure.py'
```

## Run the practice

At a common setup with the same health, assign Blaber to call the finish and Tactical to report whether he has a measured Rend. Give a separate teammate responsibility for outside access. Keep the opposing player’s approach hidden from the caller until the normal cue. Do not assume enemy Smite is disabled by a knockup. First test Vi still denied, then Vi returning with a ready charge. Repeat with the carry displaced. Alternate the order across blocks. Log the first moment of opponent access, the last action, whether access overlapped lethal range, the change of call, objective ownership and deaths before the reset. Score the validity of the call separately from the last hit.

With a short block start with the dangerous branch, a returning Vi and no carry burst. If practice runs on a different patch, label the result separately and check current rules before a staff recommendation. Riot describes [multiplayer Practice Tool](https://www.leagueoflegends.com/en-us/news/game-updates/patch-25-s1-1-notes/). These are proposed experiments. No team session, reaction measurement or proof of tactical advantage is represented.
