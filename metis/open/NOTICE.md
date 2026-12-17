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
