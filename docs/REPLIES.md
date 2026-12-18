# Which fourth pick should we rehearse first?

Use the reply order to choose a few branches to inspect. The adverse-reply search evaluates every modeled branch. In the held-out public LCS replay, the ranking missed its predictive criteria. The simpler version scored higher on this sample.

## Public LCS replay

The [frozen protocol](REPLY_PROTOCOL.md) uses complete prior series for estimation and includes every eligible series beginning June 1, 2026 or later in the archive. The 66 test games came from 27 series. The patch distribution was 13 games on 26.11, 9 on 26.14, 19 on 26.15, 15 on 26.16 and 10 on 26.17. The validity checks rejected no series. [Source and attribution](../metis/open/NOTICE.md).

All 66 observed S4s were in the catalog and passed visible draft legality. The stricter menu contained 42 of them across 24 series, for **63.6% coverage** with a 95% series-clustered interval of **50.0% to 77.6%**. The menu required historical club use and compatible five-role completions for both teams. There were three empty menus and 21 additional games where the menu omitted the observed fourth pick. Mean menu size across all games was 19.8, ranging from 0 to 38.

| Ranking | Top 1 / 42 | Top 3 / 42 | MRR in menu | MRR across all 66 | Conditional MRR minus comparator (95% clustered interval) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Conditional S4 | 5 | 13 | .279 | .178 | |
| League S4 | 2 | 12 | .226 | .144 | +.053 (−.002 to +.122) |
| Club use | 3 | 12 | .236 | .150 | +.044 (−.039 to +.125) |
| Recent league S4 | 1 | 12 | .230 | .146 | +.050 (−.005 to +.108) |
| Context-free S4 | 6 | 14 | .298 | .189 | −.018 (−.070 to +.029) |

Mean reciprocal rank (MRR) credits a first-place prediction with 1, a second-place prediction with 1/2 and so on. Across all games, menu misses count as zero. The gate required 70% menu coverage and a positive paired lower bound against each of the three simple baselines. Coverage fell short, and all three intervals crossed zero. When Cloud9 drafted first, the menu contained 11 of 14 observed replies. Conditional S4 placed 2 of those 11 picks in its top three and reached .172 within-menu MRR, compared with .198 for recent league S4 and .268 for context-free S4. That subgroup spans eight series, with seven supported.

## June example

The default player-role menu for June 13, game three, contained nine replies. The ranking used 17 earlier Team Liquid S4 windows across 11 series. Ambessa ranked first in this menu and appeared once in the 11 windows when legally available. A May 24 draft supplies the supporting example. The May 11 game at 00:44 UTC supplies a counterexample where Ambessa was available and Team Liquid selected Sejuani. Naafiri had zero Team Liquid fourth picks across 12 legally available prior windows, ranked sixth of nine, and was the observed reply. The broader catalog menu used for the replay ranked Naafiri seventh of ten.

The example records establish public draft choices and availability. They can share as few as zero opening picks. Reported similarity reflects shared picks, a game-one versus later-game match and catalog role compatibility. It cannot establish the team's intent, the player's available options, or the effect of the pick on the game.

## Run locally

```sh
python3 -m metis.replies
python3 -m unittest discover -s tests -p 'test_replies.py' -v
```

The replay prints the aggregate and per-game records as JSON. It ran in about half a second with Python 3.11 on the development machine. It uses only the checked-in public draft archive, the standard library and the MĒTIS role catalog. The comparison uses prior series at least six hours older than the evaluated series and on earlier UTC dates. The application accepts a date-only cutoff and applies its six-hour buffer at midnight UTC.

The application calls `rank(past, team, games, candidates)`. Pass the cutoff-safe full series from `draft.history()`, the second seat's club, the completed earlier in-series drafts followed by the current 16-action prefix, and the legal menu from the draft solver. A row's score is a model-derived ordering index. `clubS4Picks` and `clubS4Open` are observed selection and rule-derived availability counts. The supporting and counterexample records may be absent when the requisite observation does not exist. Team, patch and lineup changes can weaken comparisons. The scores depend on coach pool edits for candidate membership and on the catalog for role weighting.
