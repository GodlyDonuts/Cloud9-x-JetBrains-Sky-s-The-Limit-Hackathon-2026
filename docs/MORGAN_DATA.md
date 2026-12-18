# Morgan’s 2025 LCK starts

The pinned ChainCC export includes 101 Morgan starts at top for HANJIN BRION
across 38 reconstructed LCK series and 15 champions. These cover every BRION
game in the export’s admitted series. Rumble and Ambessa each appear 16 times.
Fiora and Shen each appear once. [Observed starts](../metis/open/morgan.json)

The window begins January 1, 2025 UTC and ends before January 1, 2026 UTC. It
includes the LCK Cup and rounds 1–5 as labeled by ChainCC. The shared
`replication.read_window` procedure indexed 555 LCK games and admitted all 555
in 209 series. No groups failed grouping, window or draft validation. This
procedure requires paired fixtures, sequential game numbers beginning at one,
stable teams and patch, and a matching ten-player draft on every map. It
reconstructs series from timestamps and game numbers. A missing final map
could evade the numbering check.

The projection requires the exact source handle `Morgan`, the `top` player
position, and the exact HANJIN BRION team name and team identifier. Both
ChainCC player exports lack a player ID field. The local 2026 LCS snapshot
confirms the exact Top handle for Team Liquid. Games of Legends independently
uses player ID 2545 for Morgan on both teams. In 2025 its January 15 LCK Cup
record against DRX includes the same K’Sante, Rumble and Renekton starts as
ChainCC. Its August 15 Gwen entry also agrees by date and pick, with the
opponent listed as DN Freecs instead of ChainCC’s DN SOOPers. The same profile
lists Morgan for Team Liquid against Cloud9 in the January 24, 2026 LCS
Lock-In. Morgan discusses the move from BRION to Team Liquid in a published
interview. These are identity checks. Every projected game comes from the 2025
ChainCC files. [2025 profile](https://gol.gg/players/player-matchlist/2545/season-S15/split-ALL/tournament-ALL/) ·
[2026 profile](https://gol.gg/players/player-matchlist/2545/season-S16/split-ALL/tournament-ALL/) ·
[Interview](https://www.sheepesports.com/us/articles/tl-morgan-it-s-good-for-me-that-i-can-better-control-my-condition-and-my-mindset-to-be-ready-to/en)

Each row carries the source game reference, UTC minute, source patch label,
game number, opponent and catalog champion. The series key is the first
game’s source reference. The rows report stage selections. They cannot
establish how frequently Morgan would select a champion if left open, how well
he played it, or whether the pick fits Team Liquid’s later roster and patches.
Use this history as an input to a draft assumption and assess that assumption
separately.

## Reproduce

Use Python 3.10+ and the same two local 2025 snapshots as the
[replication study](REPLICATION.md#reproduce-locally). The projection checks
both compressed SHA-256 digests before reading rows. The commands run offline.

```sh
python3 -m tools.morgan /tmp/metis-replication > /tmp/metis-replication/morgan.json
cmp /tmp/metis-replication/morgan.json metis/open/morgan.json
METIS_REPLICATION_SNAPSHOTS=/tmp/metis-replication \
  python3 -m unittest discover -s tests -p test_morgan.py -v
```

ChainCC, *League of Legends esports match dataset*, 2025 player and team
exports, accessed December 17, 2026. MĒTIS reconstructs and validates series,
selects the reported player and role, and retains the draft fields described
above. The adaptation is distributed under CC BY 4.0. The JSON includes source
filenames and checksums. [ChainCC open downloads](https://chaincc.lol/free/data) ·
[Collection methods](https://chaincc.lol/about/methodology) ·
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
