# When an opening ban expires

17 December 2026. Exploratory development plan, before computing the ban-transition results. This plan reserves two events. The [reserve](RESERVE_PROTOCOL.md) and [three-approval](REVIEW_PROTOCOL.md) experiments asked about prior picks. This study uses earlier **bans between games of the same series**.

## Decision

At the end of the first six bans in games two and later, the opponent has three opening picks to make. Which single champion should the coach have an answer for? Credit the warning only if that specific opponent takes it among its first three picks. The first selection seat and map color are distinct. The unit is one team in one game with each team evaluated separately from the same public information.

In Hard Fearless, played champions leave both pools. Bans expire. A new seat can turn a prior ban into a plausible pick. Bans can also reflect a threat on the other team or a generally strong champion. A coach knows the last ban list and can follow the meta without a model. Compare with both, and test the same fitted model after removing the series-ban history. No draft record identifies private intent.

## Pilot only

Use the pinned 2026 [ChainCC](https://chaincc.lol/free/data) snapshots. Use only LCS, LCK, LPL, LEC, LCP and CBLOL series through September 30 UTC. Develop on series starting from January, train initially before July 1 and inspect July through September. All six leagues have contributed to prior work. Treat every pilot result as exploratory. Use whole completed series with known turn structure and shared locks. Ignore any label after the third pick for grading. Report the proxy check against [the earlier archive](REVIEW_BUDGET.md). Compare an unconditional recent pick and ban priority, a simple prior-ban heuristic, a fitted history-only model and a model with direct series information. The simplest model that earns the review slot is desirable.

## Reserved until the design and implementation are locked

Set aside the 2026 [Demacia Cup Global Invitational](https://liquipedia.net/leagueoflegends/Demacia_Cup_Global_Invitational/2026) and [Worlds](https://lolesports.com/en-US/news/worlds-2026-primer). Only schema, event membership, field completeness, dates and map-number coverage have been examined for this study. The files also contain games used in other studies. This is a retrospective split with no outside custodian. Public match results could have been seen elsewhere. Do not claim a prospective prediction.

There are 71 and 98 indexed maps respectively. Only 44 and 52 are later games in their series before validation. That leaves at most 192 team decisions, dependent within series. Report both events separately and pool with whole-series uncertainty. Fix features, comparison rules, pass criteria and reveal procedure in writing and commit the implementation before scoring the reserved events. Never update the fitted parameters or headline after looking at their outcomes.
