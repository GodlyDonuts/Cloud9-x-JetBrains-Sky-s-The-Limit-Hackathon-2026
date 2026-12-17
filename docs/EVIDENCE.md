# Local evidence

The optional GRID demonstration in the Evidence room uses an original fictional archive. The main product uses the [open match sources](../metis/open/NOTICE.md). The GRID reader can process a participant’s local LoL starter checkout. Implementation and tests used schema documentation and invented envelopes, including a compressed fixture. Acceptance rates and telemetry coverage on licensed files are unmeasured.

## Run the fictional example

From the repository root, run the report and then reveal the later series explicitly.

```sh
python3 -m metis.evidence --synthetic --cutoff 2026-11-01
python3 -m metis.evidence --synthetic --cutoff 2026-11-01 --reveal-through 2026-11-04
```

Meridian’s November 1 report covers six series and nine games. Five of the six series yield a usable dragon setup window. Two show convergence, three are counterexamples, and one series lacks fresh samples. The 95% interval for convergence among the five observed windows is 11.76% to 76.93%. The explicit reveal includes one later series and excludes one that crosses the cutoff. These results describe only the fictional input.

Run the evidence regressions with `python3 -m unittest discover -s tests -p 'test_evidence.py' -v`. The compressed test uses the `zstd` executable to generate a temporary synthetic file and skips if the executable is absent.

## Run on the licensed starter

