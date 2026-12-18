# How early is useful?

**Before the series, the fitted pair model tied a simple rule. At turn 17, the last-pick model beat every registered alternative in a second retrospective test.** These are different prediction tasks, so subtracting their hit rates does not measure the effect of waiting. Both tasks have many misses. Use two names to start a discussion. Keep every legal threat in the adversarial search.

We used public records from the 2026 LCK Challengers League and North American Challengers League. The [protocol](CHALLENGE_PROTOCOL.md) at `f3edea9`, [calendar](CHALLENGE_CALENDAR.md) at `dba275d`, [analysis lock](CHALLENGE_LOCK.md) at `366f132` and [issued predictions](CHALLENGE_FORECASTS.md) at `e4f460f` precede the revealed score at `2e8ee44`. These are historical matches, with an internal record of analysis order and potential upstream corrections. The development seasons and [first trial](CLOSING.md) are separate. The same staff, organizations, players or patches can influence multiple series. Neither test estimates match wins or the effect of coaching.

## Two names with three picks left

The fourth pick by the closing team is public. Keep exactly two proposed names through the other team’s final two selections. Taking one of the names spends that slot. The final selection earns at most one hit. Use the unchanged September 1, 2025 weights on all maps. Position estimates and previous player assignments use eligible earlier series only.

| Window | Games | MĒTIS | Field | Team | Role | Team in role |
|---|---:|---:|---:|---:|---:|---:|
| LCK CL | 491 | 188 | 33 | 42 | 128 | 131 |
| NACL | 254 | 65 | 9 | 13 | 39 | 52 |
| **All** | **745** | **253** | **42** | **55** | **167** | **183** |
| Games 2–5 | 466 | 157 | 32 | 35 | 105 | 103 |
| Blue picked first | 331 | 114 | 14 | 18 | 72 | 75 |
| Red picked first | 414 | 139 | 28 | 37 | 95 | 108 |

MĒTIS hit 34.0% and missed **492** times. The team-in-role control hit 24.6%. Both hit 124 times, only the model hit 129, only the control hit 59, both missed 413 issued forecasts and neither issued a call in 20 more games. The gain of **70 additional correct final picks** clears the five-point requirement. Gains were positive in each league, in later games pooled, and at the lower bound against all four controls.

| Control | Gain in pp | Lower bound | Clubs ahead of control, of 23 | Smallest gain leaving out one closing club |
|---|---:|---:|---:|---:|
| Recent field | +28.32 | +23.61 | 23 | +27.72 |
| Team | +26.58 | +21.98 | 22 | +26.06 |
| Recent role | +11.54 | +7.00 | 17 | +10.91 |
| Team in role | +9.40 | +4.86 | 16 | +8.78 |

Removing Kiwoom DRX Challengers from the closing seat gave the smallest gain over the best comparator. It does not remove that team's influence on other games. Control rankings and tiebreaks are specified in [the original scoring protocol](CLOSING_PROTOCOL.md). The control winner differed from that in the first trial.

**Integrity checks.** There were 279 series, 183 Korean and 96 North American. All 745 drafts count. Whole series were quarantined for missing bans (16 games) or duplicated actions (four). One map lacked a complete role join. Historical inputs spanned 1,992–3,134 eligible earlier series. Blue Otter's Master Yi at `LOLTMNT02_374838` was the only final name outside the historical pool on a scored opening. The [audit](../tools/audit_challenge_drafts.py) separately reconstructs the first 17 actions, candidates, controls, hits and denial counts. It reuses the historical loaders and learned scorer. Reversing the three hidden names, removing current player roles and deleting later maps left every one of the 725 eligible openings unchanged.

[Check the draft order](CHALLENGE_ORDER.md). All 14,500 ordered actions in the 725 eligible drafts matched Leaguepedia. The draft display agreed with the assigned first pick for every game. A separate schedule column conflicted on 43 games. A targeted Games of Legends check supports the original seats. Removing every disputed series, including their effect on future histories, left 226 hits against 170 on 675 games. That is an exploratory stress test.

### What does a third name buy?

The registered diagnostic reserves a third name *on every issued forecast*. It activates only if either of the first two is taken before the closing choice and the third remains available. The original score never changes.

| Ranking | Extra slots prepared | Games with a denial | Extra name still available after denial | Additional hits |
|---|---:|---:|---:|---:|
| MĒTIS | 725 | 194 | 194 | 27 |
| Field | 725 | 138 | 130 | 6 |
| Team | 725 | 108 | 104 | 10 |
| Recent role | 725 | 220 | 219 | 29 |
| Team in role | 725 | 152 | 152 | 12 |

The model’s third name would have added a hit once per 26.9 extra preparations. The recent-role rule gained two more than the model from the extra budget. A cheap verbal warning and a full scrim block have different costs. No staff time was measured.

