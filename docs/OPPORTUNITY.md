# Earlier draft choices

A coach can scout one bench's opening bans, opening picks, closing bans or closing picks by game number. Historical seat means first or second selection in each recorded game. The team keeps its identity when seats switch. The report uses the Series room's date and patch settings. All observations come from the bundled public LCS draft archive. [Data attribution](../metis/open/NOTICE.md)

For each champion, each admitted game contributes exactly one state. Check the team's first and last turns in the selected phase.

| State | What the record shows |
| --- | --- |
| Unreleased | The [Riot patch roster](ROSTERS.md) did not include this champion. |
| Locked | Either team picked the champion in an earlier game of this series. Open the source game and turn to see who picked it. |
| Used before our first turn | Either team had already banned or picked the champion in the current game. |
| Chosen | The selected team used a ban or pick on the champion during this phase. |
| Removed during the phase | The other team banned or picked the champion between the selected team's first and last turns. The selected team had some time to act before the removal. |
| Available at our last turn | The champion was still on the board when the selected team finished the phase. |

A chosen-versus-not-chosen count compares **chosen** with **available at our last turn**. The other four states stay visible in the game total. A phase containing consecutive actions still counts at most once for a champion. Prior picks lock across seats and UTC dates within a series. Bans clear at the next game and locks clear at the next series.

The archive shows draft actions. Availability here means the public roster includes that champion and the recorded actions and prior locks leave the champion unused at that point. Tournament-specific disables, bugs, player pools and live draft intentions are outside the archive's evidence. Choosing a champion in one phase depends on how the draft reached those turns. These counts describe that history and cannot estimate a future choice probability. Whole series must qualify for the underlying evidence window, including the six-hour buffer. The held-out playoff replay never contributes observations.

## Use the drawer

In [Series room](http://127.0.0.1:8765/#series) choose **Was it available?**. The view opens for the opponent, the current game and draft phase. An exact champion search carries over even for a locked pick. Otherwise the initial champion has the most choices at this phase among the champions still on the board, with alphabetical ties. Pick a game in the strip to inspect the opponent, turn and source, including an earlier game responsible for a lock. Keyboard users can return to the strip from the detail.

Opening an assignment and selecting its champion instead starts on that team's actual pick phase. Changing any of the five filters keeps your working draft intact. The app makes no external request for this view.

## Two results to inspect

With the fresh Series room cutoff on **September 1, 2026**, all patches and both historical seats, Cloud9 picked **Orianna** during opening picks in **3 of 22 G1 drafts**. In 15 games she was used before Cloud9 opened picks. The opponent removed her during the phase in three more, leaving **three picks and one pass**. The pass was August 16 against FlyQuest, when Orianna remained unused through Cloud9's opening picks. Cloud9's second-seat split contains two picks and zero passes among six games, with four prior removals.

For **Team Liquid**, **Jarvan IV** appears in **three opening pick decisions across 13 G3 drafts**, all from first selection. Six drafts already had him locked and four used him before Liquid's first turn. That leaves three picks and zero passes. Liquid's six second-selection G3 drafts contribute zero comparable choices. The three picks are worth checking when preparing a first-seat G3 line. The record contains too few comparable choices to generalize across seats or patches.

The samples above include 61 Cloud9 games and 64 Liquid games in total, with one G5 per team. Some earlier filtered views yield zero comparable games.

## Reproduce locally

From the repository root, run the targeted suite using the bundled archive.

```sh
python3 -m unittest discover -s tests -p test_opportunity.py -v
```

To inspect the underlying report, run:

```python
from metis.lab import context
from metis.opportunity import report

state = context({"prospective": True, "before": "2026-09-01"})
result = report(state, bench="S", phase=1)
print(result["champions"]["Jarvan IV"]["byGame"][2])
```

Bench `F` selects Cloud9 and `S` selects the opponent. Phase values `0` through `3` follow draft order. An optional historical `seat` accepts `F` or `S`. The champion history aligns with the newest-first game list. A row gives a status and zero-based turn. For a locked champion the third value gives the source game number in the same series. Game rows include the archive index and the Oracle's Elixir match reference when present.
