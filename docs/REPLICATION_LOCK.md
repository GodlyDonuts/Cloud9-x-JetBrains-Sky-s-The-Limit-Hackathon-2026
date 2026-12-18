# Locked reserve replication forecasts

The [replication protocol](REPLICATION_PROTOCOL.md) was committed privately at `1d647c9` before the prior-only manifest was constructed. Its SHA-256 is `cd3b11f9a8bffee2fdb50b6067830fde175aaef1d392ec41c4581da289145354`. The canonical JSON forecast SHA-256 is `81c432c8ec43da090640861176ee153c405036e54295c98c45f5be8ae62697aa`. The runner reconstructs this digest from the pinned exports and refuses to score a different manifest.

| Cutoff UTC | LCK teams | LCK candidates | LPL teams | LPL candidates |
| --- | ---: | ---: | ---: | ---: |
| 15 February | 10 | 1,239 | 16 | 2,154 |
| 10 April | 10 | 1,470 | 16 | 2,349 |
| 25 July | 10 | 1,527 | 14 | 2,251 |
| 8 September | 10 | 1,559 | 14 | 2,289 |

All eight blocks use the dates and rankings written in the protocol. Later forecasts can use games from a previous holdout when those games are already in their history. At this checkpoint no holdout score had been generated. The full manifest stays outside Git under `/tmp/metis-replication`. The protocol and manifest digest document an internal chronology.
