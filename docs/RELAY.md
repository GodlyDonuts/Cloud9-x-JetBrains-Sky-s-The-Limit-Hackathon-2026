# Two players changed sides

**A December staff exercise.** Take the first ten turns of the June 13 Cloud9–Liquid game three, including the twenty picks already lost to Fearless. Keep the 26.11 roster of released champions. Which third pick, if any, can leave Cloud9 two different plans after Liquid has committed four picks? What changes when the old opponents in bot lane are now the players you have to coach?

This is a deliberately mixed-date counterfactual. It uses observations **after** the game, including the rest of 2026 in the source tables. It says nothing about what a June coach could have known, whether these teams will meet, the rules or map in 2027, or the odds of winning. The [historical test](CHALLENGE.md) is separate.

## Whose hands are on the controls?

Role order is top, jungle, mid, bot and support. We used the club listings on December 18 UTC, [Cloud9](https://cloud9.gg/teams/league-of-legends/) and [Team Liquid](https://teamliquid.com/games/league/lcs). The [Cloud9 transfer report](https://www.invenglobal.com/articles/29341/yeon-joins-cloud9-with-corejj-and-frog-for-2027-lcs-season) and [Liquid registrations](https://erift.gg/news/fbi-ackerman-team-liquid-lcs-2027-gcd) give context for the changes. Staff should confirm starters before use.

| New seat | Player | Credited 2026 clubs | Public role starts |
| --- | --- | --- | ---: |
| C9 top | Frog | Kiwoom DRX and Challengers | 112 |
| C9 jungle | Blaber | Cloud9 | 107 |
| C9 mid | Loki | HANJIN BRION, Cloud9 | 58 |
| C9 bot | Yeon | Team Liquid | 108 |
| C9 support | CoreJJ | Team Liquid | 108 |
| TL top | Morgan | Team Liquid | 108 |
| TL jungle | Josedeodo | Team Liquid | 108 |
| TL mid | Quid | Team Liquid | 108 |
| TL bot | FBI | Dignitas | 43 |
| TL support | Ackerman | LØS | 125 |

Source and attribution are in the [data notice](../metis/open/NOTICE.md). We joined the ChainCC 2026 player and team tables by game ID, required both complete sides, checked champions against selections and required date, patch, competition, side and result to agree. For a start to count we require handle, historical club, competition and role together. One exact handle match, Loki on Bulldog Esports in NLC on January 29, failed those tests. This is a manual crosswalk of public identities and can miss an alias, role swap or missing event.

The window has 985 attributed player starts on 480 distinct maps from January 13 through October 31. Each map can supply evidence about players on either side. Only champion and identity in role enter a pool. A player qualifies on two starts by default. The stricter competition filter removes LCK Challengers and CBLOL Promotion from both teams. That removes 93 of Frog’s 112 observations. A threshold tests the evidence available to staff. It cannot measure mastery or a player's willingness to pick a champion.

The opening Lulu and Yunara can stay. CoreJJ and Yeon have three recorded starts together on that pairing, all with Liquid. The recorded third pick, Twisted Fate, has no mid starts for Loki here. Two starts by Frog in LCK Challengers make it a **top** option. Loki's six Ryze starts cannot help because Liquid spent Ryze in game one. His three Taliyah games were losses, against Nongshim RedForce on April 19, Dplus Kia on June 6 and LYON on October 3. Only the last was with Cloud9. Show the counterevidence before allocating scrim time.

## Rebuild the evidence

```sh
python3 -m tools.roster_window /tmp/metis-public
METIS_RELEASE_SNAPSHOTS=/tmp/metis-public python3 -m unittest discover -s tests -p test_clubs.py
```

Keep public downloads outside the project. The rebuild checks the projected bytes before writing. The packaged application reads the local projection and makes no network calls. No restricted data enters this calculation.


## Test an older pick both ways

We also projected 1,180 starts on 687 maps in 2024 and 2025. [The crosswalk](../tools/earlier_roles.py) includes LCK, LCS and LLA in 2024, LCK, LTA North, South and cross-conference play in 2025, and EWC, MSI and Worlds in both years. It projects ten current handles in their documented positions when the historical club matches, after checking both team drafts against the ten players. Team names follow the source, which sometimes normalizes an earlier club to a later label. This is a selected competition window. Frog has 2024 starts here but no 2025 starts, and Loki the reverse. No missing observation means a player cannot play a champion.

- Blaber has three older Zyra starts. June 28, 2024 against Shopify Rebellion, February 16, 2025 against LOUD and August 29, 2025 against Disguised. Omitting cross-conference games would miss LOUD. He has three Ivern games, all LCS 2024. Neither champion appears in his 107 credited 2026 starts.
- Morgan has three earlier Poppy top games in LCK, all in 2024. Josedeodo has five older Poppy jungle games in the Americas plus one in the 2026 window at MSI against T1. They do not have to play Poppy together. Each permission is an independent question for staff.
- Loki has ten older Taliyah starts. There is also a Twisted Fate mid start on September 5, 2025 against 100 Thieves. The zero refers only to 2026. Retest his mid assignment as a separate permission.

Replay the optional projection with the pinned ChainCC 2024 and 2025 player and team snapshots using `python3 -m tools.earlier_roles /tmp/metis-older`. The [input hashes](../metis/closing_data.py) and 2025 [source manifest](../metis/role_transfer.py) are checked before extraction. The projected data contains no win labels. See the [license and attribution](../metis/open/NOTICE.md).


## The missing ban

[Play the position](http://127.0.0.1:8765/#relay). After game two, 20 champions have been used. Six bans plus Cloud9's Lulu and Yunara and Liquid's Neeko and Viktor leave **142** available names from [172 on this patch](ROSTERS.md). The first ten actions are recorded. The teams' former players, the timing of their transfer and the proposed tactical experiment are separate facts.

The question was motivated by a [firsthand June account from Cloud9 coach IWDominate](https://www.sheepesports.com/en/articles/c9-iwdominate-right-now-were-losing-the-fights-that-we-should-win/en). He described trying to use Twisted Fate to create pressure against Shen with Ambessa rather than take Liquid's grouped fight, and how execution undermined the intended play. [CoreJJ and Yeon](https://www.kmib.co.kr/en/article/20261204500368) later discussed coordinating vision and tempo. Neither interview endorses this model.

### Exactly what the program guarantees

1. Cloud9 selects its third champion at 11. Liquid's third at 12 completes the public six. Test all sides' role assignments using only the specified pools. Then allow **every** unspent patch name for every ban, even a champion neither team could play under these gates.
2. Liquid bans, Cloud9 bans, Liquid bans, Cloud9 bans. Each response can use the history so far. Liquid then shows its fourth pick, any choice that still has at least one role-complete fifth. The tests are conditional on the stated restrictions on picks.
3. Now ask separately for a river finish and a side finish with **different** final champion pairs. Both must be available under the same ban policy, after the same visible fourth. Fix each pair, role assignment and task split before Liquid's final pick. It must leave a Liquid last, and pass against every remaining last. A distinct control tests whether the **same five in the same roles** can meet both tasks. It is possible to pass one test and fail the other.
4. River requires at least two ways to force contact and one way to control space. Starts must outnumber enemy resets, or backline threats must outnumber frontliners. For side pressure the top or mid duelist leaves the four. Someone left must clear, someone must rotate, and the four need one exit per credited enemy engage. The default allows the same player to clear **then** move. No credit for a duelist's spells while away. No matchup or gold advantage is assumed.
5. These [job labels](../metis/catalog.py) are hypotheses. Here we also count Ambessa and Jax as capable of initiating, for either side. We test denying those credits, allowing Xin Zhao to initiate, denying Taliyah's shove or zoning, and other edits. Multiple credits on a single kit need testing in context. No cooldown, angle, item, vision or damage simulation. A match outside the measured pools has no certificate. The tool cannot claim a winning draft, force a team to reveal its plan or read its beliefs.

Liquid can always refuse to choose the third pick under study. The listed fractions count choices, without likelihood weights. An empty opponent pool fails the guarantee. A failed test can reflect insufficient evidence, including when a team can ban its own last measured option. In the three-start check the only measured bot picks after this opening are Ezreal and Corki. When neither has been picked yet, Liquid can ban both. That is a gap in support, not an executable win.

### Work from both rosters

| Rule | Cloud9 thirds checked | Third-pick pairs | Taliyah keeps two plans |
| --- | ---: | ---: | ---: |
| Two starts in the 2026 window | 27 | 634 | 10/24 |
| Also permit Blaber Zyra jungle | 28 | 658 | 24/24 |
| Also permit Morgan and Josedeodo Poppy | 28 | 685 | 17/25 |

In these three searches **only Taliyah** preserved two plans against even one opposing third. None could guarantee the same lineup for both plans across every later choice. Taliyah is one of many openers that can preserve a single plan. In the first row she preserves river against all 24. Twisted Fate preserves both against none, even when we add his older mid assignment. Pair the older mid approval with Zyra and Twisted Fate reaches 9/24.

At the two-start gate Liquid picking Xin Zhao takes a possible defensive jungler away from Cloud9. It also occupies Liquid's jungle slot. With no initiation credit for his charge, Neeko and one top initiator can at most match Lulu and Taliyah's two exits. That case preserves both plans. Credit his charge as another engage and it fails. If Liquid takes Ezreal instead, banning Poppy and Xin Zhao can exhaust the extra jungle disengage options before Liquid shows its solo and jungle threats.

Blaber playing **Zyra** is a practice question. A third defensive jungler can survive two bans. Deny her control an exit and 24/24 reverts to 10/24. Deny Taliyah her shove and it falls to 9/24. Require separate players to clear and move and it falls to 0/24. With only the stricter competition data Zyra gives 9/24. Withhold Zyra and permit Ivern instead and the baseline reaches 24/24 too. Maokai's one 2026 start as a staff exception gives 15/24. These are exploratory alternatives. None validates a team assignment.

Apply a much wider rule to **both** sides, adding every available role with at least two 2024–25 starts independently of the 2026 counts. This adds 56 roles. Taliyah now retains both calls against 30 of 46 replies, including neither Ezreal nor Xin Zhao. The narrower Zyra-only result should never be used without looking at the opposing roster.

### A proof you can play

Fix Taliyah and Ezreal. Grant Zyra, and let Poppy belong to either of Liquid's top and jungle players. Liquid can take Ambessa and Kennen off the board. If Cloud9 takes the second name first, Liquid can spend its spare ban elsewhere. Fourteen river pairs remain before the Cloud9 bans, each with Gnar or Jax and one of seven junglers. All have at most two initiators and one diver. Eight Liquid pairs each match those threats, in either pick order. Both names in each pair are outside those fourteen routes, so reacting to their fourth by stealing the last cannot save river.

The [graph](../metis/relay_graph.py) joins the champions of each such pair. A ban deletes a vertex and its incident edges. There are just two minimum covers of the eight edges, both of size three. Poppy with Gragas and K'Sante, or Poppy with Maokai and Xin Zhao. **Two bans cannot do it.** If she can only jungle for Liquid, the exact turn-14 choices are Gragas or K'Sante. If she can only play top for Liquid, the choices are Maokai or Xin Zhao. Merely being unsure which one of these pools is true is enough to leave no common reply. When Liquid actually has both roles, a single opposing policy also suffices. The [independent checker](../tests/test_relay_oracle.py) exhausts 19,043 ordered Cloud9 responses against it.

Removing all edges is necessary. It does not establish the two-plan guarantee by itself. In particular, early denial of Xin Zhao can leave Liquid a choice of hitting the river **or** the sidelane.

### Rewind one decision, then attack it

Hold turns 6–12 fixed and try all 141 turn-five bans including the recorded Akali. Only Gragas, K'Sante and Maokai guarantee both plans against all later Liquid choices. If Liquid's Ambessa ban at 13 is also prespecified, 140 early choices remain and Poppy becomes a fourth answer. This is why a ban cannot use knowledge from a future turn.

With **Maokai instead of Akali** at five, Liquid banning Ambessa at 13 makes Poppy the only safe ban at 14. If Liquid then bans Kennen, Cloud9 must ban Xin Zhao. If Liquid bans Zyra, Cloud9 must **preserve** Xin Zhao and Kennen. The other 135 bans work. Starting instead with Xin Zhao fails against a Zyra ban even though it would work if Liquid obligingly banned Kennen. The [second implementation](../tools/verify_ban_timing.py) checks a complete contingent defense on all 19,320 legal ordered Liquid ban histories.

The earlier ban has a price. Releasing Akali can change intervening choices. Keep Neeko and test every available Quid mid at nine. Ahri, Akali, Aurora, Sylas, Syndra and Viktor preserve the Taliyah–Ezreal result. Annie, Azir and Galio break it. Liquid taking Taliyah itself denies turn 11. Even with Viktor fixed, Liquid can take Gragas, Poppy or Xin Zhao instead of Ezreal at 12. Only 21 of 24 replies retain both plans. We did not optimize the whole opening, and even these opponents can do more outside the gated pools.

### Wait to call

There is another possibility. Cloud9 can lock the five, brief two alternatives and decide which to use once the opposing fifth pick is public. The [Sejuani–Gragas test](LAST_CALL.md) holds every role assignment fixed. It asks for one surviving call per ending (`react`), a different standard from one instruction that survives every ending (`either`), two robust instructions on different pairs (`both`), or two robust instructions on the same lineup (`same`).

### From a certificate to the practice room

Use the specific repaired line with Ambessa, Poppy, Kennen and Xin Zhao banned in that order. Eighteen Liquid fourths have legal endings. **Jax top and Zyra jungle** can play either call in the same five against 17 of them. Liquid taking Jax is the exception. Then Gnar with Zyra holds river and K'Sante with Zyra holds side. Those three top picks have respectively two, three and four Frog LCK starts in the 2026 window. No practice outcome is known.

For this particular line the [allocator](../metis/relay_book.py) tries all 70 lineups that pass at least one test, all 2,415 pairs of lineups and all 54,740 triples. A lineup can be used with multiple instructions. The best coverage of the 36 equally weighted fourth-pick and plan combinations is 34, 35 and 36. At the two-lineup budget the coach decides which call to save against Jax. Ties then favor keeping options on the same five, using fewer junglers and more senior top evidence. These are lineup slots, not the number of reps, hours or games it would take to learn them.

[The interactive planner](../metis/public/relay-budget.js) extends the same test to any four bans reached from the draft tree. For each fourth pick, it aggregates the **worst required count over all opposing last picks** separately for every legal pair, role and job assignment. The minimum number of starters in river is two or, if higher, one more than the largest reset count among teams whose frontline can cover the divers. On side, take the largest engage count. Only then can a lineup cover a fourth. Compute every size up to the coach’s budget and compare coverage, preferred call, common-five options, fewer slots used, fewer junglers, then senior-window top starts. The last tie follows lexicographic role order. If the third slot adds nothing the coach can keep it free. The draft tree keeps its original rules. Player vetoes and job losses affect practice after turn 16.

For the repaired line the live planner admits a separate mid clear by Blaber on Zyra while Loki moves. Requiring that split still gives 34, 35 and 36. But spend Seismic Shove and even the union of every surviving lineup covers only 27 of 36. Nine fourths can expose the side call. They are Gnar, Gragas, Jax, Kled, Naafiri, Qiyana, Sejuani, Vi and Wukong. The optimum becomes 26, 27 and 27. Different assignments can change the result under other bans. The [ledger tests](../tests/test_relay_ledger.py) check every combination of five binary restrictions against fresh role and tool enumeration.

Do not confuse a delayed knock-up with the ability to force contact. Model Zyra as follow-up only while retaining her exit. Rerun the river test. Ask Blaber to force a second entry from outside Gragas's reset without a teammate first applying crowd control. If he needs setup, keep the veto and reallocate. To challenge the side count, have Neeko threaten the back line, Gragas separate the two players on the way out and Wukong hold an entry for their retreat. The count awards Wukong one threat. A second Cyclone remains a live objection.

Test the riskiest assumption first. Can Loki clear, travel and still cover the retreat? Require both members of the bot lane to retain an exit. The [October 3 match report](https://www.sheepesports.com/fr/articles/lyon-get-revenge-on-cloud9-and-advance-to-lcs-2026-summer-finals/en) describes a Taliyah wall that left the Cloud9 bot duo isolated as the team committed toward Garen. [Riot's game four](https://lolesports.com/en-US/vod/115565004607949423/4/5nGQj4T6pEg) · [Timeline](https://gol.gg/game/stats/83295/page-timeline/). The first death in this sequence at 28:25 and Elder at 29:25 are game-clock references. Neither supplies a cast time. Different lineup, patch and fight. No causal inference.

Check [Seismic Shove and Weaver's Wall](https://ddragon.leagueoflegends.com/cdn/16.11.1/data/en_US/champion/Taliyah.json), [Zyra's root and delayed knock-up](https://www.leagueoflegends.com/en-us/champions/zyra/) and [Xin Zhao's engage versus disengage](https://ddragon.leagueoflegends.com/cdn/16.11.1/data/en_US/champion/XinZhao.json) on the actual practice patch. Recheck vision and item timings before [Lock-In](https://lolesports.com/en-US/lolesports/news/lcs-2027-split-1-), given [Riot's announced changes](https://www.leagueoflegends.com/en-ph/news/dev/tldw-season-1-2027-dev-update---lol-website-article-lollol27-s1225r001/).

## Reproduce and challenge

```sh
python3 -m metis.relay_study
python3 -m metis.relay_study --check --jobs 4
python3 -m tools.verify_relay --separate-pairs --opener Taliyah --zyra --poppy both
python3 -m tools.verify_ban_timing
python3 -m unittest discover -s tests -p 'test_relay*.py'
python3 -m unittest discover -s tests -p test_ban_timing.py
```

The [live solver](../metis/relay.py) packs final ban choices into integers. For each fourth it computes which bans keep a Cloud9 pair available, leave a legal fifth, and eliminate every losing fifth for that fixed route. Intersect the fourths' masks. For distinct plans each mode needs an answer and the union must contain at least two different pairs, the exact matching condition for two sets. Then solve backwards over the preceding three bans. Names absent from all relevant endings are equivalent, but consume distinct legal turns. The independent checker enumerates full role assignments and runs a recursive ban game with a literal terminal test. Both share the same job labels and public inputs. Agreement checks the search, not those inputs or beliefs.
