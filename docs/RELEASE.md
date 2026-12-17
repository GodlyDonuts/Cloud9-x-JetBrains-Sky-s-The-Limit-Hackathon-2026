# One name to prepare

17 December 2026 · retrospective study on two reserved events. [Pilot](RELEASE_PILOT.md) · [Decision rules](RELEASE_PROTOCOL.md) · [Prediction commitment](RELEASE_LOCK.md) · [All decisions](../metis/open/releases.json)

**Remember what the other bench banned.** In Fearless, previous picks leave both pools. A ban expires. If their turn moves from second to first, do they now get a champion they kept out last game? We stopped 91 later games after the first six bans. For each team we named **one** champion. A hit required that team to select the champion among its first three picks. We gave no credit for naming the other team's pick. This is a way to prioritize one preparation question before a match.

## What we found

The model that used previous bans put the right name on the sheet 58 times in 182 tries. History alone did so 45 times. Of the 62 changes, 20 fixed a miss, seven ruined a hit and 35 left the sheet wrong. The difference was +7.14 percentage points with a paired 95% interval of +2.00 to +12.37. **The primary test failed.** A simple rule that prefers the previous six bans, breaking ties by recent pick and ban counts, got 58 as well. They had to be beaten outright.

The simple prior-ban rule with historical rank to break ties scored 59. It led the full model at DCGI and trailed at Worlds. The pooled difference for the full model against this alternative was −0.55 points (−5.81 to +4.44). The complexity test failed too. Use a previous-ban check as a scouting prompt. Decline a claim of reliable outperformance, any automatic veto and any narrative about private intent.

| One warning per seat | DCGI / 78 | Worlds / 104 | First / 91 | Second / 91 | Hits / 182 | Names matched if allowed three / 546 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Recent opening picks | 11 | 31 | 26 | 16 | 42 | 117 |
| Recent picks and bans | 20 | 32 | 42 | 10 | 52 | 128 |
| History alone | 20 | 25 | 31 | 14 | 45 | 124 |
| Last bans, then presence | 25 | 33 | 49 | 9 | 58 | 123 |
| Last bans, then history | 24 | 35 | 46 | 13 | 59 | 128 |
| Prior second seat first, then presence | 24 | 29 | 43 | 10 | 53 | 123 |
| Prior second seat first, then history | 23 | 31 | 44 | 10 | 54 | 127 |
| History plus one prior ban flag | 24 | 33 | 37 | 20 | 57 | 124 |
| History with series bans | 21 | 37 | 42 | 16 | 58 | 126 |

The first seat has fewer ways to lose a champion. Second seat was particularly hard. Merely ranking three names also makes the extra model much less interesting. The last column counts the size of the intersection with the actual three, summed over 182 decisions.

## A tempting story gets smaller

Of the previous second seat’s 81 opening bans that were available again, the current first team took 35 (43.2%). Of the previous first seat's 113 available bans it took 31 (27.4%). The raw gap is 15.8 points (+1.42 to +29.47). Leave out each champion in turn and it ranges from +10.3 to +18.7. With a new first team the counts are 20/55 and 17/74. With unchanged order they are 15/26 and 14/39.

Restrict to the same champion at the same event, then weight each comparison by the smaller opportunity count. The gap shrinks to **+3.5 points**. Only 27 of 68 groups (109 of 194 opportunities, paired weight 38) support that check. DCGI goes to −8.3 points, Worlds to +9.0. Champion mix, sample selection and other context matter. We could not establish whether the ban owner's seat tells a coach anything beyond which champions are often banned in that seat. The multiple subgroup checks are descriptive.

## Two prescribed examples

We chose the greatest upward move from history among corrections and separately among newly introduced mistakes. The [rule](RELEASE_PROTOCOL.md) specified the comparison and tie-break before scoring. Both happened at Worlds. These are instructive extremes.