The [Liquid example](CLOSING_LCS.md) prompted this diagnostic. A later illustration emerged in the second round-four game between [Dplus and T1 Academy](https://gol.gg/game/stats/82847/page-game/) on September 10. MĒTIS proposed Seraphine and Alistar after Ashe. Dplus took Seraphine and Caitlyn. T1 closed with Shen at support. As in June, Shen had ranked third. The simple role rule caught it. This example (`LOLTMNT02_462415`) was chosen after seeing the data. It is one of the 492 misses.

## Before anyone bans a champion

Each club gets two exact pairs. Both champions must have at least two separate starts for that club and no joint appearance on its earlier domestic fives this year. Count a hit once per club if either pair appears together on the same five anywhere in the series. Both sides stay in the denominator through blanks. Only earlier released fixtures enter the rankings. The pair model was trained solely on 2025 development leagues with 2024 history. Its best development variant tied a simple comparator.

| Window | Clubs × series | MĒTIS | Club | Local | Other leagues | Combined |
|---|---:|---:|---:|---:|---:|---:|
| LCK CL | 366 | 44 | 18 | 38 | 43 | 34 |
| NACL | 192 | 20 | 10 | 21 | 21 | 25 |
| **All** | **558** | **64** | **28** | **59** | **64** | **59** |

**The series prediction failed.** It tied the other-leagues rule, lost to three controls in NACL and missed the two-point margin over three controls overall. Fifty-five opportunities offered no eligible pair. Four offered only one. All team picks were available, so there were no later suppressions for uncertain non-use. Pair histories used 1,992–3,142 earlier series. A map with a missing ban could still contribute known picks.

| Control | Gain in pp | Lower bound | Clubs ahead, of 23 | Worst leave-out in pp |
|---|---:|---:|---:|---:|
| Club | +6.45 | +3.05 | 17 | +5.95 |
| Local | +0.90 | −2.87 | 6 | −0.19 |
| Other leagues | 0.00 | −3.58 | 7 | −0.58 |
| Combined | +0.90 | −2.33 | 8 | +0.38 |

Each rule issued 1,002 individual suggestions and left 114 slots unused. The primary grade counts at most one hit per club. The following table counts both pairs if both appeared. The foreign-history column requires at least two different teams outside that league in 56 days. It does not establish transfer of an idea.

| Ranking | Pairs fielded | False suggestions | False per issued spot | Prior foreign exposure | Of those, fielded |
|---|---:|---:|---:|---:|---:|
| MĒTIS | 68 | 934 | 93.2% | 984 | 66 |
| Club | 31 | 971 | 96.9% | 582 | 28 |
| Local | 63 | 939 | 93.7% | 986 | 61 |
| Other leagues | 67 | 935 | 93.3% | 990 | 65 |
| Combined | 65 | 937 | 93.5% | 988 | 63 |

### The first qualifying examples in calendar order

**The strongest comparator caught a pair the model missed.** On January 26, Nongshim Esports Academy had nine earlier maps and 58 eligible pairs. Ryze and Corki each had three earlier starts, most recently on January 22 against KT in games one and two (`LOLTMNT03_338636` and `LOLTMNT03_338642`). Eleven earlier games outside the league paired them in 42 days. Nongshim played both in game one against Hanwha Life (`LOLTMNT01_327064`). The model had proposed Varus with Vi or Alistar with Vi. Neither appeared. The club-frequency and combined controls also hit.

**Only the fitted method caught this one.** On April 9 Dplus Kia Challengers had played 22 maps and could form 267 eligible pairs. Xin Zhao had three starts and Yunara seven. Both had appeared against KT on April 6 in separate games (`LOLTMNT01_357428` and `LOLTMNT01_358201`). The pair appeared in 14 earlier games outside LCK CL and one inside it over 42 days. Against BRION in game two, Dplus fielded jungle Xin Zhao and bot Yunara with Lulu, Aurora and Zaahen (`LOLTMNT01_360473`). The other model tip, Neeko with Yunara, missed. The simple other-leagues rule had named two different Xin Zhao pairings.

A first observed use here means the first in the tracked domestic competition in 2026 under the public team identifier. Earlier seasons, other competitions, roster changes, scrims and private practice may tell a different story.

## Read the uncertainty correctly

Each draw resamples whole series within league, preserving both clubs and all games. The same 40,000 draws serve both questions. Bounds use the 250th smallest gain, one-sided 95% family coverage by Bonferroni across eight comparisons. These bootstrap estimates assume that series within a league are exchangeable. Shared teams, patch changes, parent organizations and repeated matchups can break that assumption. A lower bound on a *difference* is unrelated to match win probability or to the reliability of any particular guess.

## Reproduce

From the extracted build, rebuild the two grade tables and 40,000 shared draws, check all 103,229 stored score decompositions and independently reconstruct season-level pair eligibility from earlier fives. This does not require an internet connection.

```sh
python3 -m metis.challenge_check
```

To rebuild from the public sources use [these calendars](CHALLENGE_CALENDAR.md) and the separate [model commands](CHALLENGE_LOCK.md) and [locked proposal and reveal steps](CHALLENGE_FORECASTS.md). Then run the two independent checks with those same input paths. The rank check compares the exact order and a tolerance of 10⁻¹² for floating-point groups. The public result object SHA-256 is `707e9edd7a28b775b565b02615ea6a6f0dd52b373d0a3de52d7da97a36e47730`.

```sh
cmp /tmp/proposals.json metis/open/challenge-forecasts.json
cmp /tmp/challenge-results.json metis/open/challenge-results.json
python3 -m tools.audit_challenge_drafts /tmp/metis-extra-calendar /tmp/metis-2026 /tmp/metis-calendar metis/open/challenge-results.json
python3 -m tools.challenge_margin /tmp/metis-extra-calendar /tmp/metis-2026 /tmp/metis-calendar --check
```

[Open data, transformations and rights](../metis/open/NOTICE.md) · [All forecast positions](../metis/open/challenge-forecasts.json) · [Complete labels, leave-outs and results](../metis/open/challenge-results.json)
