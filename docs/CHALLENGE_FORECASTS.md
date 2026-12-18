# Forecast record before the outcome join

[Locked code and rankers](CHALLENGE_LOCK.md) in `366f132`. Two separate Python 3.11 processes with hash seeds 1 and 324 reproduced [the forecast file](../metis/open/challenge-forecasts.json) byte for byte. Both used only the pinned public histories and schedules. The [source notice](../metis/open/NOTICE.md) applies.

- Object SHA-256 `375a97bc5c363e81966f1e98c1ed33afb935d8cbe700437282f510d2d5322c0d`. File SHA-256 `02cac2be2f61c59dd8ade2672516a46cff4b72f95550f98e6c3452e3e2a01bd5` including the final line feed.
- 279 series and 558 club opportunities. 343 of 366 LCK CL and 160 of 192 NACL club opportunities had at least one candidate. All 55 blanks stay in the comparison.
- 745 drafts. All five methods issued two names at 725 openings. Whole-fixture quarantines account for 16 maps due to missing bans and four due to repeated actions. All 20 stay in the comparison. Historical map counts for the closing ranker ranged from 4,493 to 7,381.
- This file contains predictions, their evidence and the known start of each draft. An earlier game's picks can enter a later game's lock set. No field scores or marks a hit. A separate command joins the actual choices. The project cannot provide external proof of blinding. This is a time-ordered retrospective test.

Use a fresh output path after recording the checksum.

```sh
python3 -m tools.challengers /tmp/metis-extra-calendar /tmp/metis-2026 /tmp/challenge-results.json --reveal metis/open/challenge-forecasts.json --expected 375a97bc5c363e81966f1e98c1ed33afb935d8cbe700437282f510d2d5322c0d
```
