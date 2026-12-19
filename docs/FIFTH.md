# The fifth pair

**Ask Yeon and CoreJJ about the one Skarner game.** They played it on Josedeodo’s team. If staff take it seriously, prepare a fifth top and jungle pairing for the Annie opening. If time only permits four, test whether Blaber can start independently on Lillia. Neither a previous start nor a map result settles the question.

## The decision

Use the [December rehearsal](RELAY.md). The 2027 roster assignments, public 2026 starts and the first ten turns of June 13 game three coexist only in this exercise. The earlier twenty picks stay locked. Cloud9 has Lulu and Yunara. Liquid has Neeko and Viktor. Take Annie at 11 instead of the recorded Twisted Fate. Play for a five-person river contest. This is an alternate line after the [Sejuani attack](BAN_PRESSURE.md).

**Before Liquid acts, how few top and jungle assignments can staff prepare and still have a role-complete river plan?** A pair means a specific champion for Frog and one for Blaber, alongside Loki on Annie, Yeon on Yunara and CoreJJ on Lulu. One assignment may require many repetitions. No workload conversion is assumed.

1. Select the prepared pairs before turn 12.
2. Liquid picks at 12 and bans at 13. Cloud9 bans at 14. Liquid bans at 15. Cloud9 bans at 16. Either side can ban any unspent champion.
3. On each role-completable Liquid fourth pick at 17, select one prepared pair at 18–19. It must leave a possible Liquid fifth at 20 and pass against **every** such choice. One cannot wait to see the last name.
4. A pass needs at least two ways to start and one zone of control. Then Cloud9 must have more starts than Liquid has resets, or more ways to reach the back line than Liquid has anchors. No extra credit for the margin. Jobs come from the [role model](WAVE.md). They describe assumed independent actions, without simulating spells, damage, cooldowns, wave states or what either club is likely to play.

The [solver](../metis/public/fifth-solver.js) builds the role products from player evidence. [The live draft](../metis/fifth.py) checks that the assigned roles exhaust the actual flexible completions. Both teams normally require two public starts in role. Here Poppy gets both opposing roles explicitly, including the possibility of starting with a pin. Give Xin Zhao and K’Sante initiation alongside peel. Jax and Ambessa may initiate. These are contestable assumptions. The champion availability list follows 26.11. Ability labels have no patch-specific calibration.

## Two overlooked games