Read the starter license first and keep the checkout and reports outside this repository. The command reads local files, requires no credentials and makes no network requests. Use Python 3.14 or newer for standard-library decoding. Python 3.10 to 3.13 can use the `zstandard` package or a `zstd` executable on `PATH`. [Starter data license](https://github.com/cloud9esports/stl-hackathon-2026-grid-starter/blob/main/LICENSE.md)

Set `GRID_ROOT` to the absolute path of the checkout, or pass `--grid-root`. Use a stable LoL team ID from your copy of the metadata. Start with explicitly selected series to keep a first pass small.

```sh
python3 -m metis.evidence \
  --grid-root "$GRID_ROOT" \
  --team "$TEAM_ID" \
  --series-id "$SERIES_ID" \
  --cutoff "$CUTOFF_UTC" \
  --output "$PRIVATE_REPORT"
```

Repeat `--series-id` to constrain the input to several series. Without it, the command selects LoL files matching the team ID in the game index. `--patch` matches the recorded patch exactly and `--roster` matches a complete five-player roster by comma-separated IDs, in any order. A date denotes midnight UTC, and a date-time must carry a timezone. Provide `--reveal-through` only when opening the later observations. Treat the output as a private extract and keep it local.

## Admission and chronology

- The adapter selects `lol/events_{seriesId}_grid.jsonl.zst` via `lol/series.csv` and joins `meta/games.csv` on the LoL title, series, game and session. It streams the feed through a validating decoder and checks session framing, sequence continuity and series identity.
- A session needs a GRID-valid completed best-of series, consecutive completed games, consistent game and series winners and scores, five identified participating players per team and ten distinct champions per game. The final game IDs must agree with the game index. The adapter prefers the indexed game number and patch when available. It can read an explicit patch in the game's `titleVersion` field when the index leaves the patch blank. A rolled-back game cannot contribute. One valid session may survive a separate invalid restart, and two valid competing sessions make the file ambiguous.
- A game can contribute to player pools even when its draft-action record or telemetry is incomplete. A complete draft has 20 distinct champion actions ordered by unique numeric slots, with five picks and five bans per team, and its picks agree with both final rosters. Zero-based draft slots are accepted. When the snapshot fails those checks, the adapter can recover a complete draft from attributed team pick and ban events in feed order. Ambiguously routed or reversed draft events prevent event-based recovery. Tournament-specific draft order and series lock rules require separate verification.
- The cutoff admits only series whose final envelope timestamp precedes it. This is a retrospective availability proxy because the archive gives event times and lacks historical delivery timestamps. The later reveal includes only series that start on or after the cutoff and finish before the reveal horizon. Crossing series enter neither slice for that comparison. Opening a reveal preserves the pre-cutoff pools and macro fields.
- A local report’s `audit` covers the selected files across the whole requested archive. This diagnostic scope includes rejected sessions independent of cutoff. The analysis uses `quality`, `pools` and `macro` built from the pre-cutoff slice.

The reader uses the documented envelope, full-state, game-index and clock fields. It uses an explicit player ID from the acting event for objective attribution and joins by stable IDs. Missing identity, ambiguous game routing, or objective reversal makes the affected measurement unavailable. [Starter schema and caveats](https://github.com/cloud9esports/stl-hackathon-2026-grid-starter#the-grid-event-format) · [GRID series state schema](https://docs.grid.gg/public/documentation/api-reference/live-data-feed/api-reference-series-state-api)

## What the report measures

**Player pool.** For each player, count observed games per champion over that player’s eligible appearances. Show distinct series, patch values, explicit role fields where present, and linked game identifiers. Missing or conflicting role data stays empty. A champion’s absence from the report is unobserved in the selected cohort. Use separate coaching judgment to approve a player’s options for a draft.

**First dragon.** Record the first observed dragon capture when its event has an integer `clock.currentSeconds` between 5:00 and 15:00. Envelope time provides chronology, and game-clock seconds provide elapsed game time. Attribute the capture only with a matching roster player ID. Report examples in which the selected team took the capture and counterexamples in which the rival did. Captures describe realized outcomes within the available feed, with unknown attribution and missing clocks counted separately. Games with reported Baron, Herald and grub events provide supplementary coverage counts by objective kind.

**Dragon setup.** Look at the selected team 30 and 10 game-clock seconds before that capture. At each anchor, require a position for all five players no older than five seconds, at or before the anchor. A sample requires an explicitly moved player or a position change in the event delta with coordinates in the accompanying state. Normalize positions using map bounds. The lower-river proxy is a radius of 0.14 around normalized coordinates (0.64, 0.29). Convergence requires at least three players there at the second anchor and a gain of at least two since the first. The alternate spatial observation counts two or more players in the upper-side region at the second anchor. Examples and counterexamples include both sets of positions and the actual sample seconds.

**Compatibility limits.** The published schemas do not establish the shape and per-patch density of every LoL event in the archive. Some valid feeds may lack a recoverable draft, explicit position deltas, fresh game clocks, map bounds, active player status or recognized patch values. The admission gate also requires complete sequence and score evidence, so a sequence gap can exclude a feed with a plausible final result. Use the local report's audit and missingness counts to assess actual coverage.

**Uncertainty.** Wilson intervals use the first eligible game in each series as the sampling unit, which limits repeated counting of the same series. They describe the observed windows and rely on independence between series. They cannot correct for selective coverage, repeated rosters, side, patch, game state or opponent strength. The spatial proxy labels co-location near a capture. It does not establish intention, vision, pressure, a conscious objective trade, success probability, or why a draft won. A setup counterexample can include a team already present at the first anchor.

## Report interface

The JSON uses `schema_version` 1. Top-level `source` is `synthetic` for the generated archive or `observed` for the local GRID adapter. `query` records the selected cohort. `pools[].picks[]` exposes player and champion sample support, and `macro.first_dragon` and `macro.dragon_setup` carry denominators, missingness, intervals and examples. An empty interval is `null`. With explicit reveal, `reveal.games[]` contains later observed champions, game result, consistent draft actions when available, and picks already used in earlier games of that series. The prior picks are input for checking a chosen Fearless policy.

In **Evidence → Macro evidence**, open a setup window for paired overhead views with a Riot map option. Select a champion to follow the same slot. The two targets use capture time minus 30 and 10 seconds. The ledger shows the actual sampled clocks, each up to five seconds earlier than its target. The client checks that samples, zones, counts and classifications agree before drawing imported windows. It allows a 0.00071 radius tolerance for rounding two coordinates to three decimals. Small leader lines only displace a label from its observed point. The illustration approximates the normalized map bounds. No movement between samples is inferred. The bundled example is synthetic. Local reports stay in the browser tab until unloaded or refreshed.

The scout report contains descriptive measurements. The coach’s draft utility model and candidate discovery evaluation are separate.

Match data is provided by GRID. This project is not endorsed by Riot Games.
