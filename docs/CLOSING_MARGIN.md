# Why the model put one pick ahead

A coach can name any two champions in the turn-17 candidate pool and see how the same model treated them on that opening. The full rank can grade a call after the coach locks it in. The observed pick is graded separately at the reveal. The model order is fixed before the intervening selections, so a champion that gets taken at turn 18 or 19 retains its original rank.

In the first Cloud9 example, the model put Rumble first and Ornn second. The raw gap was 0.344 in favor of Rumble. Open-role evidence favored Ornn by 1.144. Field and patch evidence favored Rumble by 0.927 and fourth-pick pairings added 0.441. Rumble was taken on 19 and the recorded last pick was Ornn. In the next game, Shen placed third. Ambessa led Shen by 0.023 even though the open-role group favored Shen by 0.558. Shen was the recorded last pick and missed the model shortlist.

## Reading a difference

The frozen model calculates a raw log score by summing 60 products of a feature value and a fitted weight. Each row uses the original candidate pool, time cutoff, fitted weights and alphabetical tie-break. The explanation subtracts the two champions' scores on the same board. Positive values favor the first named champion in the model. The scale is the raw score scale, before any normalization. These values describe the fitted model's evidence, with no estimate of win chance, causal effect or tactical value.

| Group | Terms carried into the score |
| --- | --- |
| Open role | How the candidate's historical roles fit the unfilled slot, with flex and late-role evidence. |
| Field and patch | Pick frequency by time window, season, league and patch. |
| Draft timing and bans | Late picks, last picks, second-selection history, field bans and first- and second-seat bans from earlier maps in this series. |
| Team and player history | Prior picks and bans involving the team with last pick, and observed use in likely roles by that team and its players. |
| Picks on this board | Prior ally and opponent combinations, their frequency relative to field use, and estimated lane contention. |
| Fourth-pick pairings | How often the candidate and the already shown fourth pick appeared together or closed a draft, and in how many same-team or other-league examples. |

All 60 weighted terms contribute exactly once. Each group is summed with `math.fsum` before subtraction. The original `math.fsum` over all 60 terms determines rank and total score. Adding the six displayed differences can vary from the raw gap through machine rounding or display rounding. A group mixes features with separately fitted weights, so its sign describes the combined push on this comparison.

## Offline API

`metis.closing_margin.options(key)` returns all model candidates in alphabetical order. `ranked(key)` returns the same names in descending model order. Keys `c<app ID>` and `t<index>` use the replay menu's identifiers. `contrast(key, a, b)` returns the shape below, with one-based ranks, the raw unrounded score gap and six factors sorted by absolute magnitude. The example rounds numbers for readability.

```json
{
  "a": "Rumble",
  "b": "Ornn",
  "rankA": 1,
  "rankB": 2,
  "gap": 0.344,
  "factors": [
    {"label": "Open role", "value": -1.144},
    {"label": "Field and patch", "value": 0.927},
    {"label": "Fourth-pick pairings", "value": 0.441},
    {"label": "Picks on this board", "value": 0.148},
    {"label": "Team and player history", "value": -0.117},
    {"label": "Draft timing and bans", "value": 0.088}
  ]
}
```

The functions read no outcome fields. Use `board_contrast(board, weights, a, b)` for a working model `Board` before advancing its chronology. It uses the candidate pool already set on that board.

## Provenance and reproduction

The archive covers 420 valid openings from the locked 2025 study and all 78 local Cloud9 replays. The locked study keeps its quarantined fixtures in the evaluation denominators. A quarantined fixture has no valid turn-17 rank to explain. The model weights, forecast archive and Cloud9 replay archive are unchanged. The builder reads public snapshots and the exact local public history used by `Ranking`, and never fetches data. [Trial lock](CLOSING_LOCK.md) · [Public snapshot preparation](CLOSING_DEVELOPMENT.md) · [Open data notices](../metis/open/NOTICE.md)

The bundled JSON maps replay keys to individually compressed rows. Each row keeps the ranked champion IDs, original full-precision total scores and six full-precision IEEE-754 binary64 values per candidate. Byte planes group similar positions before LZMA2 compression and Base85 encoding. The reader validates the file's SHA-256 and its bindings to both studies, the coefficients, the local history and the feature groups. It decodes one row on demand and caches up to 32 decoded rows.

Run with Python 3.10 or later and the pinned public 2024 and 2025 snapshots and fixture index used by the trial. Choose a new output path for the rebuild.

```sh
python3 -m tools.closing_margin /path/to/public/snapshots /tmp/rebuilt-margins.json
cmp /tmp/rebuilt-margins.json metis/open/closing-margins.json
python3 -m unittest discover -s tests -p 'test_closing_margin.py' -v
```

The builder matches the complete published forecast record, including the pool hash and every shortlist, for each of the 498 rows. It also checks the complete rank and each score against a separate pass with the original score formula and round-trips every packed row without loss. The tests verify the archived ordering, the pool hash, the two frozen model names, and the score decomposition across the entire archive.

The rebuild took 16.62 seconds locally and matched the bundled 3,942,917-byte file byte for byte. Its SHA-256 is `66a27e70448bdb03fe7d4ce0959411c574a16215f5ff38226f515941c2207ff8`. Compression bytes can depend on the linked liblzma version.

## Reading the archive on other runtimes

The original binary score rows were built with CPython 3.11 on macOS. The
[Python 3.12 summation change](https://docs.python.org/3/library/functions.html#sum)
affects some low-order bits of sums inside the frozen feature calculations.
A rebuild can therefore differ in compressed bytes across interpreters.
The shipped historical rows are read verbatim. Use the following comparison
to check a local recomputation against them.

```sh
python3 -m tools.closing_margin /path/to/public/snapshots --check
```

This checks every candidate in order, including those below the shortlist.
Only scores and individual group totals have an absolute tolerance of
`1e-12`. It rejects a nonfinite difference, any name moving by even one
place, a changed candidate set or a different stored observation. The
separate byte-for-byte check applies to repeat builds in the original
environment.

The full local check on Python 3.10, 3.11, 3.12, 3.13 and 3.14 matched
**67,843 candidate positions** on each interpreter. The largest absolute
change in a total or a group was zero on the first two and `2.22e-15` on
the other three. The test initially asserted bit identity for two comparisons
and failed once on each of the last three versions. The revised check still
requires exact names, order, ledger contents and rank, with the stated
tolerance on score arithmetic. No coefficients, features, signals, prediction
files or outcome data changed.
