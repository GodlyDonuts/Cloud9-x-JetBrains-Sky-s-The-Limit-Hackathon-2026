# Cross-check the closing draft order

Leaguepedia's ordered draft records agree with all 420 frozen forecasts and their revealed endings. The cross-check matched 271 LCP drafts and 149 LTA South drafts. It compared **8,400 ordered actions** across both seats, including every red fourth and fifth pick, the seven visible picks and all ten bans in each forecast. The prior-game Fearless lock set agreed in every case. [Leaguepedia ordered draft schema](https://lol.fandom.com/wiki/Module:CargoDeclare/PicksAndBansS7) · [Frozen forecasts](../metis/open/closing-forecasts.json) · [Revealed results](../metis/open/closing-results.json)

Leaguepedia contains one draft row for each of the 468 calendar game IDs. The pinned ChainCC snapshot covers 467. Leaguepedia includes the missing January 25 GAM–CTBC Flying Oyster opening map, whose fixture remains excluded under the original protocol. On the 15 maps from quarantined LTA South fixtures, the sources agree on all champion names and the same nine omitted second-phase bans. Leaguepedia records those slots as `None` and ChainCC uses blank cells. The 15 maps remain misses for every method. [Calendar and exclusions](CLOSING_CALENDAR.md) · [Frozen protocol](CLOSING_PROTOCOL.md)

## Reproduce

Follow the [calendar instructions](CLOSING_CALENDAR.md) to place the pinned `fixtures.json` and the two pinned 2025 ChainCC files in a directory outside Git. Run both commands from the repository root.

```sh
python3 -m tools.crosscheck_closing /tmp/metis-calendar --fetch
python3 -m tools.crosscheck_closing /tmp/metis-calendar
```

The first command uses curl for missing Leaguepedia files and writes them to the supplied directory. The second runs entirely from the cached inputs. Both check the SHA-256 digests before comparing the records. The audit uses the pinned calendar and ChainCC metadata to place each source game by league, draft seats, ordinal and schedule time, then joins Leaguepedia by exact `GameId`. It compares the five `Pick` and five `Ban` fields for each seat and builds the lock set from preceding maps. The network projection contains game IDs, page names, seat teams and ordered champion actions.

| Public response and retrieval date | SHA-256 |
| --- | --- |
| `cargo-0.json`, LCP, December 18, 2026 UTC | `c9c1ee3b1ef4b4712afcad57ce1624986fdabe397349569210c2b620c880b26c` |
| `cargo-1.json`, LTA South, December 18, 2026 UTC | `14baea2e03ff1492bd2fb7e56daf63e6dd014346fed3d1120a3d08919a16ce5e` |

Leaguepedia contributors supplied the second draft record via the public Cargo API under CC BY-SA 3.0. The queries use the ten exact event names in the pinned schedule inventory. Each cached file preserves the API response with a final newline. Leaguepedia is editable and a future fetch can produce a different checksum. [Leaguepedia community](https://lol.fandom.com/wiki/Leaguepedia:Community) · [Public Cargo API](https://lol.fandom.com/api.php) · [Query and verification code](../tools/crosscheck_closing.py) · [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/)

ChainCC identifies Oracle's Elixir as a source for historical drafts and Leaguepedia Cargo for schedules, rosters and scoreboard builds. The published records may share upstream observations or transcription. This comparison validates agreement between the two records and the frozen forecast boundary. Full broadcast review would provide a separate observation of the draft order. [ChainCC methodology](https://chaincc.lol/about/methodology) · [ChainCC dataset, CC BY 4.0](https://chaincc.lol/free/data/)
