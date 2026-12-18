# 2026 regional challenge calendar

This schedule-only inventory fixes the external fixture universe for LCK Challengers League and the main North American Challengers League. It records public fixtures and the observed map order and draft seat. These counts are coverage ceilings before any checks of draft records.

| Competition | Full fixtures | Maps | Maps after game one | Red drafted first |
| --- | ---: | ---: | ---: | ---: |
| LCK CL | 183 | 491 | 308 | 293 |
| NACL | 96 | 254 | 158 | 121 |
| Total | 279 | 745 | 466 | 414 |

LCK CL includes Kickoff (117 maps), Rounds 1–2 (221), Rounds 3–4 (102), Season Play-In (11) and Season Playoffs (40). NACL includes Spring Season (103 maps), Spring Playoffs (37), Summer Season (67) and Summer Playoffs (47). The August 14 at 21:00 UTC and August 15 at 00:00 UTC last-chance qualifier fixtures appear under Summer Season and contribute three maps each.

The June 17–20 NACL Summer Promotion event is outside the main-event universe. All 27 promotion maps across nine fixtures matched the two sources by identifier-independent schedule metadata and were excluded before building the inventory. Eight excluded maps had a missing ChainCC team ID for DeathMark E-Sports. The similarly named Split 1 Promotion event occurred in 2025, outside the calendar window.

## What the join verifies

- Join by league, unordered normalized opponents, map ordinal and an absolute schedule-to-map time separation strictly under ten hours. Accents, case, spacing and punctuation are removed from team names. BRION Challengers, DRX Challengers and Lotus (North American Team) map to the ChainCC labels HANJIN BRION Challengers, Kiwoom DRX Challengers and Lotus.
- Require exactly one unused public candidate per ChainCC map, complete coverage of both public projections and the expected map count for every stage. Check that the ChainCC split and playoff flag match the stage mapping. Verify a scheduled UTC time and reject flagged tiebreakers, nullifications, Chronobreaks and remakes.
- Require one Blue row and one Red row in ChainCC, reciprocal opponent names, agreement with the listed public sides, and exactly one `first_pick` flag. Use that flag to assign first selection. Every retained map has two distinct ChainCC team IDs.
- Require one event, one best-of format, one scheduled time and the same two team IDs throughout each retained fixture. Maps must start at ordinal one, continue without gaps and have strictly increasing UTC start times. Their count must be within the expected best-of-three or best-of-five bounds.
- For each fixture, freeze the cutoff at the earlier of scheduled start and the recorded first map start. This sets 36 NACL cutoffs at the first map timestamp. All LCK CL cutoffs use scheduled start. The cutoff uses the timing precision of the sources. It cannot establish an exact draft start.

First Selection permits draft order and map side to vary independently. The LCK competition rules extend Kickoff and regular rules to LCK CL in §§3.4 and 4.5. The general rules specify either-team Fearless carry in §7.7.1.2. NACL v26.6 §8.4 specifies Hard Fearless through game five, and Riot’s primer confirms First Selection for regular season and playoffs in both splits. [LCK competition rules](https://cmsassets.rgpub.io/sanity/files/dsfx7636/news_live/48069c6be1a9630655cab431e64b8e49b9461a74.pdf) · [LCK general rules](https://cmsassets.rgpub.io/sanity/files/dsfx7636/news_live/c14cf2672fb4f272815b466aff4d1dd7c24c3323.pdf) · [NACL rules v26.6](https://cdn.sanity.io/files/dsfx7636/news_live/60f17a7a37ed1d1a380c80f78e029e636dca87e1.pdf) · [NACL Summer Primer](https://lolesports.com/en-US/news/2026-nacl-summer-split-primer)

Team and roster overlap between LCK CL and parent organizations can make their records dependent. The NACL calendar covers a different tier of competition. The join supports the schedule lock and seat order. Draft completeness, model performance and coaching outcomes require separate evidence.

## Reproduce

Use Python 3.10 or newer. Keep the input files outside the repository. Download the ChainCC 2026 team snapshot to the snapshot directory. Place the December 18, 2026 UTC Leaguepedia projections in the calendar directory with their original names. The checks below use `/tmp/metis-dev/extra-calendar` and `/tmp/metis-overseas` as the two input directories. Substitute your own paths if needed. [ChainCC open data](https://chaincc.lol/free/data) · [2026 ChainCC team snapshot](https://chaincc.lol/data/chaincc-teams-2026.csv.gz)

| Pinned input | File SHA-256 |
| --- | --- |
| `LCK-CL-2026.json` | `819f3f8c44cd05e38e0bca13f074e29cb6d314531e942a0558e34ba2a2dc66f9` |
| `North-American-Challengers-League-2026.json` | `8e31b6d6b591e444734e44204e55382bdec0864c2a77af6f69a9cac602584c94` |
| `chaincc-teams-2026.csv.gz` | `8890fff677c1e7d657d137906bc156da407bb192059b770af4ddf168ff2f3823` |

If you lack the Cargo projections, append `--fetch` to request missing files with `curl`. The [query and column projection](../tools/challenge_calendar.py) use `MatchScheduleGame` joined with `MatchSchedule` on `MatchId`, with an exact event allowlist. The tool will save a response only if it reproduces the pinned bytes. If Leaguepedia changes its data or ChainCC replaces its current-year download, obtain the matching archived snapshot. Network access is optional and defaults off.

```sh
python3 -m tools.challenge_calendar /tmp/metis-dev/extra-calendar /tmp/metis-overseas
python3 -m unittest discover -s tests -p test_challenge_calendar.py -v
```

The CLI prints the league-level audit and canonical inventory digest `3741758cb473930578dc2c4edbd303beb29e3da9b6db4e151cc1087075d5caec`. The Python entry point is `inventory(directory, snapshots)`. Fixtures sort by cutoff then public match ID, and maps sort by ordinal. The inventory digest uses UTF-8 JSON with sorted object keys and compact separators.

## Sources and attribution

Leaguepedia contributors supplied the Cargo schedule records under CC BY-SA 3.0. MĒTIS projected schedule columns, normalized team names, joined map identifiers and filtered to the listed events. Retain the source credit, license link and transformation record with the schedule adaptation. [Leaguepedia community](https://lol.fandom.com/wiki/Leaguepedia%3ACommunity) · [Cargo API](https://lol.fandom.com/api.php) · [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/)

ChainCC supplied the public 2026 team snapshot under CC BY 4.0. For this inventory MĒTIS selects the fixture metadata fields and uses the ChainCC team identifiers and first-selection flags on the matched maps. Only the fixture projection enters the join and aggregate audit. [ChainCC data methods](https://chaincc.lol/about/methodology) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