- **Karmine Corp vs Cloud9, game two, 15 October.** Karmine went from picking second to picking first and played red. Of the six earlier opening bans only Vi and Skarner came back. Both were KC's. History liked Ashe and put Vi tenth. Series information moved Vi to first and Skarner to second. Keep the full model’s weights but mask the earlier bans and Vi ranks 17th. The simple ban filters also named Vi. KC opened Vi, Cassiopeia and Jayce. Cloud9 answered with Kalista, Renata Glasc and Akali. Review [game one's order](https://www.youtube.com/watch?v=iFmz2yFuQbw&t=7750s), [the complete game-two bans before picks](https://www.youtube.com/watch?v=iFmz2yFuQbw&t=11370s) and [the first response](https://www.youtube.com/watch?v=iFmz2yFuQbw&t=11400s) in the official Spanish-language broadcast. First selection and map side are [separate choices](https://lolesports.com/en-GB/news/season-start-2026-lol-esports).
- **FURIA vs MVK Esports, game three, 16 October UTC.** The same change of seat moved Caitlyn from 38th to first. FURIA had banned her and Jarvan IV. FURIA took Ryze, Kai’Sa and Naafiri. MVK got Jarvan IV. History alone correctly named Ryze. See [game two's bans](https://leaguerecords.com/championships/worlds/2026/2/2), [game three's opening groups](https://leaguerecords.com/championships/worlds/2026/2/3) and [which team selected first](https://gol.gg/game/stats/83595/page-game/). The blue-first numbering on League Records conflicts with that seat. We use it for the team groups only. The local event date was October 15.

## Population, uncertainty and audit trail

- We fitted the three rankers on 2,582 domestic decisions from February through September, using January as additional history. The held-out events each started with the domestic history. Later series could see earlier series in that event, subject to the UTC date and six-hour lag in the [protocol](RELEASE_PROTOCOL.md). There was no refitting. This is a historical reconstruction on corrected records. It cannot establish what data was available to a coach in real time.
- The 2026 [Demacia Cup Global Invitational](https://liquipedia.net/leagueoflegends/Demacia_Cup_Global_Invitational/2026) had 71 indexed games, 44 after game one. Incomplete bans excluded series covering ten games, five after game one. We used 39/44 later games. At [Worlds](https://lolesports.com/en-US/news/worlds-2026-primer) we used 52/52, out of 98 games overall. One target pick across the events fell outside the ranking pool and stayed a miss. Complete-series eligibility looks ahead. We know of one phase partition disagreement in 420 comparisons against an earlier domestic archive. There is no equivalent validation for all international games.
- Intervals use 5,000 paired resamples of whole multi-game series (44 pooled), stratified by event. Patches, overlapping teams and rolling histories remain shared. Bootstrap percentiles do not give confidence about a specific champion. We saw the outcomes after recording the digest at 1e00d90. Subsequent experiments or staff drills involving these games are exploratory. There was no third-party blinding.
- Scripts include zero network access. Get the two 2026 compressed files via [ChainCC](https://chaincc.lol/free/data) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The byte hashes in `snapshots` are mandatory. If the provider has updated the files, use the packaged decisions and coefficients for inspection. No alternate source is silently substituted.

```sh
export METIS_RELEASE_SNAPSHOTS=/absolute/path/to/pinned-public-files
python3 -m unittest discover -s tests -p 'test_release_result.py'
WORK=$(mktemp -d)
python3 -m tools.release_audit freeze "$METIS_RELEASE_SNAPSHOTS" "$WORK/predictions.json"
python3 -m tools.release_audit reveal "$METIS_RELEASE_SNAPSHOTS" "$WORK/predictions.json" \
  789d83d525d5866e01d836b8891c75095cc9deb5f0d0391c5e28f0823b116772 "$WORK/replay.json"
cmp "$WORK/replay.json" metis/open/releases.json
```

The replay digest is `2553b5b0440e31aec49f16cb0b5ea44f2a15615c69cdc31e720c618d38e55305`. An optional refit uses NumPy and SciPy with `python3 -m tools.release_study "$METIS_RELEASE_SNAPSHOTS" "$WORK/model.json" --fit`. Our local refit reproduced the frozen weights. Other numerical environments may vary. The scorer requires the original bytes.

## Recompute a call offline

The optional `tools/release_inputs.py` check replays the complete forecast commitment first. It then exports, by reference and seat, the 52 integer historical counts and 11 indicators or counts for each candidate. Each single projection omits that game's later bans, picks, role assignments, scores and results. Each later board has its own past. Reading the entire archive or opening a later game of the series can give away an earlier result.

```sh
python3 -m tools.release_inputs "$METIS_RELEASE_SNAPSHOTS" "$WORK/inputs.json"
cmp "$WORK/inputs.json" metis/open/release-inputs.json
python3 -m unittest discover -s tests -p 'test_returns.py'
```

The local server recomputes the two highlighted rankings using the saved features. The optional memory test keeps the full model's fitted coefficients and candidate set fixed. It subtracts that champion's contributions from **all** prior ban features within the current series, leaving historical pick and ban counts unchanged. It does not undo an actual ban or move another pick. Masking them all differs from training a model without them. In the KC example, mask Vi alone and Skarner rises to first. Mask both and Ashe returns to first. This sensitivity exercise was added **after** scoring. No new forecast is counted.
