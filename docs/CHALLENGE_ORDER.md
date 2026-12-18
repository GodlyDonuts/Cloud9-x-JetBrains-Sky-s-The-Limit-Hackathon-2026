# Check the seat before scoring the final pick

On 414 of the 745 Challengers maps, Red drafted first. A scorer using map color alone would be looking at the wrong champion in more than half the games. The [original study](CHALLENGE.md) uses ChainCC's `first_pick` flag. We checked its interpretation against two different Leaguepedia records and a set of Games of Legends game pages **after scoring**. These publishers could share upstream data.

## Ordered actions

The Leaguepedia [PicksAndBansS7](https://lol.fandom.com/wiki/Module:CargoDeclare/PicksAndBansS7) projection had exactly one record for each calendar game. Both team lines, matched by team name and side, agreed with 14,888 of the 14,900 individual pick and ban slots. The remaining 12 slots were missing bans across eight games. Nine were absent from both tables. Three were missing only on Leaguepedia. All eight games belonged to the eight previously quarantined series. There were no disagreements between two filled values. The 725 openings that received forecasts had **14,500 exact matches out of 14,500**. This check cannot establish seat order on its own.

## Two different fields

The draft table places `Team1Pick1` first and displays color separately via `SwitchedSides`. The projection checked both names, both opening champions and the side flag. The draft display agrees with ChainCC on all 745 games. [Template documentation](https://lol.fandom.com/wiki/Template:PicksAndBansS7/doc?oldid=4349970) · [Team order](https://lol.fandom.com/wiki/Module:PicksAndBans/Settings?oldid=1288170) · [Color handling](https://lol.fandom.com/wiki/Module:PicksAndBans?oldid=4354939)

The schedule also has a `FirstPick` field, distinct from `FirstSelection` and the right to choose. [Schedule schema](https://lol.fandom.com/api.php?action=cargofields&table=MatchScheduleGame&format=json) · [Team assignment](https://lol.fandom.com/wiki/Module:MatchSchedule?oldid=4498803)

| Schedule check | Games | MĒTIS hits | Team in role hits |
|---|---:|---:|---:|
| Agrees | 446 | 172 | 124 |
| Conflicts | 43 | 15 | 6 |
| Blank | 256 | 66 | 53 |

The 43 conflicts and two blanks are in LCK CL. The remaining 254 blanks represent all NACL games. The registered score keeps the original assignment. The links below show an explicit **First Pick** badge next to a team's picks. It agrees with the registered seat on all 43 conflicts, both Korean blanks and six additional NACL games spanning the four main stages. This is a targeted public comparison. No claim of observing a player’s screen or verifying every broadcast.

## Could the conflict explain the result?

The [post-reveal plan](CHALLENGE_REVIEW.md) is in `2e8ee44`. For each change we rebuilt the 2026 historical features and every affected ranking and recomputed the four controls and 40,000 paired draws. The last row deliberately assigns every blank and conflict to the opposite seat. It tests a large perturbation of a record that has affirmative support. A higher number in that row does not establish the actual game order.

| Analysis | Games | MĒTIS | Field | Team | Role | Team in role | Gain over best | Lower bound |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Registered | 745 | 253 | 42 | 55 | 167 | 183 | +9.40 pp | +4.86 pp |
| Follow schedule on 43 conflicts | 745 | 259 | 44 | 57 | 169 | 190 | +9.26 pp | +4.83 pp |
| Remove 27 affected series | 675 | 226 | 39 | 50 | 149 | 170 | +8.30 pp | +3.24 pp |
| Reverse all 299 conflicts or blanks | 745 | 285 | 55 | 62 | 194 | 191 | +12.21 pp | +7.58 pp |

The final row's strongest comparator is recent picks in the inferred role. In the other rows it is team picks in that role. Both leagues and the pooled later games retain a positive lead over every comparator throughout. Changes in one league can propagate into another through the shared history. The last three rows are exploratory. Their lower bounds reuse the registered formula without accounting for these extra analyses. [Supplementary record](../metis/open/challenge-seats.json)

## Reproduce

Use the [pinned calendars](CHALLENGE_CALENDAR.md) and the [other inputs](CHALLENGE.md) outside version control. The commands use separate folders for draft and seat projections. Add `--fetch` only for missing external copies. The action checker can add `--pin` on the first download. The seat checks require the 11 file hashes in [the script](../tools/challenge_seats.py). If a live projection has changed, use a matching archive. A regenerated comparison may require the Python 3.11 environment used for the check.

```sh
python3 -m tools.validate_challenge_order /tmp/metis-extra-calendar /tmp/metis-2026 /tmp/metis-draft-order > /tmp/order.json
python3 -m tools.challenge_seats /tmp/metis-extra-calendar /tmp/metis-2026 /tmp/metis-calendar /tmp/metis-seat-sources /tmp/seats.json
cmp /tmp/seats.json metis/open/challenge-seats.json
```

The full Leaguepedia draft table comparison used file SHA-256 `a251c67331cf6cc71ef46b17dcdcf478374a75255626bf6f0c93b83f96a1249b` for `challenge-draft-LCKC.json` and `b3fcd1ca018400b1297e3c6dd0606d97125eead132815644c8b69f2752cc9f8a` for `challenge-draft-NACL.json`. The two draft columns are compared in [the order checker](../tools/validate_challenge_order.py). Its default `field_not_projected` refers to the explicit First Selection column, which the draft table lacks. The second script checks the draft table’s display order and the separate schedule field by exact game ID. Retrieval was December 18, 2026 UTC. [Leaguepedia contributors](https://lol.fandom.com/wiki/Leaguepedia:Community) · [Cargo API](https://lol.fandom.com/api.php) · [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) · [ChainCC methods](https://chaincc.lol/about/methodology) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

## Check individual first picks

Open a game and find the First Pick badge in its draft. The named team is the first-picking team according to the registered record. The status compares the **schedule** with that record. All dates below are in 2026.

| Day | League | Schedule | Game and first pick |
|---|---|---|---|
| 01-15 | LCK CL | disputed | [G1 · BNK FEARX Youth](https://gol.gg/game/stats/73184/page-game/) |
| 01-15 | LCK CL | disputed | [G2 · DN SOOPers Challengers](https://gol.gg/game/stats/73185/page-game/) |
| 01-15 | LCK CL | disputed | [G3 · BNK FEARX Youth](https://gol.gg/game/stats/73186/page-game/) |
| 01-15 | LCK CL | disputed | [G1 · HANJIN BRION Challengers](https://gol.gg/game/stats/73187/page-game/) |
| 01-15 | LCK CL | disputed | [G2 · T1 Esports Academy](https://gol.gg/game/stats/73188/page-game/) |
| 01-15 | LCK CL | disputed | [G3 · HANJIN BRION Challengers](https://gol.gg/game/stats/73189/page-game/) |
| 01-16 | LCK CL | disputed | [G1 · KT Rolster Challengers](https://gol.gg/game/stats/73193/page-game/) |
| 01-16 | LCK CL | disputed | [G2 · KRX Challengers](https://gol.gg/game/stats/73194/page-game/) |
| 01-16 | LCK CL | disputed | [G1 · Dplus KIA Challengers](https://gol.gg/game/stats/73190/page-game/) |
| 01-16 | LCK CL | disputed | [G2 · Dplus KIA Challengers](https://gol.gg/game/stats/73191/page-game/) |
| 01-20 | LCK CL | disputed | [G1 · DN SOOPers Challengers](https://gol.gg/game/stats/73342/page-game/) |
| 01-22 | LCK CL | disputed | [G1 · KRX Challengers](https://gol.gg/game/stats/73348/page-game/) |
| 01-22 | LCK CL | disputed | [G2 · HANJIN BRION Challengers](https://gol.gg/game/stats/73349/page-game/) |
| 01-22 | LCK CL | disputed | [G1 · Dplus KIA Challengers](https://gol.gg/game/stats/73351/page-game/) |
| 01-22 | LCK CL | disputed | [G2 · BNK FEARX Youth](https://gol.gg/game/stats/73352/page-game/) |
| 01-22 | LCK CL | disputed | [G3 · Dplus KIA Challengers](https://gol.gg/game/stats/73353/page-game/) |
| 01-22 | LCK CL | disputed | [G1 · Nongshim Esports Academy](https://gol.gg/game/stats/73354/page-game/) |
| 01-22 | LCK CL | disputed | [G2 · Nongshim Esports Academy](https://gol.gg/game/stats/73355/page-game/) |
| 01-22 | LCK CL | disputed | [G3 · Nongshim Esports Academy](https://gol.gg/game/stats/73356/page-game/) |
| 01-23 | LCK CL | disputed | [G1 · DN SOOPers Challengers](https://gol.gg/game/stats/73360/page-game/) |
| 01-23 | LCK CL | disputed | [G2 · Gen.G Global Academy](https://gol.gg/game/stats/73361/page-game/) |
| 01-23 | LCK CL | disputed | [G1 · T1 Esports Academy](https://gol.gg/game/stats/73357/page-game/) |
| 01-23 | LCK CL | disputed | [G2 · Hanwha Life Esports Challengers](https://gol.gg/game/stats/73358/page-game/) |
| 01-29 | LCK CL | disputed | [G3 · HANJIN BRION Challengers](https://gol.gg/game/stats/73587/page-game/) |
| 04-02 | LCK CL | disputed | [G2 · Nongshim Esports Academy](https://gol.gg/game/stats/75791/page-game/) |
| 04-20 | LCK CL | disputed | [G1 · Nongshim Esports Academy](https://gol.gg/game/stats/76785/page-game/) |
| 04-20 | LCK CL | disputed | [G2 · Nongshim Esports Academy](https://gol.gg/game/stats/76786/page-game/) |
| 04-26 | LCK CL | disputed | [G2 · T1 Esports Academy](https://gol.gg/game/stats/76813/page-game/) |
| 04-30 | LCK CL | disputed | [G2 · DN SOOPers Challengers](https://gol.gg/game/stats/77260/page-game/) |
| 04-30 | LCK CL | disputed | [G2 · Gen.G Global Academy](https://gol.gg/game/stats/77263/page-game/) |
| 04-30 | LCK CL | disputed | [G1 · Nongshim Esports Academy](https://gol.gg/game/stats/77265/page-game/) |
| 05-07 | LCK CL | disputed | [G3 · BNK FEARX Youth](https://gol.gg/game/stats/77525/page-game/) |
| 05-07 | LCK CL | disputed | [G1 · T1 Esports Academy](https://gol.gg/game/stats/77526/page-game/) |
| 05-07 | LCK CL | disputed | [G2 · T1 Esports Academy](https://gol.gg/game/stats/77527/page-game/) |
| 05-14 | LCK CL | blank | [G3 · KT Rolster Challengers](https://gol.gg/game/stats/77971/page-game/) |
| 05-15 | LCK CL | disputed | [G1 · Nongshim Esports Academy](https://gol.gg/game/stats/77981/page-game/) |
| 05-15 | LCK CL | disputed | [G3 · Hanwha Life Esports Challengers](https://gol.gg/game/stats/77983/page-game/) |
| 05-22 | LCK CL | blank | [G2 · BNK FEARX Youth](https://gol.gg/game/stats/78277/page-game/) |
| 05-28 | LCK CL | disputed | [G1 · Hanwha Life Esports Challengers](https://gol.gg/game/stats/78727/page-game/) |
| 07-29 | LCK CL | disputed | [G2 · DN SOOPers Challengers](https://gol.gg/game/stats/80574/page-game/) |
| 07-30 | LCK CL | disputed | [G3 · Dplus KIA Challengers](https://gol.gg/game/stats/80581/page-game/) |
| 07-31 | LCK CL | disputed | [G3 · KT Rolster Challengers](https://gol.gg/game/stats/80587/page-game/) |
| 08-03 | LCK CL | disputed | [G2 · HANJIN BRION Challengers](https://gol.gg/game/stats/80867/page-game/) |
| 08-14 | LCK CL | disputed | [G1 · BNK FEARX Youth](https://gol.gg/game/stats/81266/page-game/) |
| 09-09 | LCK CL | disputed | [G1 · DN SOOPers Challengers](https://gol.gg/game/stats/82841/page-game/) |
| 03-26 | NACL | blank | [G1 · CCG Esports](https://gol.gg/game/stats/75686/page-game/) |
| 03-26 | NACL | blank | [G2 · Winthrop University](https://gol.gg/game/stats/75687/page-game/) |
| 03-26 | NACL | blank | [G2 · Blue Otter](https://gol.gg/game/stats/75690/page-game/) |
| 05-20 | NACL | blank | [G1 · CCG Esports](https://gol.gg/game/stats/78353/page-game/) |
| 07-16 | NACL | blank | [G1 · Conviction](https://gol.gg/game/stats/79941/page-game/) |
| 08-20 | NACL | blank | [G1 · Cupid Esports](https://gol.gg/game/stats/81817/page-game/) |
