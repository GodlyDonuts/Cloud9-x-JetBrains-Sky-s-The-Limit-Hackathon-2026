# Before opening the last three picks

The [decision protocol](CLOSING_PROTOCOL.md) was committed as `10e790a`, the development comparison as `e89068d`, and the model choice, fitting results and scoring implementation as `91a5857`.

The [forecast file](../metis/open/closing-forecasts.json) records the predictions at the turn-17 boundary. The file SHA-256 is `c247a4d4134dd79cbff4411470a37eb168c00b1f1811672d59cd99d79e6c66b4`. Its canonical JSON object digest is `2d2fd27c3e780d426973581a274a8fc987321efdfedc7d8bb755a3f16fbdafbc`. The independent implementation verified each of 420 forecast openings, the historical candidate pool, each proposed name’s legality under the observable restrictions and the four baselines.

Among the 435 primary maps, 271 LCP and 149 LTA South received forecasts. Missing draft actions in five LTA South series exclude those entire fixtures from historical evidence and shortlist generation. All 15 affected maps remain misses for each method. This exclusion and the missing January fixture are distinct. None of the 30 single-game fixtures are prediction targets.

Each row includes earlier evidence in the order team picks in this calendar year, field picks in the last 42 days, previous same-team starts of the duo this year, distinct foreign teams with this duo within 56 days, and earlier last picks across loaded games. The role field is the model's inferred open role. The transfer list includes eligible champions with no current-year prior co-start and at least two foreign teams meeting that condition. These are unordered duos regardless of assignment. The file is intended for checking prior conditions. Game IDs for a long fixture will correlate with series length. Ranking receives no future game identifier, game count or final lineup.

This is a retrospective analysis of public games. Data preparation and quality checks necessarily read the draft tables. The ranking interface excludes the held-out selections and the score is opened in a separate invocation. A commit and checksum provide an audit trail, without external blinding.

```sh
python3 -m tools.audit_closing /tmp/metis-calendar --predictions metis/open/closing-forecasts.json --cohort targets --stride 1
python3 -m metis.closing_trial /tmp/metis-calendar /tmp/revealed.json --reveal metis/open/closing-forecasts.json --expected 2d2fd27c3e780d426973581a274a8fc987321efdfedc7d8bb755a3f16fbdafbc
```
