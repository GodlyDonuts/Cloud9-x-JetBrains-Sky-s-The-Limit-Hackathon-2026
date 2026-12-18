# Liquid gets the last word

The [LCS plan](CLOSING_LCS_PLAN.md) was recorded at `166e551`. This is a retrospective rehearsal with known examples. The results stand apart from the [435-game trial](CLOSING.md). The counts use every playable Cloud9 game in this build. A shortlist gets one hit for naming the actual last champion in either slot. It stays fixed through both intervening picks.

| Last selection by | Games | MĒTIS | Recent role | Team in role | Recent field | Team | First name alone | Games with a name taken | Suggestions fitting local pool |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Cloud9’s opponent | 43 | 10 | 8 | 8 | 2 | 3 | 6 | 8 | 20/86 |
| Cloud9 | 35 | 10 | 9 | 6 | 2 | 1 | 7 | 7 | 15/70 |
| All | 78 | 20 | 17 | 14 | 4 | 4 | 13 | 15 | 35/156 |

**A two-name watch list leaves a large hole.** In 33 of the 43 cases that matter for preparing Cloud9’s own pair, both names missed. Only 20 of 86 suggestions even completed a five under the default roster rules. Those rules use a two-team-pick threshold and one prior player start in the proposed role. The first three open picks on each team bypass the team threshold. Every completion has to fit the pre-turn-17 pools in all five roles. A zero can be driven by one of the earlier picks. Rejecting a shortlist is a reasonable coaching decision. A player can also have a new pick prepared.

**[Should an evidence gap veto a forecast?](CLOSING_VETO.md)** The full check adds the Shen hit below while losing seven others. Test the rule before revealing either closing pick. Reopen it after turn 20 to inspect every changed call.

## The two consecutive drafts

On June 13 in the LCS playoffs, Liquid had the last selection in both games. Each link seeks to the relevant visible state on the official broadcast. The times identify draft states and allow for a short seek offset.

- **Game two.** After [Yone](https://www.youtube.com/watch?v=tTy1WugTz4Y&t=2660s), MĒTIS named Rumble and Ornn. Cloud9 took [Jhin and Rumble](https://www.youtube.com/watch?v=tTy1WugTz4Y&t=2690s). The second name was [Liquid’s actual pick](https://www.youtube.com/watch?v=tTy1WugTz4Y&t=2710s). All four comparison rules missed. Morgan had seven earlier Rumble and four Ornn starts in this pool.
- **Game three.** After [Naafiri](https://www.youtube.com/watch?v=tTy1WugTz4Y&t=4670s), MĒTIS named K’Sante and Ambessa. Morgan had just one earlier K’Sante start for this team. Cloud9 took [Sejuani and Ambessa](https://www.youtube.com/watch?v=tTy1WugTz4Y&t=4690s). The remaining name fell below the team threshold. The team-in-role rule kept [Shen](https://www.youtube.com/watch?v=tTy1WugTz4Y&t=4720s), Liquid’s actual selection. This failure is an invitation to examine the available top picks again. It does not imply the coach could force Shen.

The tactical question after game three is what to drill against an unfamiliar pairing. Sion and Ornn were already series-locked and Renekton was banned. Compare the four prior Naafiri pairings and inspect every eligible top in **The fourth partner**. Changes to the pool indicate coaching permissions. They do not refit or rerank the names.

## Information boundary and rebuild

`python3 -m metis.anticipate` recomputes all 78 cases offline in a few seconds and compares every field with the frozen LCS archive. For the public snapshot rebuild use the [2024–25 inputs](CLOSING_DEVELOPMENT.md) and the [pinned 2026 team and player files](../metis/reserve_forecast.py). Use fresh output paths.

```sh
python3 -m tools.closing_history /tmp/metis-calendar /tmp/metis-2026 /tmp/closing-history.json
cmp /tmp/closing-history.json metis/open/closing-history.json
python3 -m metis.anticipate --write /tmp/closing-lcs.json
cmp /tmp/closing-lcs.json metis/open/closing-lcs.json
```

The compact file has 6,659 eligible public maps, including the 2024 and 2025 development pool and 2,166 games from 2026. The latter include 468 LCK, 624 LPL, 280 LCP, 349 LEC, 235 CBLOL and 210 LCS games. Earlier 2026 failures comprise one metadata row, three bad joins, 13 missing or conflicting draft actions counted at series level and three LCS maps outside the archive. Champion, club and handle indexes are for equality tests. A case-folded player name can merge distinct people or split changed aliases. We verified that directly using the public records and the compact projection gave identical forecasts across all 78 replays.

The working draft uses the latest September 2025 fit, patch availability and the selected evidence date at midnight UTC. Each historic replay stops at the earlier of the first UTC date in its series and September 1, 2026. A prior series enters history six hours after its final map timestamp. The closing seat has the fourth pick at turn 17 regardless of map side. Earlier same-series picks stay locked. Earlier bans are assigned to teams only where first selection is available. Scope, roster and approval edits on the coach’s board affect the displayed local fit. Edits to the draft prefix or date can change the ranking. No ending or reward is attached to a hypothetical draft.

The Cloud9 table uses the app archive’s turn order for each replay. Historical features come from the team tables, which sometimes disagree on draft order. The two June examples were checked on film. Do not infer that every LCS action has been checked that way. The [open facts notice](../metis/open/NOTICE.md) covers rights and source transformations.
