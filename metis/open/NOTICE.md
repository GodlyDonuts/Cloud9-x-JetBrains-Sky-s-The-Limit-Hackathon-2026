# Open match facts

`lcs.json` is a separate adaptation under
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) of
[LoL-Draft v2026.08](https://github.com/DeusExMachina1993/LoL-Draft/tree/v2026.08)
by DeusExMachina1993, itself adapted from
[Leaguepedia](https://lol.fandom.com/) contributors' ScoreboardGames and
PicksAndBansS7 ([CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/)).
Changes by MĒTIS include filtering to LCS, normalizing labels and draft order,
removing outcomes, projecting to essential fields and validating series.
Reproduce with tools/archive.py. No GRID material is included. The separate
transfer summary in ../public/transfer.json has its own methodology in
docs/FORESIGHT.md. No endorsement is implied.

The [earlier lineups comparison](../../docs/REPERTOIRE.md) joins each
earlier opposing draft to the role observations below. The adapted
comparison and examples are released under
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
The Dignitas timestamps are independent viewing notes. There is no
broadcast footage in the release.

## Player and lane observations

`players.json` is a separate adaptation of **ChainCC. League of Legends
esports match dataset. [chaincc.lol/free/data](https://chaincc.lol/free/data)
(accessed 2026-12-17)**, distributed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). ChainCC describes
its scoreboard sources on its [methodology page](https://chaincc.lol/about/methodology).
MĒTIS filters the 2026 player file to LCS games matched to the draft archive,
indexes by series and game, expands position names and retains only the public
game reference, player handle, champion, CS at 10 and 15, and total gold at 10
and 15. These are reported roles, not measured movement. The upstream file
can grow. Reproduce the joins and validate the pinned output with
`tools/players.py`. No endorsement is implied.

## Additional studies

The following are separate adaptations of **ChainCC. League of Legends esports
match dataset (accessed 2026-12-17)** under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
[Open downloads](https://chaincc.lol/free/data) · [Collection and transformation notes](https://chaincc.lol/about/methodology).

- `relay-evaluation.json` is MĒTIS model output using the roster windows and [public June draft](../../docs/RELAY.md). It contains calculated guarantees, reply names and counterfactual ban scans under the stated rules. The release preserves attribution to both inputs and the [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) terms on the adapted draft material.
- `earlier-roles.json` is a separate 2024–25 projection for the [roster exercise](../../docs/RELAY.md). It retains date, handle, champion, competition, club, opponent, map number and source ID after validating reported lineups against team picks. [Crosswalk and filters](../../tools/earlier_roles.py). These records support staff overrides and do not enter the 2026 player counts.
- `first-contact.json` joins public ChainCC 2026 team and player tables under CC BY 4.0. MĒTIS validates the role assignments, counts champion co-starts, retains selected game references and lineups, derives matched gold differences at minutes 10 and 15 and repeats the counts without a persistent club ID requirement. [Applied filters and limits](../../docs/FIFTH.md) · [Projection](../../tools/first_contact.py). The external games and film pages are editorial links.
- `last-seats.json` adds the observed pick and ban order to 94 of those 2026 games where either Team Liquid or Cloud9 selected second. The [rebuild](../../tools/last_seats.py) checks both sides and the complete set of second-seat game IDs. Roles are the assignments at game start. Accessed December 18, 2026.
- `roster-window.json` retains the 2026 public maps featuring at least one of the ten players in the [December roster exercise](../../docs/RELAY.md). Selection uses historical club, league, role and handle. MĒTIS validates team and role joins and retains the game ID, date, patch code, competition, game number, both teams, player and champion roles, team result and a record of excluded namesakes. Rebuild with `tools/roster_window.py`.
- `liquid-window.json` keeps all Team Liquid LCS and MSI games in the 2026 player file from June 14 through October 4 inclusive. MĒTIS keeps five reported player and champion assignments, UTC time, league, opponent, side, result and reference, then joins game number, first selection and pick order from the 2026 team file, and converts patch identifiers to public season numbering. [Review scope](../../docs/LIQUID_SCOPE.md) · `tools/liquid_window.py`.
- `morgan.json` contains 2025 LCK top appearances by Morgan at HANJIN BRION. We validated whole series, projected the date, opponent, patch, game references and champion, and removed scores and outcomes. [Identity checks and reproduction](../../docs/MORGAN_DATA.md).
- `playoffs.json` reconstructs and filters 17 later Cloud9 pick and ban sequences, retaining game references, group keys and dates. `tools/playoffs.py` also compares earlier ordering.
- `../public/reserves.json` joins 2026 team and player records, reconstructs series and publishes ranked scouting summaries plus scored outcomes. `../public/control.json` adds a conditional reference distribution for one-offs.
- `../public/replication.json` groups 2025 team and player records, reranks at four cutoffs and aggregates eligible appearances and coverage in Korea and China.
- `../public/resources.json` summarizes 2026 player shares at 10 and 15 minutes, fitted comparisons by role and later errors. See [resource study](../../docs/RESOURCES.md).
- `../public/tactics.json` pairs 2026 team rows and aggregates first-dragon comparisons under the frozen protocol.

`../public/clips.json` contains original manual notes, public event facts,
video time references and authored drills. The footage remains with its publisher.
See [sources and limitations](../../docs/PLAYOFFS.md). No footage from the broadcast or private telemetry is included.
The illustrated relief is a separate editorial interpretation of the map.
The unmodified champion splash and loading art, icon sheets and Map 11 PNG in `../public/riot/` are
Riot Games assets from [Data Dragon](https://developer.riotgames.com/docs/lol).
They remain subject to [Riot's policies](https://developer.riotgames.com/policies/general)
and are excluded from the software and data licenses. See [art provenance](../../docs/ART.md).
Each bundled font has a copy of its SIL Open Font License in `../public/fonts/`.

## Draft replay audits

- `../public/book-audit.json` is a separate [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) adaptation of LoL-Draft v2026.08 and Leaguepedia with the ChainCC 2026 CC BY 4.0 player-role and playoff records credited above. It selects first-seat Cloud9 drafts, freezes earlier player pools and compares modeled responses and observed actions.
- `../public/faults.json` is a separate [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) adaptation of the same LoL-Draft, Leaguepedia and ChainCC records. It identifies minimum changes to the role pools and contains counterfactual ban replays.
- `../public/review-budget.json` aggregates and transforms the ChainCC 2026 team and player files under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). It includes a count of ordering disagreements with the earlier archive. No source match rows are copied into the summary.

## Fourth-player data and map

`../public/movement.json`, `../public/board.webp`, `../public/survey.webp` and
`../public/ocean.webp` are separate
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) adaptations
of [Allocation Before the Clock](https://github.com/ZhengGao-30/lol-setups/tree/b782a79e2f34342c0f1722f6bb7990790201aa69/data),
© 2026 Zheng Gao, Zhenyu Liu, Yifan Yang and Xiaoyu Li. Game manifests
are adapted from [Leaguepedia](https://lol.fandom.com/) contributors'
[CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) data.
MĒTIS selects and joins scheduled objectives, aggregates anchor observations
and model comparisons, samples detector coordinates, estimates broadcast
offsets and illustrates navigation cells and buildings. See
[the study](../../docs/MOVEMENT.md). The data authors request noncommercial
use. No individual identification or evaluation is intended.

The Ocean Drake timeline contains original observations from the
[June 13, 2026 broadcast](https://www.youtube.com/watch?v=SO-B2H9Pko4&t=1188s)
and a cross-check against the [Games of Legends event log](https://gol.gg/game/stats/79297/page-timeline/).
Times, approximate zones and limits are in [the contact study](../../docs/CONTACT.md).
No footage, audio, frames or VOD downloads are included.

MĒTIS is not endorsed by Riot Games and does not reflect the views or opinions
of Riot Games or anyone officially involved in producing or managing Riot Games
properties. Riot Games and all associated properties are trademarks or
registered trademarks of Riot Games, Inc.

## Ban-release study

`release-weights.json` contains fitted coefficients derived by MĒTIS from
[ChainCC's League of Legends dataset](https://chaincc.lol/free/data) under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), accessed
December 17, 2026. We validated complete series, computed rolling
organization and competition counts, and fitted three conditional ranking
rules. Training ends before October 1, 2026. The [protocol](../../docs/RELEASE_PROTOCOL.md)
explains the holdout. No endorsement is implied.

`releases.json` adapts the same two 2026 files under CC BY 4.0. We
reconstructed draft prefixes for DCGI and Worlds, filtered invalid series,
ranked champions, joined the opening picks and summarized comparisons by
event, seat and historical champion. See the [study and reproduction
instructions](../../docs/RELEASE.md). These data contain no GRID material.

`release-inputs.json` contains historical count vectors and earlier-ban
indicators from the same adaptation of ChainCC 2026 data under CC BY 4.0.
See `tools/release_inputs.py` and [the projection](../../docs/RELEASE.md#recompute-a-call-offline).

The Infernal study contains independent timing and health-bar observations
of the [LoL Esports Latinoamérica broadcast](https://www.youtube.com/watch?v=iFmz2yFuQbw),
cross-checked with the [Games of Legends timeline](https://gol.gg/game/stats/83599/page-timeline/).
[The study](../../docs/INFERNAL.md) credits mechanics, sources and limits.
No footage or broadcast frames are distributed.

## Turn-17 ranking

The closing-pick model in `closing-weights.json` was fitted using earlier
[ChainCC](https://chaincc.lol/free/data/) professional team and player tables
from 2024 and 2025, accessed December 17, 2026 Eastern, under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). No endorsement.
Changes include independently grouping fixtures, projecting public drafts,
constructing features and fitting a regularized model. See [development
records](../../docs/CLOSING_DEVELOPMENT.md) and [the schedule cross-check](../../docs/CLOSING_CALENDAR.md).
The separately retrieved Leaguepedia calendar is an adaptation of Leaguepedia
contributors’ data under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).

The file `closing-forecasts.json` is a separate adaptation of ChainCC’s open
draft records, combined with [Leaguepedia contributors’ fixture metadata](../../docs/CLOSING_CALENDAR.md)
to check boundaries and earlier cutoffs. Retrieved December 17, 2026 Eastern.
This transformed forecast ledger is under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).
It contains observed openings, model suggestions and derived historical counts.
The [forecast lock](../../docs/CLOSING_LOCK.md) documents the transformation.

`closing-results.json` contains the subsequent three public draft actions for
the ranked cases, paired scores and aggregate resampling results. It is a
separate adaptation under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/)
of the same ChainCC 2025 team table and Leaguepedia fixture metadata. See the
[ordered action cross-check](../../docs/CLOSING_ORDER.md) for source agreement,
coverage, exclusions and limitations. There are no video frames in these files.

`closing-history.json` and `closing-lcs.json` are separate adaptations under
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). They combine
[ChainCC. League of Legends esports match dataset](https://chaincc.lol/free/data/),
team and player tables from 2024–26, retrieved December 17, 2026 Eastern under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), with the `lcs.json`
and `playoffs.json` sources credited above. Those include LoL-Draft v2026.08
by DeusExMachina1993 and Leaguepedia contributors. Changes include joining
games to their draft seats, replacing handles with internal integers in the
history, reconstructing Fearless exclusions, applying an earlier model and
attaching the observed endings only after ranking. See the
[Cloud9 replay notes](../../docs/CLOSING_LCS.md) for coverage and limitations.
External video links are editorial references to the LCS broadcasts.

`closing-margins.json` is a separate [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
adaptation of the public inputs above. It applies the frozen weights to each
opening, preserving candidate order and six groups of weighted terms in a
compressed representation. See [score comparisons](../../docs/CLOSING_MARGIN.md).

The `first-pair-weights.json` coefficients are fitted on the public 2024–25
[ChainCC. League of Legends esports match dataset](https://chaincc.lol/free/data/),
accessed December 17, 2026 Eastern under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
The transformation uses the development fixtures, builds within-club candidate
pairs, derives earlier role and frequency features and fits a ranking model.
The [fit lock](../../docs/CHALLENGE_LOCK.md) details selection and limitations.

`challenge-forecasts.json` adapts the public 2024–26 ChainCC tables under
CC BY 4.0 and [Leaguepedia contributors' schedule](../../docs/CHALLENGE_CALENDAR.md)
under CC BY-SA 3.0. It also uses the outside league filters and checks
described under `closing-history.json`. The transformed ledger with ordered
opening records and derived model rankings is under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
See [the forecast record](../../docs/CHALLENGE_FORECASTS.md). Accessed
December 17, 2026 Eastern. No endorsement is implied.

`challenge-results.json` joins those public predictions with the remaining
draft actions and derives scores at the club and map level. The separate
`challenge-margins.json` summarizes additive components of 103,229 earlier
candidate scores. Both adapt the same ChainCC and Leaguepedia sources as
`challenge-forecasts.json`. They are released under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
[Results, errors and reproduction](../../docs/CHALLENGE.md).

`challenge-seats.json` adds a [supplementary first-pick check](../../docs/CHALLENGE_ORDER.md)
to the same inputs. It compares the game's order to Leaguepedia contributors'
MatchScheduleGame and PicksAndBansS7, records agreement or conflict for each
map and reruns the earlier histories with alternate assignments. Retrieved
December 18, 2026 UTC. This adaptation is under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
Games of Legends pages are separate editorial links, outside the dataset.
