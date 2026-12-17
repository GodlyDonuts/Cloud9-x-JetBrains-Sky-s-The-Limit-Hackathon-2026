# What a fourth pick gives away

In Cloud9’s August 30 game three against Shopify Rebellion, Ornn, Nautilus and Varus were visible at turn 16. The prior roster had no Ornn starts on either Fudge top or Contractz jungle. Treating the draft as impossible would hide a consequential coaching choice.

Open **Draft lab → Match → Study the Ornn flex**, or use `#replay/209`. This example was selected after inspection.

- **Top only.** Fifteen earlier LCS series show Ornn top. Shopify has 20 modeled closing pairs. Ambessa + Sylas for Cloud9 holds three checks as a fixed pair.
- **Jungle only.** The earlier data contains Ornn jungle in two LCS series, both on LYON’s Inspired. See [February 27](https://gol.gg/game/stats/74855/page-fullstats/) and [May 24](https://riftwise.gg/match/lcs-2026-spring-playoffs-round-1-2). Shopify has 28 modeled closing pairs. Taking Ambessa fourth removes the earlier fixed finish.
- **Both.** None of the 48 pairs work under both placements. Seven of the 13 possible fourth picks remain ambiguous. Sejuani + Sylas for side pressure holds two checks regardless of the fourth pick, tying the two-plan minimum. This is a role-pool sensitivity, with no claim of likely adoption or of a safe matchup.
- **Reveal.** In [the recorded game](https://www.youtube.com/watch?v=8EGlVB9HA6s), Azir kept both roles open in this model. Cloud9 took Sylas and Wukong. Contractz finished with Poppy, outside the assumed pool. Fudge played Ornn top. The assumptions were too narrow even though the model covered the fourth pick.

Select **Ambessa** to see the seven compatible last picks before Cloud9 intervenes. Apply both role permissions and take the fixed pair into Practice. A blind drill asks the drafter to distinguish an ambiguous fourth pick from one that rules out a role. The answer key comes only from the chosen pools. Ambessa → Sejuani + Sylas → Mel is a legal rehearsal. Its hardest reply ties on two checks. The stronger historical counterexample in `#replay/92` has a five-check result and misses both Leona fourth and Yorick last.

## Earlier evidence and explicit overrides

The [protocol](VISIBLE_PROTOCOL.md) fixes the compared pools, measures and grouping. For each side, enumerate all injective assignments of the three visible champions. A proposed change may admit a missing role only for a visible champion. A remaining pair of roles must have different available champions. Retain all distinct smallest sets of changes, honor vetoes and count overlaps before pooling alternatives. An observed player start is never added. The UI requires a staff action to adopt any assumption.

The default dates and restricted playoff cutoff follow the [draft audit](BOOK_AUDIT.md). Each policy builds its candidate menus before joining historical lane labels or the last four actions. An actual fourth-pick hit requires both a scorable two-route Cloud9 decision and admission of the pick. A pair hit additionally requires the opponent’s two picks to complete a legal five in isolation. The four-action suffix can still include an unsupported Cloud9 pair.

| Source | Scorable / 43 | Series / 23 | Raw S4 candidates | S4 candidates on scorable games | Fourth covered | Pair covered |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Player record | 12 | 10 | 229 | 182 | 11 | 7 |
| Catalog | 27 | 16 | 421 | 379 | 22 | 11 |
| Earlier LCS | 26 | 15 | 406 | 373 | 21 | 11 |

For the six playoff games in three series the same rows give 2, 6 and 6 scorable windows across 2, 3 and 3 series. There were 45, 116 and 116 gated fourth-pick candidates, covering 1, 3 and 3 actual fourth picks and 1, 2 and 2 pairs. Neither variant lost a strict window. Both add more than 190 candidate replies across all scorable windows for four additional pair hits. These increases in coverage give little support for calling a particular pick.

| Source | Extra role permissions | Matched | Wrong | Unlabeled | Windows with ties | Opponent ties |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Catalog | 38 | 27 | 7 | 4 | 3 | 1 |
| Earlier LCS | 31 | 23 | 3 | 5 | 3 | 2 |

The diagnostic counts all changes including partial repairs, on both teams. The absent labels are all playoff cases. All tied opponent menus are disjoint on pairs. No new pair required combining multiple tied repairs.

The first changed failure is February 8 against FlyQuest. Admitting Ryze mid gives the opponent two pairs and no supported Cloud9 finish. Sion is admitted top but appeared bot. The first newly scorable catalog pair miss is April 4 against LYON. The catalog adds Caitlyn bot despite zero prior series at the cutoff. It covers Ryze fourth and misses Ornn last. The first newly scorable earlier-LCS pair miss is the April 25 Aurora study.

## Reproduce

```sh
python3 -m metis.visible
python3 -m unittest discover -s tests -p 'test_visible.py' -v
python3 tools/coach_pdf.py output/pdf/metis-roles.pdf --scenario roles --minutes 60
```

The tests use a separate exhaustive five-slot enumerator across all 43 windows and three policies. They corrupt later records to guard the cutoff, test manual overrides and recheck positive fixed finishes against unordered opposing pairs. The PDF tool needs Playwright with Chromium. [Sources and license](../metis/open/NOTICE.md)