- [May 10, Liquid vs LYON, game two](https://gol.gg/game/stats/77748/page-fullstats/). Josedeodo played Skarner on 26.09. Yeon played Caitlyn and CoreJJ played Neeko. It was a win. The game supports putting Skarner on a review list. It supplies no evidence that the player would take him fourth on this board. He had two more recorded starts in the separate 2025 sample.
- [October 15, Cloud9 vs Karmine Corp, game five](https://gol.gg/game/stats/83602/page-game/). Blaber played Lillia against Trundle in a Worlds play-in loss on 26.20. He had seven starts in the older sample. This was after June. Test whether Swirlseed can deliver a usable mark and [Lilting Lullaby](https://www.leagueoflegends.com/en-us/champions/lillia/) without another teammate committing first. An opportunity to follow a Kennen engage does not buy a second independent entry.

We screened all 21 unapproved Liquid role assignments with precisely one 2026 start still available. Skarner alone kills the four-pair answer. All other 20 can be admitted **together** while keeping the original six solutions. Among 16 Cloud9 one-start permissions, only Lillia restores four against that Skarner change. All other 15 together fail. These statements hold on this opening under the other baseline rules. Josedeodo’s one Poppy game was already admitted. Morgan’s Poppy evidence is from an earlier season.

| Assumptions | Eligible C9 pairs | Sets of four | Passing sets of four | Minimum |
|---|---:|---:|---:|---:|
| Initial | 126 | 10,009,125 | 6 | 4 |
| Give Liquid Skarner | 126 | 10,009,125 | 0 | 5 |
| Also give Cloud9 Lillia | 139 | 14,891,626 | 6 | 4 |
| Also remove K’Sante’s independent start | 137 | 14,043,870 | 0 | 5 |

The initial six pair K’Sante with Nidalee and match Gnar, Jax and Kennen to Ambessa, Malphite and Skarner in any order. Each needs **Blaber’s Skarner**. Under the two one-game exceptions replace Skarner with Lillia. Before spending practice time, notice that Kennen/Lillia had zero co-starts in the primary sample. Frog’s four Kennen starts were at Challengers level. The senior filter excludes LCKC and CBLOL Promotion. Admitting Josedeodo’s earlier Nidalee gives Liquid another way to take a pair. Turn those assumptions on separately or together.

## A counter a coach can play

Start with Gnar/Malphite, Jax/Ambessa, K’Sante/Nidalee and Kennen/Skarner. Liquid can take Gnar, ban Jax, ban K’Sante and take Skarner. If Cloud9 bans Skarner, the same pair is gone. If Cloud9 bans K’Sante before Liquid does, Liquid has a spare ban. At least one of Corki, Ezreal and Senna remains for bot even if Cloud9 spends both bans there. Every one of the six sets has this type of counter, with a different order if required. This is a legal adversarial sequence, without a prediction of team preference.

To preserve all four, the search selects **Jayce/Wukong** as an extra assignment. It optimizes within a sufficient family. Keep the most existing pairs, then the most pairs with two senior starts in both roles, then the most pairs with reach, then the most senior starts summed over players, then the smallest sum of squared pair totals. Ties retain the first encountered in the ordered dynamic program. It sees no results, co-start counts or match identities. That distinction matters when comparing the calculated assignment with real drafts.

## Give the coach a different fifth

With the Skarner exception active, **Swap pair** holds all four assignments fixed. Each cell in the two-new-champions section supplies ten distinct champions across five pairs, preserves three protected rows and passes the ordered draft check. The first four can be any of the six original sets. With the original ban policy, eight tops and five junglers give 40 certified alternatives. Other constructions have not been ruled out.

Of those 40, 37 had a recorded co-start before June 13. Four had the entire five in role in the filtered 2026 sample. Gwen/Naafiri, Renekton/Naafiri and Vayne/Wukong each had one. Jayce/Wukong had two. If the only criterion were previous games for top and jungle, Renekton/Wukong would lead this table with 83, compared with 21 for Jayce/Wukong. There were no earlier examples of the entire five with Renekton/Wukong in this sample. These counts inform practice planning after the roster search, without measuring matchup quality.

Selecting a cell replays the same denial sequence. An edit to Cloud9’s bans can still lose the assignment. Rebuilding restores the stated Cloud9 policy and keeps legal Liquid edits. The single-file and served editions carry the selected pair through reload, the map, the journal and the coach sheet. The client cross-check restores 2,244 selectable positions over 48 combinations of starting set and role assumptions, including the reuse options below. Each list is compared with an independent enumeration.

## Can the coach keep Kennen?

The film imposed ten distinct champions across five practice assignments. This is a sufficient construction. A champion can appear in two different rehearsals while still appearing just once in the draft that gets played.

For each Liquid third and fourth pick, look for **three** replies that do not share a champion with one another. Each reply must pass every remaining last pick and leave at least three legal endings after Cloud9’s target bans. Two Liquid bans can remove at most two of these replies. Each remaining reply leaves at least one ending. Crucially, we can pick a *different triple* for each opposing pick order. This is the extra test in [the client](../metis/public/fifth-solver.js). The Python check starts with the four and checks which rows absolutely have to be disjoint from the fifth.

For the fixed Skarner case and prescribed Cloud9 bans, the [Kotlin replay](../tools/Reuse.kt) tries every eligible pair outside the fixed four. It rebuilds legal roles and enumerates 502,320 ordered histories through turn 16. Grouping by Liquid’s third pick and the set of banned names that occur in a supported role, then expanding the remaining fourth picks, gives 171,000 positions. All six starting sets share those positions. The verifier intersects the still-possible additions whenever none of the original four works. A position with no legal last pick cannot certify a reply.

**Each set admits exactly 45 additions under that policy.** The 40 disjoint options remain. Reuse the top who lost Skarner and give Blaber Naafiri, Poppy, Sejuani, Vi or Wukong. In the opening on screen that means Kennen. The other starting sets can call for Jax or Gnar. This extends the original construction. It does not change the minimum of five or rerank the choice in the film.

| Annie can only follow on the shown line | Original four still usable | From the 40 | From the five reusing Kennen | Pairs outside the 45 that cover this line |
| --- | ---: | ---: | ---: | ---: |
| Take Gnar, ban Jax and K’Sante, take Skarner | 0 | 0 | 5 | 8 |
| Ban Kennen in place of K’Sante | 0 | 0 | 0 | 13 |

Cloud9 bans Xin Zhao and Pantheon. Both positions leave Corki, Ezreal and Senna. **The second line is a one-edit counterexample.** K’Sante and Nidalee are free, but only K’Sante has initiation credit. K’Sante and Wukong can answer the position in isolation. That pair cannot serve as the only addition to these four across all the normal draft branches. In practice, try Kennen first and Wukong first on the first line with Annie held back. If Kennen is denied, call off that drill or explicitly prepare a different response. The draft model alone cannot say whether Kennen can actually force the first reaction. All four of Frog’s Kennen starts in this sample were in Challengers.

[Reproduce the independent replay](WORKFLOW.md#reproduce-the-kotlin-replay).

## The same five appeared twice

The primary 2026 archive contains 67 Jayce top/Wukong jungle sides and 97 Wukong jungle/Annie mid sides. Four overlap. Six Jayce/Wukong sides had Lulu. A claim that Jayce/Wukong always needed an engage support came from looking at too narrow a player sample. More importantly, the **entire proposed team** appeared twice. Both opponents had Viktor mid. Both games were second maps in EWC qualifiers. Both teams using the five held a lead at ten and at fifteen minutes.

| At 15 minutes, gold vs opposite role | [LYON vs Shopify, April 14](https://gol.gg/game/stats/78154/page-fullstats/) | [Nongshim vs Hanwha Life, May 25](https://gol.gg/game/stats/78578/page-fullstats/) |
|---|---:|---:|
| Jayce | +385 | +387 |
| Wukong | +1,145 | −602 |
| Annie | +400 | −535 |
| Yunara | +1,196 | +2,257 |
| Lulu | +329 | +428 |
| Team | +3,455 | +1,935 |
| Map | Won | Lost |

The summands come from the ChainCC joins below. The links independently identify results and team composition. The jungler and mid laner who have to start the fight are +1,545 in the first game and −1,137 in the second. These are different teams, patches, gold totals and opposing drafts. The records cannot locate the first cast or explain the results. Neither shows the modeled Liquid answer. The comparison was found after the search.

**Practice use.** Hold terrain, waves, vision, resources and Gnar form fixed within a pair of trials. Let Annie force a visible response from a carry or its screen while Wukong holds. Reverse their jobs. Require a safe entry for Yunara after each. If Annie only layers onto Wukong, count one path. Repeat with a rich carry and both entry players behind, then with Annie Flash spent. Keep unobserved casts unknown. Look for a repeatable decision to delay or give the objective. If Annie’s start is removed in the complete model, even an unrestricted pairing list loses its guarantee on eight of 26 third picks under the Skarner rules. Those are Corki, Ezreal, Gragas, K’Sante, Maokai, Poppy, Senna and Xin Zhao.

## Rebuild around precedent

If staff can start over, require the weakest pair to have as many prior co-starts as possible, then maximize the weakest prior count on 26.11. Use reported champion roles together on one side, any club, strictly before June 13 UTC. Keep the December player permissions fixed. This is a check on how much precedent a coach can demand. It is neither a June prediction nor a measure of matchup quality.

| Top and jungle | Prior | Prior on 26.11 | Prior with Annie mid | Example on 26.11 |
|---|---:|---:|---:|---|
| Ambessa / Wukong | 70 | 1 | 7 | Invokers · June 4 · LOLTMNT01_396223 |
| Gnar / Skarner | 46 | 5 | 3 | Dplus Kia · June 7 · LOLTMNT01_398297 |
| **Jax / Vi** | **26** | **1** | **0** | Weibo Gaming Youth Team · June 9 · LOLTMNT01_399710 |
| Jayce / Xin Zhao | 73 | 5 | 6 | HANJIN BRION · June 6 · LOLTMNT01_397929 |
| K’Sante / Naafiri | 40 | 8 | 7 | Vivo Keyd Stars Academy · June 1 · LOLTMNT01_394559 |

**Every one of the 32 settings allows these same five.** Keep Xin Zhao open for either team. Ban Pantheon at 14 when available, then use an unused name outside both relevant pools at 16. Substitute another such name at 14 if necessary. This certificate concerns coverage. In a real draft a staff may have a preferred ban, and giving a slot no tactical value is a cost.

**Why 26 is the limit even with unlimited practice.** Liquid picks K’Sante, bans Ambessa and bans Gnar. If Cloud9 removed Gnar first, Liquid uses an unused neutral ban. If Xin Zhao is available, Liquid takes him. Otherwise one of Maokai and Poppy is still live. At least one of the three bot endings survives. Of the eligible assignments with 26 or more prior co-starts only Jax/Vi can pass against that choice. Jax/Xin Zhao is gone either way. Jax/Vi has one prior patch game, in a youth league. Requiring a second on patch at the same overall threshold kills the plan. Requiring that every complete five has appeared even once in the entire year also fails.

The browser computes an upper bound by allowing Liquid two bans on top champions after K’Sante. It gives Cloud9 advance knowledge of both bans, tests all subsets of the three reset junglers it can deny and even allows its favorite bot ending. It compares the best surviving minimum with a feasible five under the strict role and credit assumptions. Equality certifies optimality across all possible plans at that evidence threshold. The [independent checker](../tools/verify_fifth.py) works through the specific Xin Zhao dilemma above. In the expanded sample missing team IDs count toward prior appearances. The floor then rises to 27. Jax/Vi remains necessary. The added match was TQ DURPA KASHLQ vs The Secret Club, EBL, February 25, LOLTMNT06_167142. Neither count means anyone has used the pair effectively against Liquid.

## Why the minimum is exact

1. **Take two and ban two.** A four-pair plan must have at least two rows whose top is available to Liquid. Otherwise take Maokai, ban Kennen and the only shared top, then threaten Gragas, Poppy and K’Sante. Each has two resets, two anchors and three possible bot endings. If that only top is K’Sante, take K’Sante instead, ban Kennen and Pantheon and threaten Maokai, Poppy and Xin Zhao. Removing Pantheon matters because Xin supplies a reset without a second anchor. The verifier checks every surviving row against these forks. If a target was already removed, use a neutral substitute. Cloud9 cannot remove three fourths or three bot endings with its two bans. Three prepared rows are never enough because Liquid can steal a top and ban the other two.
2. **Rule out exposed junglers.** With at least two shared top rows, any shared jungler is fatal. Liquid can take a top from another row at 12, ban the other two rows and take this jungler at 17. If Cloud9 preempts the steal it removes its own row. A legal alternative jungler and bot remain. Only 43 of 126 original assignments survive this test.
3. **Cut the reduced space.** Among 123,410 remaining sets of four, take K’Sante and consider the three reset junglers above. If two bans can hit every row capable of beating even one of these threats, reject the set. That leaves 252. Next try every available top and two more removals. Six survive. With Skarner added to Liquid the reset test alone rejects all 27,405 sets that survive the first cut.
4. **Certify every positive.** For each ordered Liquid third and fourth before bans, require at least three disjoint pairs, each winning against every possible last and preserving at least three endings after the two planned Cloud9 bans. Two Liquid bans can eliminate at most two disjoint rows and cannot remove all three endings. This sufficient test resolves every surviving four. The solver throws on an unresolved candidate. The continuity policy bans Xin Zhao, then Pantheon, substituting a fresh unused neutral whenever needed.
5. **Construct five.** The dynamic program processes one top at a time. Track occupied junglers, the Ambessa cross-role collision, the number selected and up to three pairs with three starts that a two-reset opponent cannot steal. Count prefixes and keep the highest-ranked representative of each state. Any single-reset opponent leaves at least one of five disjoint pairs with two starts. A double reset leaves at least one of the three protected pairs. The program checks the selected set against all orders. At baseline it counts 367,440 sets in this sufficient family. There can be other winning fives. The minimum size follows from the separate four-pair proof.

### Why a different one-game Cloud9 pick cannot rescue four

Give Cloud9 all 15 other one-offs. There are now 205 eligible pairs. Two rows sharing a champion that Liquid can pick lose immediately. A shared top and a shared jungler on different rows also lose to two steals and two bans. Liquid can always complete those attacks.

Start with Maokai and threaten Gragas, Poppy or K’Sante. Any relevant row needs three starts. If no relevant jungle can be stolen, ban Ambessa and Malphite. If a shared jungler occurs with an unshared top, other relevant tops cannot be shared. Ban Kennen and Galio. If both can be stolen on the same row, all other qualifying rows must use Malphite. Ban Malphite and one member of the shared row. The only such row with both members protected by the three threats is K’Sante/Poppy.

Against that exception, start with K’Sante and threaten Maokai, Poppy or Xin Zhao. All other rows avoid both Liquid pools. Of those, only Galio or Kennen paired with Malphite or Kha’Zix can answer even one threat. Ban those two junglers. This proof also holds when Lillia is admitted without an independent start. The [checker](../tools/verify_fifth.py) checks these row identities explicitly.

## Data and reproduction

The [2026 public joins](../tools/first_contact.py) use [ChainCC](https://chaincc.lol/free/data), accessed December 17, under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We retained 9,501 of 9,966 game IDs, 5,528 before June 13 including 261 on 26.11. All ten roles must agree with both teams’ selections. The join checks date, league, split, patch, opponents, complete positions, results and draft coherence. A missing persistent club ID excludes 461 games. The sensitivity run keys these sides only within their game and admits 9,962 games, 5,788 before June 13 including 271 on 26.11. Four fail other validation. Gold is reported only when all ten role differences reconcile to both teams. Counts are descriptive. Patches, regions, academy and qualifier games differ. Dates, games and credit choices here were examined retrospectively.

The role starts, starter definitions and reference dates stay visible in the rehearsal. [Art and data credits](../metis/open/NOTICE.md). No GRID data, private notes, actual coaching feedback or outcome labels enter the optimization.

```sh
python3 -m unittest discover -s tests -p test_fifth.py -v
python3 -m tools.verify_fifth --all --client
# Optional public rejoin using pinned 2026 files from RESERVE_FORECAST.md
python3 -m tools.first_contact /tmp/metis-overseas
```

The application needs no Node installation. The optional client comparison uses Node 22+. The full cross-check enumerates 24,517,080 turn-12 and Liquid-ban histories across plans and settings, including overlapping histories. It expands legal opponent ban names, groups equivalent sets for the later turns and tests one fixed reply before the last. It compares all passing fours and the sufficient five-family sizes to a separate set enumerator, with two different co-start filters. Counts describe logical cases under the model. They are neither unique historical games nor a probability distribution.
