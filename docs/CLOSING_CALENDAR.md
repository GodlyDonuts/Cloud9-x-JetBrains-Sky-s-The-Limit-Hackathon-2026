# 2025 fixture manifest for the closing-turn test

Public schedule facts from [Leaguepedia contributors](https://lol.fandom.com/wiki/Leaguepedia%3ACommunity), retrieved December 18, 2026 UTC from the [Cargo API](https://lol.fandom.com/api.php). Leaguepedia marks its community content [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). This projected adaptation uses the same license. Keep this source credit, license link and transformation record with the fixture manifest.

From the repository root, run `python3 -m tools.closing_calendar /tmp/metis-calendar`. It requires Python 3.10+, curl and public network access. It fetches `MatchScheduleGame G JOIN MatchSchedule M ON G.MatchId=M.MatchId` with an exact event allowlist and a field allowlist. It validates the event counts, normalizes UTC strings and numbers, maps recorded sides to draft seats under 2025 drafting rules, sorts by league then calendar then series and game, and writes `fixtures.json` and `audit.json`. Compare the fixture SHA-256 in the audit when reproducing. Leaguepedia is editable, so retain and lock the dated snapshot for preregistration. The fixture query uses schedule, format and seat metadata and has no champion, player, draft-content, winner, or score fields.

## Competition and filters

- LCP includes Season Kickoff and its Qualifying Series, Mid Season and its Qualifying Series, and Season Finals and its Playoffs. LTA South includes Split 1 Regional Bracket, Split 2 and its Playoffs, and Split 3 regional play. The exact event allowlist excludes the two separate showmatch pages returned by the broader season prefixes, plus all cross-conference, promotion and other events. The LCP side-selection showdowns are pre-match 1v1s and do not add maps to the five-on-five series or Fearless history. [LCP initial format](https://lolesports.com/en-AU/news/league-of-legends-championship-pacific-format-update) · [LCP Mid Season](https://lolesports.com/en-AU/news/lcp-2025-mid-season-everything-you-need-to-know) · [LCP Season Finals](https://lolesports.com/en-PH/news/lcp-2025-season-finals-eyntk) · [LTA Split 1](https://lolesports.com/en-US/news/welcome-to-the-lta)
- Riot’s January overview of LTA Split 2 predates the format actually used. The April South-specific announcement specifies single-round-robin Bo1 Positioning, Bo3 Groups with possible standalone tiebreaks, and Bo5 Playoffs. Keep Bo1 rows in the inventory and use a separately reported Bo1 stratum or exclude them when the test is about series carry-over. Start the Fearless history empty for each tiebreak series. [LTA South Split 2 final format](https://lolesports.com/es-mx/news/lta-sur-2025-todo-lo-que-necesitas-saber-sobre-el-split-2)
- Apply hard Fearless across every qualifying series, including later games in Bo5. Previous official maps’ picks from either team carry forward for the same `series_id`. Ordinary prior draft bans do not carry forward. Rule-mandated restarting of an invalid draft or remaking a game is a replay of the current map. A technical remake may preserve or discard the aborted draft under the local rule. Use only each map's final official record and flag any series with unresolved draft legality or unexplained missing maps. Roster and patch restrictions need separate cutoff-stamped evidence. [Riot 2025 policy](https://lolesports.com/en-PH/news/fearless-draft-takes-over-2025) · [LCP ruleset mirror, §§6.2.3 and 6.4](https://manuals.plus/m/e034a29871ef17146dfbbb5069bb52a55921a9a3f9a86e1dc2f266c35691b018.pdf#page=25) · [LTA July ruleset mirror, §2.6](https://manuals.plus/m/54272f0797d718230877b4238640eb0e9590ee01187304c7889542d0accfc83e.pdf#page=10) · [LTA remakes, §18.8](https://manuals.plus/m/54272f0797d718230877b4238640eb0e9590ee01187304c7889542d0accfc83e.pdf#page=54)
- The 2025 tournament draft starts with Blue. The manifest derives first/second pick teams from each map's `G.Blue` and `G.Red` individually, independent of the positional `M.Team1` and `M.Team2` schedule labels. Side-selection rights and which team drafts first differ. The decoupling of map side and pick order called First Selection in Riot's rules arrived in 2026. [LCP 2025 ruleset, §6.2.3](https://manuals.plus/m/e034a29871ef17146dfbbb5069bb52a55921a9a3f9a86e1dc2f266c35691b018.pdf#page=25) · [Riot 2026 rule change](https://lolesports.com/en-US/news/season-)
- Freeze historical features per whole series at its scheduled `M.DateTime_UTC`. This shared cutoff is the scheduled series start. Exact per-game starts and earlier series completion times are unavailable from this join. Require verifiably prior series completion for cross-series evidence, or use a conservative lag when prior event times are only schedules. Tied start times do not impose chronological precedence. Inside the current series, expose only earlier official maps in order where the protocol explicitly permits it. Future map rows, total maps played and series-level audit metadata remain cohort/evaluation infrastructure and are unavailable to predictors. The general rules describe estimated LCP start times. [LCP competition schedule rules](https://manuals.plus/m/e034a29871ef17146dfbbb5069bb52a55921a9a3f9a86e1dc2f266c35691b018.pdf#page=17)

## Verified inventory

| League | Series | Maps | Bo1 maps | Bo3 maps | Bo5 maps | Series that change sides |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| LCP | 106 | 274 | 0 | 221 | 53 | 81 |
| LTA South | 86 | 194 | 30 | 98 | 66 | 45 |

- The LTA South Bo1 maps comprise 28 Split 2 Positioning fixtures and two Split 1 Round 3 fixtures on February 2 and 9 at 22:00 UTC. The Round 3 matches are standalone seeding Bo1s scheduled at the end of their respective match days. They remain independent fixtures and start with an empty carry-over pool. LTA South has 164 maps in series with a best-of greater than one. [LTA Ruleset §3.2, page 12](https://manuals.plus/m/54272f0797d718230877b4238640eb0e9590ee01187304c7889542d0accfc83e.pdf#page=12)
- The joined inventory has no explicit tiebreak, series game advantage, nullification, remake or Chronobreak flags, and no apparent extra maps or bracket resets. These are results from the available fields, which can be unset, so use the draft source's validated final official record at evaluation time. There are no missing timed starts, shared UTC series starts within either league, side-team mismatches or noncontiguous map numbers. Side swaps are common enough to make a series-level side assumption unreliable.
- For a primary comparison on later maps, the fixture-only ceiling is 168 LCP and 108 LTA South maps with sequence 2 or later. Fixture availability does not certify draft eligibility or data completeness.
- The SHA-256 for `fixtures.json` is `47b6be098fd9194d4fc956c15c7d89e02c246a6583203bf685b189f3d1c7da48`.

## Join and discrepancies

[Download the 2024 and 2025 player and team files](https://chaincc.lol/free/data/) from ChainCC, CC BY 4.0. Keep the original four compressed files and the calendar in the same directory outside Git. Input names and SHA-256 digests are in [closing_data.py](../metis/closing_data.py) and [role_transfer.py](../metis/role_transfer.py). The 2024 files add prior champion-role observations. The team columns `pick4` and `pick5` identify a team's fourth and fifth choices. They do not identify positions.

Only the fixture projection was used to reconcile the 2025 target leagues. Match ordered team names, league, game ordinal and a start within ten hours. The schedule uses both TALON (Hong Kong Team) and PSG Talon. Its two forms match the single source slot PSG Talon after [the partnership ended](https://talon.gg/blogs/news/talon-x-psg-partnership-split). Check that independently reconstructed series using timestamps and paired team IDs have exactly the same boundaries. Fail on multiple matches or reuse.

All 467 source games match uniquely. A single game is absent from ChainCC, the January 25 LCP Season Kickoff Week 2 match 4 opening map between GAM and CTBC Flying Oyster. Exclude that entire best of three, with its unknown carry. The 191 complete series include the thirty LTA South single games, leaving 161 multi-game series, 435 maps and 274 maps after the first. The identifier-only index digest is `3f659c2fdb6c56ca600e15383e81a757ca5b6bbd1c1c949cfc2c7a54f1bcfd42`.

## Check the action order away from the test leagues

All 80 draft actions were compared against public game logs in development leagues. For picks 7 through 10 the 2025 order is second-side fourth, first-side fourth, first-side fifth, second-side fifth. Each row is also an executable regression with the snapshots supplied.

| Log | Game ID | Final four selections in order |
| --- | --- | --- |
| [HLE–T1 G1](https://leaguerecords.com/championships/lck/2025-season/96#draft) | LOLTMNT01_252766 | Wukong, Miss Fortune, Rell, Sylas |
| [HLE–T1 G2](https://leaguerecords.com/championships/lck/2025-season/96/2#draft) | LOLTMNT01_253007 | Poppy, Jhin, Nautilus, Ambessa |
| [HLE–T1 G3](https://leaguerecords.com/championships/lck/2025-season/96/3#draft) | LOLTMNT01_252771 | Galio, K’Sante, Lee Sin, Gnar |
| [JDG–AL G5](https://leaguerecords.com/championships/lpl/2025-split-1/31/5#draft) | 11769-11769_game_5 | Viego, Volibear, Aurora, Bard |

The [LCK rulebook `7.7.1](https://cmsassets.rgpub.io/sanity/files/dsfx7636/news/3e74c542dd1efc5c07529772e4b978ab83c99352.pdf?accountingTag=lol_esports#page=36) distinguishes locked picks and current bans. Attempting to ban a locked pick can forfeit a ban slot. A missing field can also mean incomplete data. The strict reconstruction quarantines the whole fixture rather than guessing.

```sh
METIS_CLOSING_SNAPSHOTS=/tmp/metis-calendar python3 -m unittest discover -s tests -p 'test_closing_data.py'
```
